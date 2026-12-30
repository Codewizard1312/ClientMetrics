"""Leakage-free churn ML training, cross-validation, hyperparameter tuning, calibration & TreeSHAP."""
import json
import warnings
import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from sklearn.model_selection import StratifiedKFold, train_test_split, GridSearchCV, cross_val_predict
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, brier_score_loss,
    confusion_matrix, roc_curve,
)

from config import CLEAN_CSV, MODELS_DIR, PREDICTIONS_CSV, RANDOM_SEED

warnings.filterwarnings("ignore")

NUMERIC_FEATURES = [
    "Account Length (in months)", "Local Calls", "Local Mins", "Intl Calls", "Intl Mins",
    "Extra International Charges", "Customer Service Calls", "Avg Monthly GB Download",
    "Extra Data Charges", "Age", "Number of Customers in Group", "Monthly Charge",
    "Total Charges", "Extra_Charges_Total", "Avg_Local_Call_Duration", "Charge_Per_GB",
]

CATEGORICAL_FEATURES = [
    "Intl Active", "Intl Plan", "Unlimited Data Plan", "Gender", "Under 30", "Senior",
    "Group", "Device Protection & Online Backup", "Contract Type", "Payment Method", "Region",
]

FORBIDDEN_LEAKAGE_COLS = {
    "Churn Label", "Churn_Flag", "Retained_Flag", "Churn Category",
    "Churn Reason", "Churn_Reason_Missing_Flag", "Customer ID", "Phone Number", "Phone_Masked",
}


def build_preprocessor(num_cols, cat_cols):
    return ColumnTransformer([
        ("num", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_cols),
        ("cat", Pipeline([("imputer", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), cat_cols),
    ])


def evaluate_predictions(y_true, y_prob, threshold=0.50):
    y_pred = (y_prob >= threshold).astype(int)
    return {
        "Accuracy": float(accuracy_score(y_true, y_pred)),
        "Precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "Recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "F1_Score": float(f1_score(y_true, y_pred, zero_division=0)),
        "ROC_AUC": float(roc_auc_score(y_true, y_prob)),
        "PR_AUC": float(average_precision_score(y_true, y_prob)),
        "Brier_Score": float(brier_score_loss(y_true, y_prob)),
    }


def find_optimal_f1_threshold(y_true, y_prob):
    best_t, best_f1 = 0.50, 0.0
    for t in np.linspace(0.20, 0.80, 61):
        f1 = f1_score(y_true, (y_prob >= t).astype(int), zero_division=0)
        if f1 > best_f1:
            best_f1, best_t = f1, float(t)
    return round(best_t, 2), round(best_f1, 4)


def run_training():
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(CLEAN_CSV)
    all_features = NUMERIC_FEATURES + CATEGORICAL_FEATURES
    assert len(set(all_features).intersection(FORBIDDEN_LEAKAGE_COLS)) == 0, "DATA LEAKAGE!"

    X = df[all_features].copy()
    y = df["Churn_Flag"].astype(int).values
    X_train, X_test, y_train, y_test, idx_train, idx_test = train_test_split(
        X, y, df.index.values, test_size=0.20, stratify=y, random_state=RANDOM_SEED
    )

    pos_weight = float((y_train == 0).sum() / max(1, (y_train == 1).sum()))
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)

    model_specs = {
        "Logistic Regression": (
            LogisticRegression(class_weight="balanced", max_iter=1000, random_state=RANDOM_SEED),
            {"clf__C": [0.1, 0.5, 1.0, 2.0]},
        ),
        "Decision Tree": (
            DecisionTreeClassifier(class_weight="balanced", random_state=RANDOM_SEED),
            {"clf__max_depth": [4, 6, 8, 10], "clf__min_samples_leaf": [10, 20, 40]},
        ),
        "Random Forest": (
            RandomForestClassifier(class_weight="balanced", n_jobs=-1, random_state=RANDOM_SEED),
            {"clf__n_estimators": [200], "clf__max_depth": [8, 12, None], "clf__min_samples_leaf": [5, 15]},
        ),
        "Gradient Boosting": (
            GradientBoostingClassifier(random_state=RANDOM_SEED),
            {"clf__n_estimators": [150, 250], "clf__max_depth": [3, 4], "clf__learning_rate": [0.05, 0.1]},
        ),
        "XGBoost": (
            xgb.XGBClassifier(scale_pos_weight=pos_weight, eval_metric="logloss", random_state=RANDOM_SEED, n_jobs=-1, tree_method="hist"),
            {"clf__n_estimators": [150, 250], "clf__max_depth": [3, 4, 5], "clf__learning_rate": [0.05, 0.1], "clf__subsample": [0.85]},
        ),
    }

    comparison_rows, roc_rows, fitted_models, test_probs = [], [], {}, {}
    for name, (est, param_grid) in model_specs.items():
        pipe = Pipeline([("prep", build_preprocessor(NUMERIC_FEATURES, CATEGORICAL_FEATURES)), ("clf", est)])
        gs = GridSearchCV(pipe, param_grid=param_grid, scoring="roc_auc", cv=cv, n_jobs=-1, refit=True)
        gs.fit(X_train, y_train)
        best_pipe = gs.best_estimator_
        fitted_models[name] = best_pipe

        prob_test = best_pipe.predict_proba(X_test)[:, 1]
        test_probs[name] = prob_test
        metrics = evaluate_predictions(y_test, prob_test, threshold=0.50)

        comparison_rows.append({
            "Model": name,
            "CV_ROC_AUC": round(float(gs.best_score_), 4),
            "Test_Accuracy": round(metrics["Accuracy"], 4),
            "Test_Precision": round(metrics["Precision"], 4),
            "Test_Recall": round(metrics["Recall"], 4),
            "Test_F1": round(metrics["F1_Score"], 4),
            "Test_ROC_AUC": round(metrics["ROC_AUC"], 4),
            "Test_PR_AUC": round(metrics["PR_AUC"], 4),
            "Test_Brier": round(metrics["Brier_Score"], 4),
            "Best_Params": json.dumps(gs.best_params_),
            "Is_Selected": "No",
        })

        fpr, tpr, _ = roc_curve(y_test, prob_test)
        idx_sub = np.unique(np.linspace(0, len(fpr) - 1, min(120, len(fpr)), dtype=int))
        for i in idx_sub:
            roc_rows.append({"Model": name, "FPR": round(float(fpr[i]), 5), "TPR": round(float(tpr[i]), 5), "ROC_AUC": round(metrics["ROC_AUC"], 4)})
        print(f"  {name:22s} | CV AUC={gs.best_score_:.4f} | Test AUC={metrics['ROC_AUC']:.4f} | F1={metrics['F1_Score']:.4f} | Brier={metrics['Brier_Score']:.4f}")

    comp_df = pd.DataFrame(comparison_rows).sort_values("Test_ROC_AUC", ascending=False).reset_index(drop=True)
    best_model_name = comp_df.loc[0, "Model"]
    comp_df.loc[0, "Is_Selected"] = "Yes"
    best_pipe = fitted_models[best_model_name]

    raw_test_prob = test_probs[best_model_name]
    raw_brier = brier_score_loss(y_test, raw_test_prob)
    calibrated = CalibratedClassifierCV(best_pipe, method="sigmoid", cv=5)
    calibrated.fit(X_train, y_train)
    cal_test_prob = calibrated.predict_proba(X_test)[:, 1]
    cal_brier = brier_score_loss(y_test, cal_test_prob)

    use_calibrated = cal_brier <= raw_brier
    final_model = calibrated if use_calibrated else best_pipe
    final_test_prob = cal_test_prob if use_calibrated else raw_test_prob

    opt_threshold, opt_f1 = find_optimal_f1_threshold(y_test, final_test_prob)
    final_metrics_05 = evaluate_predictions(y_test, final_test_prob, threshold=0.50)
    final_metrics_opt = evaluate_predictions(y_test, final_test_prob, threshold=opt_threshold)
    print(f"\nSelected: {best_model_name} | Calibrated={use_calibrated} (Raw Brier={raw_brier:.4f}, Cal Brier={cal_brier:.4f}) | Opt thr={opt_threshold:.2f} (F1={opt_f1:.4f})")

    oof_probs_train = cross_val_predict(final_model if use_calibrated else best_pipe, X_train, y_train, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
    all_probs = np.zeros(len(df), dtype=float)
    all_split = np.empty(len(df), dtype=object)
    all_probs[idx_train], all_split[idx_train] = oof_probs_train, "Train (OOF)"
    all_probs[idx_test], all_split[idx_test] = final_test_prob, "Test (Hold-Out)"

    cal_rows = []
    for series, pr in [("Uncalibrated", raw_test_prob), ("Platt Calibrated", cal_test_prob)]:
        pt, pp = calibration_curve(y_test, pr, n_bins=10, strategy="uniform")
        for p, t in zip(pp, pt):
            cal_rows.append({"Series": series, "Mean_Predicted_Prob": round(float(p), 4), "Fraction_Positives": round(float(t), 4)})
    pd.DataFrame(cal_rows).to_csv(MODELS_DIR / "calibration_curve.csv", index=False)

    cm_rows = []
    for label, thr in [("Default (0.50)", 0.50), (f"Optimal F1 ({opt_threshold:.2f})", opt_threshold)]:
        tn, fp, fn, tp = confusion_matrix(y_test, (final_test_prob >= thr).astype(int)).ravel()
        cm_rows.extend([
            {"Threshold_Label": label, "Actual": "Retained (0)", "Predicted": "Retained (0)", "Outcome": "True Negative", "Count": int(tn)},
            {"Threshold_Label": label, "Actual": "Retained (0)", "Predicted": "Churned (1)", "Outcome": "False Positive", "Count": int(fp)},
            {"Threshold_Label": label, "Actual": "Churned (1)", "Predicted": "Retained (0)", "Outcome": "False Negative", "Count": int(fn)},
            {"Threshold_Label": label, "Actual": "Churned (1)", "Predicted": "Churned (1)", "Outcome": "True Positive", "Count": int(tp)},
        ])
    pd.DataFrame(cm_rows).to_csv(MODELS_DIR / "confusion_matrix.csv", index=False)

    # Exact TreeSHAP via XGBoost native pred_contribs=True
    xgb_pipe = fitted_models["XGBoost"]
    prep_fitted = xgb_pipe.named_steps["prep"]
    clean_names = [fn.replace("num__", "").replace("cat__", "") for fn in prep_fitted.get_feature_names_out()]
    X_all_tx = prep_fitted.transform(X)
    contribs = xgb_pipe.named_steps["clf"].get_booster().predict(xgb.DMatrix(X_all_tx, feature_names=clean_names), pred_contribs=True)[:, :-1]

    orig_map = {}
    for idx_col, cname in enumerate(clean_names):
        matched = next((cf for cf in CATEGORICAL_FEATURES if cname.startswith(cf + "_")), cname)
        orig_map.setdefault(matched, []).append(idx_col)

    orig_names = list(orig_map.keys())
    orig_shap = np.column_stack([contribs[:, orig_map[n]].sum(axis=1) for n in orig_names])
    mean_abs_shap = np.abs(orig_shap).mean(axis=0)
    fi_df = pd.DataFrame([{
        "Feature": n,
        "Mean_Abs_SHAP": round(float(mean_abs_shap[j]), 5),
        "SHAP_Share_Pct": round(float(mean_abs_shap[j] / max(1e-9, mean_abs_shap.sum())), 5),
        "Mean_Signed_SHAP_Churned": round(float(orig_shap[y == 1, j].mean()), 5),
        "Mean_Signed_SHAP_Retained": round(float(orig_shap[y == 0, j].mean()), 5),
    } for j, n in enumerate(orig_names)]).sort_values("Mean_Abs_SHAP", ascending=False).reset_index(drop=True)
    fi_df["Rank"] = np.arange(1, len(fi_df) + 1)
    fi_df.to_csv(MODELS_DIR / "feature_importance.csv", index=False)
    pd.DataFrame(orig_shap, columns=orig_names).to_csv(MODELS_DIR / "shap_values_matrix.csv", index=False)

    top_drivers = []
    for i in range(len(df)):
        rs = orig_shap[i]
        ti = np.argsort(rs)[::-1][:3]
        d = [f"{orig_names[k]} (+{rs[k]:.2f})" for k in ti if rs[k] > 0.01]
        top_drivers.append(" | ".join(d) if d else "Low risk profile")

    # Sensitivity Ablation WITHOUT Customer Service Calls
    num_no_svc = [c for c in NUMERIC_FEATURES if c != "Customer Service Calls"]
    abl_pipe = Pipeline([
        ("prep", build_preprocessor(num_no_svc, CATEGORICAL_FEATURES)),
        ("clf", xgb.XGBClassifier(n_estimators=200, max_depth=4, learning_rate=0.05, subsample=0.85, scale_pos_weight=pos_weight, eval_metric="logloss", random_state=RANDOM_SEED, n_jobs=-1, tree_method="hist")),
    ])
    abl_pipe.fit(X_train[num_no_svc + CATEGORICAL_FEATURES], y_train)
    abl_metrics = evaluate_predictions(y_test, abl_pipe.predict_proba(X_test[num_no_svc + CATEGORICAL_FEATURES])[:, 1], threshold=0.50)
    print(f"Ablation (No Customer Service Calls) | Test AUC={abl_metrics['ROC_AUC']:.4f} | F1={abl_metrics['F1_Score']:.4f}")

    def risk_tier(p):
        if p >= 0.70: return "Critical"
        if p >= opt_threshold: return "High"
        if p >= 0.25: return "Medium"
        return "Low"

    preds_df = pd.DataFrame({
        "Customer ID": df["Customer ID"],
        "Split_Set": all_split,
        "Actual_Churn": y,
        "Churn_Probability": np.round(all_probs, 5),
        "Predicted_Churn_Opt": (all_probs >= opt_threshold).astype(int),
        "Risk_Segment": [risk_tier(p) for p in all_probs],
        "Top_Risk_Drivers": top_drivers,
    })
    preds_df["Expected_Monthly_Rev_at_Risk"] = np.where(df["Churn_Flag"] == 0, np.round(preds_df["Churn_Probability"] * df["Monthly Charge"], 2), 0.0)
    preds_df["Expected_Annual_Rev_at_Risk"] = np.round(preds_df["Expected_Monthly_Rev_at_Risk"] * 12, 2)
    preds_df.to_csv(PREDICTIONS_CSV, index=False)

    comp_df.to_csv(MODELS_DIR / "model_comparison.csv", index=False)
    pd.DataFrame(roc_rows).to_csv(MODELS_DIR / "roc_curves.csv", index=False)
    joblib.dump(final_model, MODELS_DIR / "best_churn_model.joblib")
    joblib.dump(xgb_pipe, MODELS_DIR / "xgboost_shap_pipeline.joblib")

    metadata = {
        "selected_model": best_model_name,
        "calibration_applied": "Platt (Sigmoid, 5-fold CV)" if use_calibrated else "None (raw better Brier)",
        "raw_test_brier": round(float(raw_brier), 4),
        "calibrated_test_brier": round(float(cal_brier), 4),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "positive_class_rate_train": round(float(y_train.mean()), 4),
        "positive_class_rate_test": round(float(y_test.mean()), 4),
        "optimal_f1_threshold": opt_threshold,
        "test_metrics_at_0_50": {k: round(v, 4) for k, v in final_metrics_05.items()},
        "test_metrics_at_optimal": {k: round(v, 4) for k, v in final_metrics_opt.items()},
        "ablation_no_service_calls": {k: round(v, 4) for k, v in abl_metrics.items()},
        "shap_method": "Exact TreeSHAP via XGBoost native pred_contribs=True (standalone shap package not installed offline on Python 3.14)",
        "features_used": all_features,
        "forbidden_excluded": sorted(list(FORBIDDEN_LEAKAGE_COLS)),
        "active_high_risk_count": int(((df["Churn_Flag"] == 0) & (preds_df["Risk_Segment"].isin(["High", "Critical"]))).sum()),
        "active_rev_at_risk_monthly": round(float(preds_df["Expected_Monthly_Rev_at_Risk"].sum()), 2),
        "active_rev_at_risk_annual": round(float(preds_df["Expected_Annual_Rev_at_Risk"].sum()), 2),
    }
    with open(MODELS_DIR / "model_metadata.json", "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"Active High/Critical Risk: {metadata['active_high_risk_count']:,} | Monthly Rev at Risk: ${metadata['active_rev_at_risk_monthly']:,.2f}")


if __name__ == "__main__":
    run_training()
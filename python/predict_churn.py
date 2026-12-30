"""Standalone batch inference helper using the saved ClientMetrics churn model."""
import json
import joblib
import pandas as pd
from config import MODELS_DIR, CLEAN_CSV


def score_customers(input_df: pd.DataFrame) -> pd.DataFrame:
    with open(MODELS_DIR / "model_metadata.json", encoding="utf-8") as f:
        meta = json.load(f)
    model = joblib.load(MODELS_DIR / "best_churn_model.joblib")
    probs = model.predict_proba(input_df[meta["features_used"]])[:, 1]
    thr = meta["optimal_f1_threshold"]
    out = input_df[["Customer ID"]].copy()
    out["Churn_Probability"] = probs.round(5)
    out["Predicted_Churn"] = (probs >= thr).astype(int)
    out["Risk_Segment"] = pd.cut(probs, bins=[-0.01, 0.25, thr, 0.70, 1.01], labels=["Low", "Medium", "High", "Critical"]).astype(str)
    return out


if __name__ == "__main__":
    print(score_customers(pd.read_csv(CLEAN_CSV).head(10)).to_string(index=False))
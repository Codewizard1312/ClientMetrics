"""Generate real Tableau .hyper extract files using tableauhyperapi."""
from pathlib import Path
import pandas as pd
from tableauhyperapi import (
    HyperProcess, Telemetry, Connection, CreateMode, TableDefinition,
    SqlType, TableName, Inserter, Nullability,
)
from config import ENRICHED_CSV, MODELS_DIR, DATA_SYNTHETIC, TABLEAU_DIR


def pandas_to_sqltype(dtype):
    if pd.api.types.is_integer_dtype(dtype):
        return SqlType.big_int()
    if pd.api.types.is_float_dtype(dtype):
        return SqlType.double()
    if pd.api.types.is_bool_dtype(dtype):
        return SqlType.bool()
    return SqlType.text()


def write_df_to_hyper(conn: Connection, table_name: str, df: pd.DataFrame):
    cols = []
    for col in df.columns:
        cols.append(TableDefinition.Column(str(col), pandas_to_sqltype(df[col].dtype), Nullability.NULLABLE))
    tname = TableName("Extract", table_name)
    tdef = TableDefinition(tname, cols)
    conn.catalog.create_table(tdef)

    clean_df = df.copy()
    rows = []
    for row in clean_df.itertuples(index=False, name=None):
        converted = []
        for val, col in zip(row, clean_df.columns):
            if pd.isna(val):
                converted.append(None)
            elif pd.api.types.is_integer_dtype(clean_df[col].dtype):
                converted.append(int(val))
            elif pd.api.types.is_float_dtype(clean_df[col].dtype):
                converted.append(float(val))
            else:
                converted.append(str(val))
        rows.append(converted)

    with Inserter(conn, tdef) as inserter:
        inserter.add_rows(rows)
        inserter.execute()
    print(f"  Hyper table Extract.{table_name}: {len(rows):,} rows x {len(cols)} cols")


def build_single_hyper(hyper_path: Path, tables: dict[str, pd.DataFrame]):
    if hyper_path.exists():
        hyper_path.unlink()
    with HyperProcess(telemetry=Telemetry.DO_NOT_SEND_USAGE_DATA_TO_TABLEAU) as hyper:
        with Connection(endpoint=hyper.endpoint, database=hyper_path, create_mode=CreateMode.CREATE_AND_REPLACE) as conn:
            conn.catalog.create_schema("Extract")
            for name, df in tables.items():
                write_df_to_hyper(conn, name, df)


def build_all_hypers():
    extract_dir = TABLEAU_DIR / "Data" / "Extracts"
    extract_dir.mkdir(parents=True, exist_ok=True)

    # Also save portable CSVs for transparency / fallback
    customers = pd.read_csv(ENRICHED_CSV)
    model_comp = pd.read_csv(MODELS_DIR / "model_comparison.csv")
    roc_curves = pd.read_csv(MODELS_DIR / "roc_curves.csv")
    feat_imp = pd.read_csv(MODELS_DIR / "feature_importance.csv")
    conf_mat = pd.read_csv(MODELS_DIR / "confusion_matrix.csv")
    cal_curve = pd.read_csv(MODELS_DIR / "calibration_curve.csv")
    clusters = pd.read_csv(MODELS_DIR / "kmeans_cluster_summary.csv")
    scenarios = pd.read_csv(DATA_SYNTHETIC / "retention_scenarios.csv")
    sensitivity = pd.read_csv(DATA_SYNTHETIC / "sensitivity_matrix.csv")
    recs = pd.read_csv(DATA_SYNTHETIC / "strategic_recommendations.csv")

    build_single_hyper(extract_dir / "ClientMetrics_Customers.hyper", {"Extract": customers})
    build_single_hyper(extract_dir / "ClientMetrics_Model_Comparison.hyper", {"Extract": model_comp})
    build_single_hyper(extract_dir / "ClientMetrics_ROC_Curves.hyper", {"Extract": roc_curves})
    build_single_hyper(extract_dir / "ClientMetrics_Feature_Importance.hyper", {"Extract": feat_imp})
    build_single_hyper(extract_dir / "ClientMetrics_Confusion_Matrix.hyper", {"Extract": conf_mat})
    build_single_hyper(extract_dir / "ClientMetrics_Calibration.hyper", {"Extract": cal_curve})
    build_single_hyper(extract_dir / "ClientMetrics_Scenarios.hyper", {"Extract": scenarios})
    build_single_hyper(extract_dir / "ClientMetrics_Sensitivity.hyper", {"Extract": sensitivity})
    build_single_hyper(extract_dir / "ClientMetrics_Recommendations.hyper", {"Extract": recs})
    build_single_hyper(extract_dir / "ClientMetrics_Clusters.hyper", {"Extract": clusters})
    print(f"All 10 .hyper extracts created cleanly in {extract_dir}")


if __name__ == "__main__":
    build_all_hypers()
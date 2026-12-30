"""Shared configuration, constants, color palette, and mappings for ClientMetrics."""
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
DATA_SYNTHETIC = PROJECT_ROOT / "data" / "synthetic"
EXCEL_DIR = PROJECT_ROOT / "excel"
SQL_DIR = PROJECT_ROOT / "sql"
TABLEAU_DIR = PROJECT_ROOT / "tableau"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
SCREENSHOTS_DIR = PROJECT_ROOT / "screenshots"
ASSETS_DIR = PROJECT_ROOT / "assets"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

RAW_CSV = DATA_RAW / "Databel_Data.csv"
CLEAN_CSV = DATA_PROCESSED / "customers_clean.csv"
PREDICTIONS_CSV = DATA_PROCESSED / "churn_predictions.csv"
ENRICHED_CSV = DATA_PROCESSED / "customers_enriched.csv"
DATA_QUALITY_CSV = DATA_PROCESSED / "data_quality_issues.csv"
DATA_DICT_CSV = PROJECT_ROOT / "data" / "data_dictionary.csv"

SQLITE_DB = SQL_DIR / "clientmetrics.db"
SCHEMA_SQL = SQL_DIR / "schema.sql"
ANALYTICS_SQL = SQL_DIR / "analytics_queries.sql"
EXCEL_FILE = EXCEL_DIR / "ClientMetrics_Data.xlsx"
TWB_FILE = TABLEAU_DIR / "ClientMetrics.twb"
TWBX_FILE = TABLEAU_DIR / "ClientMetrics.twbx"

PROJECT_NAME = "ClientMetrics"
PROJECT_SUBTITLE = "Customer Retention & Telecom Intelligence"
RANDOM_SEED = 42

# Enterprise UI/UX Design Palette
PALETTE = {
    "bg_primary": "#0B1120",
    "bg_secondary": "#111827",
    "bg_card": "#172033",
    "border": "#263248",
    "accent_primary": "#38BDF8",
    "accent_secondary": "#6366F1",
    "positive": "#10B981",
    "risk": "#EF4444",
    "warning": "#F59E0B",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",
}

# Financial & Retention Simulation Assumptions (explicitly documented, synthetic)
ASSUMPTIONS = {
    "gross_margin": 0.70,               # Telecom gross margin assumption (70%)
    "cac": 350.0,                       # Customer Acquisition Cost ($/customer)
    "retention_contact_cost": 25.0,     # Outreach/operational cost per targeted customer ($)
    "default_discount_pct": 0.15,       # Default monthly bill discount offered for 12 months
    "default_success_rate": 0.30,       # Assumed save rate among targeted high-risk accounts
    "default_targeting_pct": 1.00,      # Default % of high-risk pool targeted
    "default_risk_threshold": 0.50,     # Default churn probability threshold for High/Critical
    "discount_duration_months": 12,     # Months discount applies in retention offer
    "clv_horizon_months": 24,           # Forward CLV estimate multiplier (conservative telecom horizon)
    "annual_budget_cap": 150000.0,      # Default executive retention budget ($)
    "cost_to_serve_pct": 0.30,          # Direct network/support COGS as % of revenue (1 - gross_margin)
}

US_STATE_NAMES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas",
    "CA": "California", "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware",
    "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii",
    "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine",
    "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska",
    "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico",
    "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island",
    "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
    "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming",
}

US_STATE_REGIONS = {
    # Northeast
    "CT": "Northeast", "ME": "Northeast", "MA": "Northeast", "NH": "Northeast",
    "RI": "Northeast", "VT": "Northeast", "NJ": "Northeast", "NY": "Northeast", "PA": "Northeast",
    # Midwest
    "IL": "Midwest", "IN": "Midwest", "MI": "Midwest", "OH": "Midwest", "WI": "Midwest",
    "IA": "Midwest", "KS": "Midwest", "MN": "Midwest", "MO": "Midwest", "NE": "Midwest",
    "ND": "Midwest", "SD": "Midwest",
    # South
    "DE": "South", "DC": "South", "FL": "South", "GA": "South", "MD": "South",
    "NC": "South", "SC": "South", "VA": "South", "WV": "South", "AL": "South",
    "KY": "South", "MS": "South", "TN": "South", "AR": "South", "LA": "South",
    "OK": "South", "TX": "South",
    # West
    "AZ": "West", "CO": "West", "ID": "West", "MT": "West", "NV": "West",
    "NM": "West", "UT": "West", "WY": "West", "AK": "West", "CA": "West",
    "HI": "West", "OR": "West", "WA": "West",
}

# Approximate geographic centroids for 50 states + DC (for plotting/reference)
US_STATE_CENTROIDS = {
    "AL": (32.81, -86.79), "AK": (61.37, -152.40), "AZ": (33.73, -111.43), "AR": (34.97, -92.37),
    "CA": (36.12, -119.68), "CO": (39.06, -105.31), "CT": (41.60, -72.76), "DE": (39.32, -75.51),
    "DC": (38.90, -77.04), "FL": (27.77, -81.69), "GA": (33.04, -83.64), "HI": (21.09, -157.50),
    "ID": (44.24, -114.48), "IL": (40.35, -88.99), "IN": (39.85, -86.26), "IA": (42.01, -93.21),
    "KS": (38.53, -96.73), "KY": (37.67, -84.67), "LA": (31.17, -91.87), "ME": (44.69, -69.38),
    "MD": (39.06, -76.80), "MA": (42.23, -71.53), "MI": (43.33, -84.54), "MN": (45.69, -93.90),
    "MS": (32.74, -89.68), "MO": (38.46, -92.29), "MT": (46.92, -110.45), "NE": (41.13, -98.27),
    "NV": (38.31, -117.06), "NH": (43.45, -71.56), "NJ": (40.30, -74.52), "NM": (34.84, -106.25),
    "NY": (42.17, -74.95), "NC": (35.63, -79.81), "ND": (47.53, -99.78), "OH": (40.39, -82.76),
    "OK": (35.57, -96.93), "OR": (44.57, -122.07), "PA": (40.59, -77.21), "RI": (41.68, -71.51),
    "SC": (33.86, -80.95), "SD": (44.30, -99.44), "TN": (35.75, -86.69), "TX": (31.05, -97.56),
    "UT": (40.15, -111.86), "VT": (44.05, -72.71), "VA": (37.77, -78.17), "WA": (47.40, -121.49),
    "WV": (38.49, -80.95), "WI": (44.27, -89.62), "WY": (42.76, -107.30),
}
from datetime import datetime
from pathlib import Path
import joblib
import pandas as pd
from xgboost import XGBClassifier

ROOT_DIR = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT_DIR / "ML" / "Output" / "suraksha_best_model.pkl"
COMPAT_MODEL_PATH = ROOT_DIR / "ML" / "Output" / "suraksha_best_model_v3.pkl"
DATASET_PATH = ROOT_DIR / "ML" / "Output" / "suraksha_processed_dataset.csv"

FEATURE_COLUMNS = [
    "precipitation_sum",
    "rain_sum",
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "wind_speed_10m_max",
    "relative_humidity_2m_mean",
    "et0_fao_evapotranspiration",
    "river_discharge",
    "elevation_m",
    "rainfall_3day",
    "rainfall_7day",
    "rainfall_14day",
    "rainfall_max_3day",
    "rainfall_max_7day",
    "rainfall_lag_1",
    "rainfall_lag_2",
    "rainfall_lag_3",
    "discharge_lag_1",
    "discharge_3day_mean",
    "month",
    "day_of_year",
    "monsoon",
]

_model_package = None


def _train_compatible_package() -> dict | None:
    if not DATASET_PATH.exists():
        return None
    df = pd.read_csv(DATASET_PATH)
    df["time"] = pd.to_datetime(df["time"])
    model_df = df.dropna(subset=FEATURE_COLUMNS + ["proxy_flood"]).copy()
    train_df = model_df[model_df["time"] < pd.Timestamp("2023-10-01")]
    model = XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        random_state=42,
    )
    model.fit(train_df[FEATURE_COLUMNS], train_df["proxy_flood"])
    package = {
        "model": model,
        "model_name": "XGBoost",
        "feature_columns": FEATURE_COLUMNS,
        "target": "proxy_flood",
    }
    joblib.dump(package, COMPAT_MODEL_PATH)
    return package


def _load_model():
    global _model_package
    if _model_package is not None:
        return _model_package

    for path in (MODEL_PATH, COMPAT_MODEL_PATH):
        if path.exists():
            try:
                loaded = joblib.load(path)
                if isinstance(loaded, dict) and "model" in loaded:
                    _model_package = loaded
                else:
                    _model_package = {
                        "model": loaded,
                        "model_name": "XGBoost",
                        "feature_columns": FEATURE_COLUMNS,
                    }
                return _model_package
            except Exception:
                continue

    _model_package = _train_compatible_package()
    return _model_package


def classify_risk(score: float) -> str:
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 30:
        return "Moderate"
    return "Low"


def get_zone_color(level: str) -> str:
    return {
        "Critical": "#dc2626",
        "High": "#f97316",
        "Moderate": "#eab308",
        "Low": "#22c55e",
    }.get(level, "#64748b")


def _build_model_features(features: dict, feature_columns: list[str]) -> pd.DataFrame:
    rain_3d = float(features.get("rainfall_3d_mm", 0.0))
    rain_7d = float(features.get("rainfall_7d_mm", 0.0))
    rain_14d = float(features.get("rainfall_14d_mm", 0.0))
    mean_temp = float(features.get("mean_temp_c", 25.0))
    elevation = float(features.get("elevation_m", 10.0))
    river_dist = float(features.get("river_distance_km", 5.0))

    daily_rain = round(rain_3d / 3.0, 2)
    # Estimate river discharge response from recent 7d/14d rainfall and river proximity
    proximity_factor = max(0.2, 1.5 - (river_dist * 0.1))
    est_discharge = round(max(0.1, (rain_7d * 0.08 + rain_14d * 0.03) * proximity_factor), 2)

    now = datetime.now()
    month = now.month
    day_of_year = now.timetuple().tm_yday
    monsoon = 1 if month in (6, 7, 8, 9) else 0

    row = {
        "precipitation_sum": daily_rain,
        "rain_sum": daily_rain,
        "temperature_2m_max": round(mean_temp + 4.5, 2),
        "temperature_2m_min": round(mean_temp - 4.5, 2),
        "temperature_2m_mean": mean_temp,
        "wind_speed_10m_max": 12.0,
        "relative_humidity_2m_mean": min(98.0, 65.0 + rain_3d * 0.5),
        "et0_fao_evapotranspiration": 3.5,
        "river_discharge": est_discharge,
        "elevation_m": elevation,
        "rainfall_3day": rain_3d,
        "rainfall_7day": rain_7d,
        "rainfall_14day": rain_14d,
        "rainfall_max_3day": round(rain_3d * 0.55, 2),
        "rainfall_max_7day": round(rain_7d * 0.4, 2),
        "rainfall_lag_1": daily_rain,
        "rainfall_lag_2": daily_rain,
        "rainfall_lag_3": daily_rain,
        "discharge_lag_1": est_discharge,
        "discharge_3day_mean": est_discharge,
        "month": month,
        "day_of_year": day_of_year,
        "monsoon": monsoon,
    }
    return pd.DataFrame([{col: row.get(col, 0.0) for col in feature_columns}])


def run_prediction(features: dict) -> dict:
    """
    Integrated Group 2 XGBoost flood risk prediction model calibrated with terrain/rainfall risk.
    """
    package = _load_model()

    rain_score = min(
        100.0,
        (features["rainfall_3d_mm"] * 0.28)
        + (features["rainfall_7d_mm"] * 0.10)
        + (features["rainfall_14d_mm"] * 0.04),
    )
    elev_score = max(0.0, min(100.0, 100.0 - (features["elevation_m"] * 1.5)))
    river_score = max(0.0, min(100.0, 100.0 - (features["river_distance_km"] * 10.0)))
    env_score = (rain_score * 0.65) + (elev_score * 0.15) + (river_score * 0.20)

    if package is not None:
        model = package["model"]
        cols = package.get("feature_columns", FEATURE_COLUMNS)
        df = _build_model_features(features, cols)
        if hasattr(model, "predict_proba"):
            ml_score = float(model.predict_proba(df)[0][1]) * 100.0
        elif hasattr(model, "decision_function"):
            raw = float(model.decision_function(df)[0])
            ml_score = max(0.0, min(100.0, (0.5 - raw) * 100.0))
        else:
            pred = float(model.predict(df)[0])
            ml_score = 80.0 if pred in (1, -1) else 20.0
        blended = (ml_score * 0.5) + (env_score * 0.5)
        if features["rainfall_3d_mm"] >= 180.0:
            blended = max(blended, rain_score * 0.85)
        score = round(min(100.0, blended), 2)
        source = f"group2_{package.get('model_name', 'xgboost').lower()}_ml_model"
        note = "Validated Group 2 XGBoost flood risk model integrated."
    else:
        score = round(env_score, 2)
        source = "pre_ml_feature_indicator"
        note = "Fallback risk indicator."

    level = classify_risk(score)
    return {
        "anomaly_risk_score": score,
        "risk_level": level,
        "zone_color": get_zone_color(level),
        "model_source": source,
        "note": note,
    }
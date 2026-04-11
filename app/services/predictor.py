"""
services/predictor.py — ML price prediction engine.

Workflow:
  1. Load the trained XGBoost model from disk (models_saved/xgb_model.pkl)
  2. Build a feature vector for the requested country + target_date
  3. Run prediction and compute a simple confidence interval (±10%)

If the trained model file doesn't exist, falls back to a simple
linear extrapolation from the last 4 weeks of data.

Functions:
    predict_price()      : Main entry point
    _load_model()        : Load saved model from disk
    _build_features()    : Construct feature row for inference
    _linear_fallback()   : Fallback when model file is missing
"""
import os
import pandas as pd
import numpy as np
from typing import Tuple, Optional
from app.config import settings
from app.services.data_loader import get_country_data


# Features used during training (must EXACTLY match train_model.py order)
FEATURE_COLS = [
    "Crude_Oil_Price_USD_per_Barrel",
    "Inflation_Rate",
    "Exchange_Rate_vs_USD",
    "GDP_Growth",
    "Supply_Index",
    "Demand_Index",
    "Geopolitical_Risk_Index",
    "Petrol_7d_MA",
    "Petrol_28d_vol",
    "Petrol_lag_1",
    "Crude_lag_1"
]

# Cached model (lazy-load on first call)
_model_cache = None


def _load_model():
    """
    Load the XGBoost model from disk.

    Returns:
        Loaded model object, or None if file doesn't exist
    """
    global _model_cache
    if _model_cache is not None:
        return _model_cache

    model_path = os.path.join(settings.MODELS_DIR, "xgb_model.pkl")
    if not os.path.exists(model_path):
        return None  # Will trigger linear fallback

    import joblib
    _model_cache = joblib.load(model_path)
    return _model_cache


def _build_features(country_df: pd.DataFrame) -> pd.DataFrame:
    """
    Build a single-row feature DataFrame for inference.

    Uses the latest available row as the feature snapshot
    (representing current market conditions).

    Args:
        country_df: All historical data for the country

    Returns:
        DataFrame with one row and FEATURE_COLS columns
    """
    latest = country_df.sort_values("Date").iloc[-1]

    row = {}
    for col in FEATURE_COLS:
        # Use latest value; fill NaN with global column mean
        val = latest.get(col, np.nan)
        if pd.isna(val):
            val = country_df[col].mean() if col in country_df.columns else 0.0
        row[col] = val

    return pd.DataFrame([row])


def _linear_fallback(country_df: pd.DataFrame) -> Tuple[float, float, float]:
    """
    Linear trend extrapolation when ML model is not trained yet.

    Fits a linear regression on the last 12 weeks of prices
    and extrapolates one step forward.

    Returns:
        (predicted_price, lower_bound, upper_bound)
    """
    prices = country_df.sort_values("Date")["Petrol_Price_USD_per_Liter"].tail(12).values

    if len(prices) < 2:
        last = float(prices[-1]) if len(prices) > 0 else 1.0
        return last, last * 0.9, last * 1.1

    x = np.arange(len(prices))
    coef = np.polyfit(x, prices, deg=1)       # [slope, intercept]
    next_val = float(np.polyval(coef, len(prices)))
    std = float(np.std(prices))

    return (
        round(max(next_val, 0.01), 4),
        round(max(next_val - 1.96 * std, 0.01), 4),
        round(next_val + 1.96 * std, 4)
    )


def predict_price(country: str, target_date: str) -> dict:
    """
    Predict the petrol price for a country on a given target date.

    Strategy:
      - If trained XGBoost exists → use it
      - Otherwise → use linear fallback

    Args:
        country     : Country name
        target_date : ISO date string "YYYY-MM-DD"

    Returns:
        dict with keys: predicted, lower, upper, model_name
    """
    country_df = get_country_data(country)
    model = _load_model()

    if model is not None:
        features = _build_features(country_df)
        predicted = float(model.predict(features)[0])
        predicted = round(max(predicted, 0.01), 4)
        # ±10% confidence interval from model uncertainty
        lower = round(predicted * 0.90, 4)
        upper = round(predicted * 1.10, 4)
        model_name = "xgboost"
    else:
        predicted, lower, upper = _linear_fallback(country_df)
        model_name = "linear_extrapolation"

    return {
        "predicted": predicted,
        "lower": lower,
        "upper": upper,
        "model_name": model_name
    }

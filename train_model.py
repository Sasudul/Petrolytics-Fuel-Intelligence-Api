"""
train_model.py — Train XGBoost regression model for fuel price prediction.

Run this script ONCE to train and save the model before starting the API.

What it does:
  1. Loads and cleans the CSV dataset
  2. Builds feature matrix X and target y
  3. Splits train/test (80/20 chronological split — no data leakage!)
  4. Trains XGBoostRegressor
  5. Evaluates (MAE, RMSE, R²)
  6. Saves the model to models_saved/xgb_model.pkl

Usage:
    cd d:\\Work\\Sasudul\\Petrolytics-Fuel-Intelligence-Api
    python train_model.py
"""
import os
import sys
import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# PATHS
# ---------------------------------------------------------------------------
CSV_PATH   = os.getenv("CSV_PATH", r"petrol_gas_price_analysis_clean.csv")
MODELS_DIR = os.getenv("MODELS_DIR", "models_saved")
os.makedirs(MODELS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# FEATURE COLUMNS (must match app/services/predictor.py FEATURE_COLS)
# ---------------------------------------------------------------------------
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
TARGET_COL = "Petrol_Price_USD_per_Liter"


def load_and_prepare() -> tuple:
    """
    Load CSV, clean it, and split into X (features) and y (target).

    Uses a chronological 80/20 split to avoid data leakage.
    Missing values in feature columns are filled with column median.

    Returns:
        X_train, X_test, y_train, y_test as numpy arrays
    """
    print(f"📂 Loading data from: {CSV_PATH}")
    df = pd.read_csv(CSV_PATH)

    # Rename columns with spaces
    df = df.rename(columns={
        "Inflation_Rate (%)": "Inflation_Rate",
        "GDP_Growth (%)":     "GDP_Growth"
    })

    # Drop rows where target is missing
    df = df.dropna(subset=[TARGET_COL])

    # Fill missing features with column median (safe for skewed data)
    for col in FEATURE_COLS:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())
        else:
            print(f"  ⚠️  Column '{col}' missing — filling with 0")
            df[col] = 0.0

    X = df[FEATURE_COLS].values
    y = df[TARGET_COL].values

    # Chronological split: first 80% for training, last 20% for testing
    split_idx = int(len(df) * 0.80)
    X_train, X_test = X[:split_idx], X[split_idx:]
    y_train, y_test = y[:split_idx], y[split_idx:]

    print(f"   Train size: {len(X_train):,} rows")
    print(f"   Test  size: {len(X_test):,} rows")
    return X_train, X_test, y_train, y_test


def train_xgboost(X_train, y_train) -> XGBRegressor:
    """
    Train an XGBoost regression model.

    Hyperparameters:
        n_estimators    : 300 trees (good default for tabular data)
        max_depth       : 6 (prevents overfitting)
        learning_rate   : 0.05 (slow + steady = better generalization)
        subsample       : 0.8 (row sampling per tree)
        colsample_bytree: 0.8 (feature sampling per tree)
        random_state    : 42 (reproducibility)

    Args:
        X_train, y_train: Training features and labels

    Returns:
        Fitted XGBRegressor
    """
    print("\n🧠 Training XGBoost model...")
    model = XGBRegressor(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,         # Use all CPU cores
        verbosity=0        # Suppress XGBoost logs
    )
    model.fit(X_train, y_train)
    print("   ✅ Training complete!")
    return model


def evaluate(model, X_test, y_test):
    """
    Evaluate model on test set and print metrics.

    Metrics:
        MAE  : Mean Absolute Error (in USD/liter)
        RMSE : Root Mean Squared Error
        R²   : Coefficient of Determination (1.0 = perfect)
    """
    y_pred = model.predict(X_test)

    mae  = mean_absolute_error(y_test, y_pred)
    rmse = float(np.sqrt(mean_squared_error(y_test, y_pred)))
    r2   = r2_score(y_test, y_pred)

    print(f"\n📊 Model Evaluation:")
    print(f"   MAE  : ${mae:.4f}/liter")
    print(f"   RMSE : ${rmse:.4f}/liter")
    print(f"   R²   : {r2:.4f}")

    return {"mae": mae, "rmse": rmse, "r2": r2}


def save_model(model):
    """Save the trained model to disk using joblib."""
    path = os.path.join(MODELS_DIR, "xgb_model.pkl")
    joblib.dump(model, path)
    print(f"\n💾 Model saved to: {path}")


if __name__ == "__main__":
    print("=" * 55)
    print("🛢️  Petrolytics — XGBoost Model Training")
    print("=" * 55)

    X_train, X_test, y_train, y_test = load_and_prepare()
    model = train_xgboost(X_train, y_train)
    metrics = evaluate(model, X_test, y_test)
    save_model(model)

    print("\n🚀 Done! You can now start the API server:")
    print("   uvicorn app.main:app --reload\n")

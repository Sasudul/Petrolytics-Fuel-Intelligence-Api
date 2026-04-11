"""
services/volatility.py — Fuel Instability Score (FIS) engine.

The FIS is this project's unique, proprietary metric:
  - A 0-100 score where 0 = perfect stability, 100 = extreme crisis
  - Combines volatility, growth momentum, and anomaly spike count

Formula (weighted sum, then min-max normalized):
    raw_score = (w_vol × std_dev) + (w_spike × spike_count) + (w_trend × |growth_rate|)

Functions:
    compute_fis()            : Main entry point
    classify_stress_level()  : Maps FIS → STABLE / MODERATE / VOLATILE / CRISIS
    _compute_growth_rate()   : Calculates % change month-over-month
    _detect_spikes()         : Counts anomalous price jumps (> 2 sigma)
"""
import pandas as pd
import numpy as np
from typing import Tuple


# Weights used in the FIS formula (must sum to 1.0)
WEIGHT_VOLATILITY = 0.45
WEIGHT_SPIKES     = 0.35
WEIGHT_TREND      = 0.20


def _compute_growth_rate(prices: pd.Series) -> float:
    """
    Compute the mean weekly price change as a percentage.

    Args:
        prices: Time-ordered Series of petrol prices

    Returns:
        Average % change per week (can be negative for falling prices)
    """
    if len(prices) < 2:
        return 0.0
    # pct_change() = (current - previous) / previous × 100
    pct_changes = prices.pct_change().dropna() * 100
    return float(pct_changes.mean())


def _detect_spikes(prices: pd.Series, z_threshold: float = 2.0) -> int:
    """
    Count data points that are more than z_threshold standard deviations
    from the mean — these are anomalous price spikes.

    Args:
        prices      : Time-ordered Series of petrol prices
        z_threshold : How many std devs away qualifies as a spike

    Returns:
        Number of spike observations in the series
    """
    if len(prices) < 4:
        return 0
    mean = prices.mean()
    std  = prices.std()
    if std == 0:
        return 0
    z_scores = (prices - mean).abs() / std
    return int((z_scores > z_threshold).sum())


def compute_fis(df: pd.DataFrame) -> float:
    """
    Compute the Fuel Instability Score (FIS) from a price DataFrame.

    Args:
        df : DataFrame for a single country with at minimum:
             - Petrol_Price_USD_per_Liter column
             - Date column (sorted ascending)

    Returns:
        FIS score between 0.0 and 100.0
        Higher = more economically unstable
    """
    prices = df["Petrol_Price_USD_per_Liter"].dropna()

    if len(prices) < 3:
        return 0.0

    # Component 1: Raw volatility (standard deviation of weekly prices)
    std_dev = float(prices.std())

    # Component 2: Spike count (anomaly detection)
    spike_count = _detect_spikes(prices)

    # Component 3: Absolute growth momentum (how fast prices are changing)
    growth_rate = abs(_compute_growth_rate(prices))

    # Weighted raw score
    raw = (
        WEIGHT_VOLATILITY * std_dev * 100 +   # scale std_dev to 0-100 range
        WEIGHT_SPIKES     * spike_count * 5 +  # each spike = 5 points
        WEIGHT_TREND      * growth_rate * 3    # each % growth = 3 points
    )

    # Clamp to [0, 100]
    return round(min(max(raw, 0.0), 100.0), 2)


def classify_stress_level(fis: float) -> str:
    """
    Map a Fuel Instability Score to a human-readable stress category.

    Thresholds:
        0–24   → STABLE      (normal market conditions)
        25–49  → MODERATE    (watch closely)
        50–74  → VOLATILE    (elevated concern)
        75+    → CRISIS      (emergency-level instability)

    Args:
        fis: Computed FIS score (0–100)

    Returns:
        One of: "STABLE", "MODERATE", "VOLATILE", "CRISIS"
    """
    if fis < 25:
        return "STABLE"
    elif fis < 50:
        return "MODERATE"
    elif fis < 75:
        return "VOLATILE"
    else:
        return "CRISIS"


def get_contributing_factors(df: pd.DataFrame) -> list:
    """
    Analyze the DataFrame and return a list of human-readable
    root-cause labels explaining the current stress level.

    Checks:
        - High geopolitical risk
        - Weak supply index
        - High inflation
        - Currency devaluation
        - Active event flags

    Args:
        df : Country DataFrame

    Returns:
        List of descriptive factor strings
    """
    factors = []
    latest = df.sort_values("Date").iloc[-1]

    if latest.get("Geopolitical_Risk_Index", 0) > 40:
        factors.append("elevated geopolitical risk")

    if latest.get("Supply_Index", 100) < 45:
        factors.append("supply constraint")

    if latest.get("Inflation_Rate (%)", 0) > 5:
        factors.append("high inflation")

    if latest.get("Currency_Devaluation (%)", 0) < -1:
        factors.append("currency devaluation pressure")

    if latest.get("Event_Flag", 0) == 1:
        event = latest.get("Event_Description", "geopolitical event")
        factors.append(f"active event: {event}")

    if not factors:
        factors.append("normal market conditions")

    return factors

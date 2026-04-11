"""
services/alert_system.py — Real-time spike & anomaly detector.

Scans all countries in the dataset and generates alerts when:
  - SPIKE        : Price jumps > threshold% in one period
  - TREND_REVERSAL: Price trend switches direction
  - HIGH_VOLATILITY: 28-day volatility exceeds threshold

Functions:
    detect_alerts()          : Main scanner — returns all active alerts
    _detect_spike()          : Per-country spike check
    _detect_trend_reversal() : Per-country trend direction change
    _detect_high_volatility(): Per-country volatility breach
"""
import pandas as pd
import numpy as np
from typing import List, Dict
from app.services.data_loader import load_data
from app.services.insight_generator import generate_alert_message


# Tunable thresholds
SPIKE_THRESHOLD_PCT   = 10.0   # % price change in one week = spike
VOLATILITY_THRESHOLD  = 0.08   # 28d volatility (as fraction of price) = high
LOOKBACK_WEEKS        = 8      # How many recent weeks to scan


def _detect_spike(country_df: pd.DataFrame, country: str) -> List[Dict]:
    """
    Detect sudden price jumps in the most recent data.

    A spike is defined as Petrol_Price changing by > SPIKE_THRESHOLD_PCT
    in a single week relative to the previous week.

    Args:
        country_df : DataFrame for one country (sorted by Date)
        country    : Country name (for the alert dict)

    Returns:
        List of alert dicts (may be empty)
    """
    alerts = []
    recent = country_df.sort_values("Date").tail(LOOKBACK_WEEKS).copy()
    recent["pct_change"] = recent["Petrol_Price_USD_per_Liter"].pct_change() * 100

    spikes = recent[recent["pct_change"].abs() > SPIKE_THRESHOLD_PCT]

    for _, row in spikes.iterrows():
        pct = float(row["pct_change"])
        severity = "critical" if abs(pct) > 25 else ("high" if abs(pct) > 15 else "medium")
        alerts.append({
            "country":  country,
            "type":     "SPIKE",
            "message":  generate_alert_message(country, "SPIKE", spike_pct=pct),
            "date":     str(row["Date"].date()),
            "severity": severity
        })
    return alerts


def _detect_trend_reversal(country_df: pd.DataFrame, country: str) -> List[Dict]:
    """
    Detect when a country's price direction reverses (falling → rising or vice versa).

    Compares the first half and second half of the lookback window.

    Args:
        country_df : DataFrame for one country (sorted by Date)
        country    : Country name

    Returns:
        List of alert dicts (0 or 1 item)
    """
    alerts = []
    recent = country_df.sort_values("Date").tail(LOOKBACK_WEEKS)

    if len(recent) < 4:
        return alerts

    prices = recent["Petrol_Price_USD_per_Liter"].values
    mid = len(prices) // 2

    first_half_trend  = "rising" if prices[mid - 1] > prices[0]  else "falling"
    second_half_trend = "rising" if prices[-1]      > prices[mid] else "falling"

    if first_half_trend != second_half_trend:
        alerts.append({
            "country":  country,
            "type":     "TREND_REVERSAL",
            "message":  generate_alert_message(
                            country, "TREND_REVERSAL",
                            from_trend=first_half_trend,
                            to_trend=second_half_trend
                        ),
            "date":     str(recent.iloc[-1]["Date"].date()),
            "severity": "medium"
        })
    return alerts


def _detect_high_volatility(country_df: pd.DataFrame, country: str) -> List[Dict]:
    """
    Detect if recent 28-day volatility is above the threshold.

    Uses the Petrol_28d_vol column (pre-computed in the CSV)
    or computes it live if missing.

    Args:
        country_df : DataFrame for one country
        country    : Country name

    Returns:
        List of alert dicts (0 or 1 item)
    """
    alerts = []
    recent = country_df.sort_values("Date").tail(4)

    if "Petrol_28d_vol" in recent.columns and recent["Petrol_28d_vol"].notna().any():
        vol = float(recent["Petrol_28d_vol"].dropna().iloc[-1])
    else:
        prices = recent["Petrol_Price_USD_per_Liter"]
        vol = float(prices.std() / prices.mean()) if prices.mean() > 0 else 0.0

    if vol > VOLATILITY_THRESHOLD:
        severity = "high" if vol > 0.15 else "medium"
        alerts.append({
            "country":  country,
            "type":     "HIGH_VOLATILITY",
            "message":  generate_alert_message(country, "HIGH_VOLATILITY"),
            "date":     str(recent.iloc[-1]["Date"].date()),
            "severity": severity
        })
    return alerts


def detect_alerts(country_filter: str = None) -> List[Dict]:
    """
    Scan all countries (or a specific one) and return all active alerts.

    Args:
        country_filter : If provided, only scan this country

    Returns:
        List of alert dicts sorted by severity (critical first)
    """
    df = load_data()
    countries = [country_filter] if country_filter else df["Country"].unique().tolist()

    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    all_alerts = []

    for country in countries:
        country_df = df[df["Country"] == country]
        if len(country_df) < LOOKBACK_WEEKS:
            continue

        all_alerts.extend(_detect_spike(country_df, country))
        all_alerts.extend(_detect_trend_reversal(country_df, country))
        all_alerts.extend(_detect_high_volatility(country_df, country))

    # Sort: critical → high → medium → low, then by date descending
    all_alerts.sort(key=lambda a: (severity_order.get(a["severity"], 9), a["date"]))

    return all_alerts

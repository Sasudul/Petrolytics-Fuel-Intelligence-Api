"""
schemas.py — Pydantic request/response models.

These define the exact JSON shape of every API input and output.
FastAPI uses them for automatic validation AND documentation.

Sections:
  1. Shared / base models
  2. /predict-price
  3. /risk-score
  4. /trend-analysis
  5. /country-compare
  6. /alerts
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ===========================================================================
# 1. SHARED
# ===========================================================================

class GeopoliticalEvent(BaseModel):
    """A geopolitical event that overlaps with the queried time window."""
    event: str = Field(example="Russia-Ukraine War")
    impact: str = Field(example="high")          # low / medium / high
    date_range: str = Field(example="Feb 2022 – present")


# ===========================================================================
# 2. /predict-price
# ===========================================================================

class PredictRequest(BaseModel):
    """
    Input for POST /predict-price.

    Fields:
        country     : Country name (must match CSV values, e.g. "Germany")
        target_date : ISO date string for which we want a prediction
    """
    country: str = Field(example="Brazil")
    target_date: str = Field(example="2025-06-01")


class PredictResponse(BaseModel):
    """
    Predicted petrol price for a country on a future date.

    Fields:
        country              : Echoed back from request
        target_date          : Echoed back from request
        predicted_price_usd  : Model output in USD/liter
        confidence_interval  : [low, high] 95% CI
        model                : Which ML model produced the answer
        geopolitical_events  : Any overlapping geopolitical events
    """
    country: str
    target_date: str
    predicted_price_usd: float
    confidence_interval: List[float]
    model: str
    geopolitical_events: List[str]


# ===========================================================================
# 3. /risk-score
# ===========================================================================

class RiskResponse(BaseModel):
    """
    Economic stress assessment for a country.

    Fields:
        country                : Country name
        stress_level           : STABLE / MODERATE / VOLATILE / CRISIS
        fuel_instability_score : Our proprietary FIS metric (0–100)
        alert                  : Human-readable alert message
        contributing_factors   : List of root-cause labels
    """
    country: str
    stress_level: str
    fuel_instability_score: float
    alert: str
    contributing_factors: List[str]


# ===========================================================================
# 4. /trend-analysis
# ===========================================================================

class TrendResponse(BaseModel):
    """
    Price trend and volatility metrics for a country over N months.

    Fields:
        country                : Country name
        period_months          : Look-back window in months
        trend                  : "rising" / "falling" / "stable"
        growth_rate_monthly    : Average monthly change in %
        volatility_index       : Std dev of price changes
        economic_insight       : NL-generated insight string
        geopolitical_overlay   : Events active during the period
    """
    country: str
    period_months: int
    trend: str
    growth_rate_monthly: float
    volatility_index: float
    economic_insight: str
    geopolitical_overlay: List[GeopoliticalEvent]


# ===========================================================================
# 5. /country-compare
# ===========================================================================

class CountryMetric(BaseModel):
    """Metrics for a single country in a comparison."""
    country: str
    avg_price_usd: float
    fis_score: float
    stress_level: str
    trend: str


class CompareResponse(BaseModel):
    """
    Side-by-side comparison of multiple countries.

    Fields:
        comparison    : List of per-country metrics
        most_stable   : Country with lowest FIS
        most_volatile : Country with highest FIS
    """
    comparison: List[CountryMetric]
    most_stable: str
    most_volatile: str


# ===========================================================================
# 6. /alerts
# ===========================================================================

class Alert(BaseModel):
    """
    A single alert about unusual price activity.

    Fields:
        country    : Affected country
        type       : SPIKE / TREND_REVERSAL / HIGH_VOLATILITY
        message    : Human-readable description
        date       : When the event was detected
        severity   : low / medium / high / critical
    """
    country: str
    type: str
    message: str
    date: str
    severity: str


class AlertsResponse(BaseModel):
    """Response wrapper for GET /alerts."""
    total: int
    alerts: List[Alert]

"""
services/insight_generator.py — Smart natural language insight generator.

Converts numerical metrics into human-readable economic summaries
WITHOUT calling any external LLM — it uses rule-based logic on the
actual data. This keeps the system reliable and offline-capable.

Functions:
    generate_trend_insight()  : Explains a country's price trend
    generate_risk_narrative() : Explains a country's risk score
    generate_alert_message()  : Creates a spike/reversal alert text
"""
import pandas as pd
from typing import Optional


def generate_trend_insight(
    country: str,
    trend: str,
    growth_rate: float,
    volatility: float,
    event_names: list,
    months: int
) -> str:
    """
    Generate a plain-English sentence summarizing the price trend.

    Logic tree:
        1. Describe direction (rising / falling / stable)
        2. Mention the growth rate magnitude (sharp / gradual / mild)
        3. Attach geopolitical context if events exist

    Args:
        country      : Country name
        trend        : "rising" / "falling" / "stable"
        growth_rate  : Average monthly % change
        volatility   : Price standard deviation over the period
        event_names  : Geopolitical events active during window
        months       : Look-back period

    Returns:
        Human-readable insight string (1-2 sentences)
    """
    # Magnitude qualifier
    abs_rate = abs(growth_rate)
    if abs_rate > 5:
        magnitude = "sharply"
    elif abs_rate > 2:
        magnitude = "steadily"
    else:
        magnitude = "mildly"

    # Direction sentence
    if trend == "rising":
        direction_text = f"Fuel prices in {country} are rising {magnitude} ({growth_rate:+.1f}% avg/month)"
    elif trend == "falling":
        direction_text = f"Fuel prices in {country} are falling {magnitude} ({growth_rate:+.1f}% avg/month)"
    else:
        direction_text = f"Fuel prices in {country} have been stable over the past {months} months"

    # Volatility qualifier
    if volatility > 0.10:
        vol_text = ", with high intra-period turbulence."
    elif volatility > 0.05:
        vol_text = ", with moderate price swings."
    else:
        vol_text = ", with low price fluctuations."

    # Geopolitical context
    if event_names:
        event_text = f" This trend is likely influenced by: {', '.join(event_names)}."
    else:
        event_text = " No major geopolitical events detected in this window."

    return direction_text + vol_text + event_text


def generate_risk_narrative(
    country: str,
    stress_level: str,
    fis: float,
    factors: list
) -> str:
    """
    Generate a plain-English alert message for the /risk-score endpoint.

    Args:
        country      : Country name
        stress_level : STABLE / MODERATE / VOLATILE / CRISIS
        fis          : Fuel Instability Score
        factors      : Root-cause labels from get_contributing_factors()

    Returns:
        One or two sentences describing the risk situation
    """
    factor_text = ", ".join(factors) if factors else "mixed signals"

    messages = {
        "STABLE": (
            f"{country} shows stable fuel market conditions (FIS {fis:.1f}/100). "
            f"No significant stress signals detected."
        ),
        "MODERATE": (
            f"{country} is experiencing moderate fuel market stress (FIS {fis:.1f}/100). "
            f"Contributing factors include: {factor_text}. Monitor closely."
        ),
        "VOLATILE": (
            f"⚠️ High volatility detected in {country} (FIS {fis:.1f}/100). "
            f"Key drivers: {factor_text}. Price swings expected to continue."
        ),
        "CRISIS": (
            f"🚨 CRISIS-level instability in {country} (FIS {fis:.1f}/100). "
            f"Severe drivers: {factor_text}. Immediate economic attention warranted."
        )
    }
    return messages.get(stress_level, f"Fuel market status for {country}: {stress_level}.")


def generate_alert_message(
    country: str,
    alert_type: str,
    spike_pct: Optional[float] = None,
    from_trend: Optional[str] = None,
    to_trend: Optional[str] = None
) -> str:
    """
    Generate an alert notification message for the /alerts endpoint.

    Args:
        country    : Country name
        alert_type : "SPIKE" / "TREND_REVERSAL" / "HIGH_VOLATILITY"
        spike_pct  : % price change for SPIKE alerts
        from_trend : Previous trend for TREND_REVERSAL
        to_trend   : New trend for TREND_REVERSAL

    Returns:
        Human-readable alert string
    """
    if alert_type == "SPIKE" and spike_pct is not None:
        return (
            f"Fuel price spike of {spike_pct:.1f}% detected in {country}. "
            f"Immediate price relief unlikely without policy intervention."
        )
    elif alert_type == "TREND_REVERSAL":
        return (
            f"Price trend in {country} has reversed from {from_trend} "
            f"to {to_trend}. Market reassessment may be needed."
        )
    elif alert_type == "HIGH_VOLATILITY":
        return (
            f"High volatility alert for {country}. "
            f"Prices are fluctuating significantly — plan fuel budgets conservatively."
        )
    else:
        return f"Unusual fuel market activity detected in {country}."

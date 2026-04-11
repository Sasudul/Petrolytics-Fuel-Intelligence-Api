"""
services/risk_engine.py — Economic risk scoring service.

Orchestrates the Fuel Instability Score calculation:
  1. Load country data
  2. Compute FIS via volatility.py
  3. Classify stress level
  4. Extract contributing factors
  5. Generate narrative alert

Functions:
    compute_risk_score() : Full risk assessment for one country
"""
from app.services.data_loader import get_country_data
from app.services.volatility import compute_fis, classify_stress_level, get_contributing_factors
from app.services.insight_generator import generate_risk_narrative


def compute_risk_score(country: str) -> dict:
    """
    Full risk assessment pipeline for a country.

    Steps:
      1. Load country-specific DataFrame
      2. Compute the Fuel Instability Score (FIS)
      3. Classify it into a stress level category
      4. Extract root-cause factors from the latest data row
      5. Generate a human-readable narrative

    Args:
        country : Country name (must exist in the dataset)

    Returns:
        dict with: country, stress_level, fis, alert, factors
    """
    df = get_country_data(country)

    fis          = compute_fis(df)
    stress_level = classify_stress_level(fis)
    factors      = get_contributing_factors(df)
    alert        = generate_risk_narrative(country, stress_level, fis, factors)

    return {
        "country":      country,
        "stress_level": stress_level,
        "fis":          fis,
        "alert":        alert,
        "factors":      factors
    }

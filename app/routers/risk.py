"""
routers/risk.py — GET /risk-score endpoint.

Returns the Fuel Instability Score (FIS) and economic stress
classification for a given country.

Endpoint:
    GET /risk-score?country=Brazil
"""
from fastapi import APIRouter, Query, HTTPException
from app.schemas import RiskResponse
from app.services.risk_engine import compute_risk_score

router = APIRouter()


@router.get(
    "/risk-score",
    response_model=RiskResponse,
    summary="Get economic risk score for a country",
    description=(
        "Computes the proprietary Fuel Instability Score (FIS) on a 0-100 scale. "
        "Returns stress level (STABLE/MODERATE/VOLATILE/CRISIS), "
        "a plain-English alert message, and root-cause factors."
    ),
    tags=["Risk Analysis"]
)
def get_risk_score(
    country: str = Query(..., example="Brazil", description="Country name from dataset")
):
    """
    Steps:
      1. Call compute_risk_score() → {country, stress_level, fis, alert, factors}
      2. Return RiskResponse JSON

    Raises:
        422 : Country not found
        500 : Unexpected computation error
    """
    try:
        result = compute_risk_score(country)

        return RiskResponse(
            country=result["country"],
            stress_level=result["stress_level"],
            fuel_instability_score=result["fis"],
            alert=result["alert"],
            contributing_factors=result["factors"]
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk scoring failed: {str(e)}")

"""
routers/alerts.py — GET /alerts endpoint.

Scans the dataset for recent price spikes, trend reversals,
and high volatility across all countries (or one specific country).

Endpoint:
    GET /alerts
    GET /alerts?country=Brazil
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from app.schemas import AlertsResponse, Alert
from app.services.alert_system import detect_alerts

router = APIRouter()


@router.get(
    "/alerts",
    response_model=AlertsResponse,
    summary="Get active fuel price alerts",
    description=(
        "Scans recent data for unusual activity: price spikes (>10%), "
        "trend reversals, and high volatility. Optionally filter by country. "
        "Alerts are sorted: critical → high → medium → low."
    ),
    tags=["Alerts"]
)
def get_alerts(
    country: Optional[str] = Query(
        None,
        example="Brazil",
        description="Optional: filter alerts for one country only"
    )
):
    """
    Steps:
      1. Call detect_alerts() with optional country filter
      2. Convert raw dicts into Alert schema objects
      3. Return AlertsResponse

    Raises:
        500 : Unexpected scanning error
    """
    try:
        raw_alerts = detect_alerts(country_filter=country)

        alert_objects = [
            Alert(
                country  = a["country"],
                type     = a["type"],
                message  = a["message"],
                date     = a["date"],
                severity = a["severity"]
            )
            for a in raw_alerts
        ]

        return AlertsResponse(
            total=len(alert_objects),
            alerts=alert_objects
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alert scan failed: {str(e)}")

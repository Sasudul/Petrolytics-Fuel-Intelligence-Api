"""
routers/trends.py — GET /trend-analysis endpoint.

Returns growth rate, volatility, trend direction,
a geopolitical overlay, and an AI-generated economic insight
for a country over a specified look-back window.

Endpoint:
    GET /trend-analysis?country=Brazil&months=6
"""
import pandas as pd
from fastapi import APIRouter, Query, HTTPException
from app.schemas import TrendResponse, GeopoliticalEvent
from app.services.data_loader import get_country_data, get_geopolitical_events
from app.services.volatility import compute_fis
from app.services.insight_generator import generate_trend_insight

router = APIRouter()


@router.get(
    "/trend-analysis",
    response_model=TrendResponse,
    summary="Analyze price trend for a country over N months",
    description=(
        "Computes price direction (rising/falling/stable), monthly growth rate, "
        "and 28-day volatility. Overlays geopolitical events on the time window "
        "and generates a plain-English economic insight."
    ),
    tags=["Trend Analysis"]
)
def get_trend_analysis(
    country: str  = Query(..., example="Brazil"),
    months:  int  = Query(6, ge=1, le=120, description="Lookback window in months")
):
    """
    Steps:
      1. Load country data, filter to last N months
      2. Calculate growth rate (weekly % change averaged)
      3. Determine trend direction (rising/falling/stable)
      4. Get volatility from Petrol_28d_vol or compute live
      5. Find active geopolitical events in the window
      6. Generate NL insight
      7. Return TrendResponse

    Raises:
        422 : Country not found or too few data points
        500 : Unexpected error
    """
    try:
        df = get_country_data(country)

        # --- Filter to last N months ---
        cutoff = df["Date"].max() - pd.DateOffset(months=months)
        window = df[df["Date"] >= cutoff].copy()

        if len(window) < 2:
            raise ValueError(f"Not enough data for {country} in last {months} months.")

        prices = window["Petrol_Price_USD_per_Liter"]

        # --- Growth rate: average weekly % change ---
        pct_changes = prices.pct_change().dropna() * 100
        growth_rate = float(pct_changes.mean())

        # --- Trend direction ---
        first_price = float(prices.iloc[0])
        last_price  = float(prices.iloc[-1])
        change_pct  = ((last_price - first_price) / first_price) * 100

        if change_pct > 3:
            trend = "rising"
        elif change_pct < -3:
            trend = "falling"
        else:
            trend = "stable"

        # --- Volatility ---
        if "Petrol_28d_vol" in window.columns and window["Petrol_28d_vol"].notna().any():
            volatility = float(window["Petrol_28d_vol"].dropna().iloc[-1])
        else:
            volatility = float(prices.std())

        # --- Geopolitical events overlay ---
        events_raw = get_geopolitical_events(
            window,
            start_date=window["Date"].min(),
            end_date=window["Date"].max()
        )

        event_objects = [
            GeopoliticalEvent(
                event=e,
                impact="high" if window.loc[
                    window["Event_Description"] == e, "Geopolitical_Risk_Index"
                ].mean() > 40 else "medium",
                date_range=f"{window['Date'].min().strftime('%b %Y')} – {window['Date'].max().strftime('%b %Y')}"
            )
            for e in events_raw
        ]

        # --- Generate NL insight ---
        insight = generate_trend_insight(
            country=country,
            trend=trend,
            growth_rate=growth_rate,
            volatility=volatility,
            event_names=events_raw,
            months=months
        )

        return TrendResponse(
            country=country,
            period_months=months,
            trend=trend,
            growth_rate_monthly=round(growth_rate, 3),
            volatility_index=round(volatility, 5),
            economic_insight=insight,
            geopolitical_overlay=event_objects
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trend analysis failed: {str(e)}")

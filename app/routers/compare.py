"""
routers/compare.py — GET /country-compare endpoint.

Compares multiple countries side-by-side on:
  - Average petrol price
  - Fuel Instability Score (FIS)
  - Stress level
  - Price trend direction

Endpoint:
    GET /country-compare?countries=Brazil,China,India
"""
from fastapi import APIRouter, Query, HTTPException
from typing import List
from app.schemas import CompareResponse, CountryMetric
from app.services.data_loader import get_country_data
from app.services.volatility import compute_fis, classify_stress_level

router = APIRouter()


@router.get(
    "/country-compare",
    response_model=CompareResponse,
    summary="Compare fuel metrics across multiple countries",
    description=(
        "Accepts a comma-separated list of country names and returns "
        "a ranked comparison including avg price, FIS score, stress level, "
        "and trend. Highlights the most stable and most volatile country."
    ),
    tags=["Comparison"]
)
def compare_countries(
    countries: str = Query(
        ...,
        example="Brazil,China,India",
        description="Comma-separated list of country names"
    )
):
    """
    Steps:
      1. Parse comma-separated countries
      2. For each country: compute FIS, avg price, trend
      3. Sort by FIS ascending (most stable first)
      4. Identify most_stable and most_volatile
      5. Return CompareResponse

    Raises:
        422 : Any country not found, or too few countries
        500 : Unexpected errors
    """
    try:
        country_list = [c.strip() for c in countries.split(",") if c.strip()]

        if len(country_list) < 2:
            raise ValueError("Please provide at least 2 countries to compare.")

        metrics: List[CountryMetric] = []

        for country in country_list:
            df = get_country_data(country)  # raises ValueError if not found

            avg_price = float(df["Petrol_Price_USD_per_Liter"].mean())
            fis       = compute_fis(df)
            stress    = classify_stress_level(fis)

            # Trend: compare first vs last price
            prices     = df.sort_values("Date")["Petrol_Price_USD_per_Liter"]
            first, last = float(prices.iloc[0]), float(prices.iloc[-1])
            change_pct  = ((last - first) / first) * 100
            trend = "rising" if change_pct > 3 else ("falling" if change_pct < -3 else "stable")

            metrics.append(CountryMetric(
                country=country,
                avg_price_usd=round(avg_price, 4),
                fis_score=fis,
                stress_level=stress,
                trend=trend
            ))

        # Sort by FIS ascending (stable first)
        metrics.sort(key=lambda m: m.fis_score)

        most_stable   = metrics[0].country
        most_volatile = metrics[-1].country

        return CompareResponse(
            comparison=metrics,
            most_stable=most_stable,
            most_volatile=most_volatile
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")

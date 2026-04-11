"""
routers/predict.py — POST /predict-price endpoint.

Takes a country + target date and returns an ML-predicted
petrol price with confidence interval and event context.

Endpoint:
    POST /predict-price
    Body: { "country": "Brazil", "target_date": "2025-06-01" }
"""
from fastapi import APIRouter, HTTPException
from app.schemas import PredictRequest, PredictResponse
from app.services.predictor import predict_price
from app.services.data_loader import get_country_data, get_geopolitical_events
import pandas as pd

router = APIRouter()


@router.post(
    "/predict-price",
    response_model=PredictResponse,
    summary="Predict future fuel price for a country",
    description=(
        "Uses an XGBoost ML model (or linear fallback) to predict "
        "petrol price on a future date. Also returns overlapping "
        "geopolitical events and a 95% confidence interval."
    ),
    tags=["Prediction"]
)
def get_price_prediction(request: PredictRequest):
    """
    Steps:
      1. Validate country exists in dataset
      2. Call predict_price() service → {predicted, lower, upper, model_name}
      3. Find geopolitical events near the target date
      4. Return PredictResponse JSON

    Raises:
        422 : If country name is invalid
        500 : If an unexpected error occurs during inference
    """
    try:
        # --- Step 1: Run ML prediction ---
        result = predict_price(request.country, request.target_date)

        # --- Step 2: Get overlapping geopolitical events ---
        country_df = get_country_data(request.country)
        target_dt  = pd.Timestamp(request.target_date)
        events = get_geopolitical_events(
            country_df,
            start_date=target_dt - pd.Timedelta(weeks=8),
            end_date=target_dt
        )

        return PredictResponse(
            country=request.country,
            target_date=request.target_date,
            predicted_price_usd=result["predicted"],
            confidence_interval=[result["lower"], result["upper"]],
            model=result["model_name"],
            geopolitical_events=events
        )

    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

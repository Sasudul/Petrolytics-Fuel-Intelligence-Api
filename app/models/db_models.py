"""
models/db_models.py — SQLAlchemy ORM table definitions.

Every class here maps to one PostgreSQL table.
Calling Base.metadata.create_all(engine) creates all tables.

Tables:
  ├── fuel_prices          Raw + enriched price history
  ├── predictions          ML model prediction results
  ├── risk_scores          Computed Fuel Instability Scores (FIS)
  └── query_logs           Audit trail of API calls
"""
from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Text, Boolean
)
from sqlalchemy.sql import func
from app.database import Base


# ---------------------------------------------------------------------------
# Table 1 — fuel_prices
# Stores cleaned CSV rows. One row = one country + one week.
# ---------------------------------------------------------------------------
class FuelPrice(Base):
    __tablename__ = "fuel_prices"

    id = Column(Integer, primary_key=True, index=True)

    # Time & location
    date = Column(DateTime, nullable=False, index=True)
    country = Column(String(100), nullable=False, index=True)
    region = Column(String(100))

    # Core price columns (USD)
    petrol_price = Column(Float)           # Petrol per liter
    diesel_price = Column(Float)           # Diesel per liter
    natural_gas_price = Column(Float)      # Natural gas per MMBtu
    crude_oil_price = Column(Float)        # Crude oil per barrel

    # Macro indicators
    inflation_rate = Column(Float)
    exchange_rate = Column(Float)
    gdp_growth = Column(Float)

    # Supply/demand/risk indexes
    supply_index = Column(Float)
    demand_index = Column(Float)
    geopolitical_risk_index = Column(Float)

    # Event tagging
    event_flag = Column(Integer, default=0)    # 1 = geopolitical event active
    event_description = Column(Text)

    # Subsidy & tax
    currency_devaluation = Column(Float)
    subsidy_level = Column(String(50))
    tax_rate = Column(Float)

    # Pre-computed features from the CSV
    petrol_7d_ma = Column(Float)            # 7-day moving average
    petrol_28d_vol = Column(Float)          # 28-day volatility (std dev)
    petrol_lag_1 = Column(Float)            # Previous week price
    crude_lag_1 = Column(Float)             # Previous week crude

    # Timestamp stored by DB
    created_at = Column(DateTime, server_default=func.now())


# ---------------------------------------------------------------------------
# Table 2 — predictions
# Stores every ML model response for a country+date query.
# ---------------------------------------------------------------------------
class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    country = Column(String(100), nullable=False)
    target_date = Column(DateTime, nullable=False)
    predicted_price = Column(Float)
    confidence_low = Column(Float)          # Lower bound of interval
    confidence_high = Column(Float)         # Upper bound of interval
    model_used = Column(String(50))         # e.g. "xgboost"
    created_at = Column(DateTime, server_default=func.now())


# ---------------------------------------------------------------------------
# Table 3 — risk_scores
# Stores Fuel Instability Score (FIS) and stress level per country+date.
# ---------------------------------------------------------------------------
class RiskScore(Base):
    __tablename__ = "risk_scores"

    id = Column(Integer, primary_key=True, index=True)
    country = Column(String(100), nullable=False)
    computed_at = Column(DateTime, nullable=False)
    fis_score = Column(Float)              # 0–100 Fuel Instability Score
    stress_level = Column(String(20))      # STABLE / MODERATE / VOLATILE / CRISIS
    alert_message = Column(Text)
    created_at = Column(DateTime, server_default=func.now())


# ---------------------------------------------------------------------------
# Table 4 — query_logs
# Tracks every API call for analytics (who asked what, when).
# ---------------------------------------------------------------------------
class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, index=True)
    endpoint = Column(String(100))         # e.g. "/predict-price"
    params = Column(Text)                  # JSON string of request params
    response_code = Column(Integer)        # HTTP status code
    created_at = Column(DateTime, server_default=func.now())

"""
config.py — Central configuration loader.

Reads environment variables from .env and exposes them
as a clean Settings object used across the entire app.
"""
import os
from dotenv import load_dotenv

# Load .env file from the project root
load_dotenv()


class Settings:
    """
    Holds all runtime configuration for the application.

    Attributes:
        DATABASE_URL  : Full PostgreSQL connection string.
        CSV_PATH      : Absolute path to the raw fuel prices CSV.
        MODELS_DIR    : Directory where trained ML models (.pkl) are saved.

    Usage:
        from app.config import settings
        conn = create_engine(settings.DATABASE_URL)
    """
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/fuel_intelligence"
    )
    CSV_PATH: str = os.getenv(
        "CSV_PATH",
        r"d:\Work\Sasudul\Petrolytics-Fuel-Intelligence-Api\petrol_gas_price_analysis_clean.csv"
    )
    MODELS_DIR: str = os.getenv(
        "MODELS_DIR",
        r"d:\Work\Sasudul\Petrolytics-Fuel-Intelligence-Api\models_saved"
    )


# Singleton — import this everywhere instead of re-reading env
settings = Settings()

"""
services/data_loader.py — CSV → pandas DataFrame loader with caching.

Loads the raw fuel prices CSV once into memory and keeps it as
a module-level singleton so subsequent API calls skip the disk read.

Functions:
    load_data()             : Returns the full cleaned DataFrame
    get_country_data()      : Filters data for a single country
    get_available_countries(): Returns sorted list of all countries
    get_geopolitical_events(): Returns events active in a date range
"""
import pandas as pd
from functools import lru_cache
from app.config import settings

# ---------------------------------------------------------------------------
# Module-level cache — populated lazily on first call
# ---------------------------------------------------------------------------
_df_cache: pd.DataFrame = None


def load_data() -> pd.DataFrame:
    """
    Load and clean the CSV dataset.

    Returns a DataFrame with:
      - Date parsed as datetime
      - Rows sorted by Country + Date
      - No trailing whitespace in string columns

    Raises:
        FileNotFoundError : If the CSV path in settings is wrong
    """
    global _df_cache

    if _df_cache is not None:
        return _df_cache  # Serve from memory cache

    df = pd.read_csv(settings.CSV_PATH)

    # --- Parse date column ---
    df["Date"] = pd.to_datetime(df["Date"])

    # --- Sort so time-series operations work correctly ---
    df = df.sort_values(["Country", "Date"]).reset_index(drop=True)

    # --- Clean string columns ---
    df["Country"] = df["Country"].str.strip()
    df["Region"]  = df["Region"].str.strip()

    # --- Rename columns with spaces for easier attribute access ---
    df = df.rename(columns={
        "Inflation_Rate (%)": "Inflation_Rate",
        "GDP_Growth (%)":     "GDP_Growth"
    })

    # --- Fill missing feature columns with column mean per country ---
    numeric_cols = [
        "Petrol_7d_MA", "Petrol_28d_vol", "Petrol_lag_1", "Crude_lag_1"
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df.groupby("Country")[col].transform(
                lambda x: x.fillna(x.mean())
            )

    _df_cache = df
    return df


def get_country_data(country: str) -> pd.DataFrame:
    """
    Filter the dataset for a single country.

    Args:
        country : Country name (case-sensitive, matches CSV values)

    Returns:
        DataFrame with only rows for that country, sorted by Date

    Raises:
        ValueError : If country not found in dataset
    """
    df = load_data()
    country_df = df[df["Country"] == country].copy()

    if country_df.empty:
        available = df["Country"].unique().tolist()
        raise ValueError(
            f"Country '{country}' not found. "
            f"Available: {available[:10]}..."
        )
    return country_df


def get_available_countries() -> list:
    """Return sorted list of all unique country names in the dataset."""
    df = load_data()
    return sorted(df["Country"].unique().tolist())


def get_geopolitical_events(
    df: pd.DataFrame,
    start_date: pd.Timestamp,
    end_date: pd.Timestamp
) -> list:
    """
    Return unique event names active (Event_Flag==1) in a date window.

    Args:
        df         : Country-filtered DataFrame
        start_date : Start of query window
        end_date   : End of query window

    Returns:
        List of unique event description strings (may be empty)
    """
    mask = (
        (df["Date"] >= start_date) &
        (df["Date"] <= end_date) &
        (df["Event_Flag"] == 1)
    )
    events = df.loc[mask, "Event_Description"].dropna().unique().tolist()
    return [e for e in events if e and str(e).strip()]

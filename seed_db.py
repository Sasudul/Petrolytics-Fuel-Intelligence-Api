"""
seed_db.py — Populate the fuel_prices table from the CSV.

Run this ONCE after train_model.py to seed the PostgreSQL database.
The FastAPI app works entirely from in-memory CSV cache, but the DB
provides historical storage and analytics potential.

Usage:
    cd d:\\Work\\Sasudul\\Petrolytics-Fuel-Intelligence-Api
    python seed_db.py
"""
import sys
import pandas as pd
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.models.db_models import FuelPrice
from app.config import settings

# Batch size for DB inserts (prevents memory overload)
BATCH_SIZE = 500


def seed():
    """
    Read all rows from the CSV and insert them into the fuel_prices table.

    Uses batch inserts (BATCH_SIZE rows at a time) to avoid
    PostgreSQL timeouts on large datasets.
    """
    print("🐘 Creating all tables...")
    Base.metadata.create_all(bind=engine)

    print(f"📂 Loading: {settings.CSV_PATH}")
    df = pd.read_csv(settings.CSV_PATH)
    df["Date"] = pd.to_datetime(df["Date"])

    # Rename columns with special characters
    df = df.rename(columns={
        "Inflation_Rate (%)": "Inflation_Rate",
        "GDP_Growth (%)":     "GDP_Growth"
    })

    total = len(df)
    print(f"📊 {total:,} rows to insert into fuel_prices table...\n")

    db: Session = SessionLocal()
    batch = []
    inserted = 0

    try:
        for _, row in df.iterrows():
            record = FuelPrice(
                date                   = row["Date"],
                country                = str(row["Country"]).strip(),
                region                 = str(row.get("Region", "")).strip(),
                petrol_price           = float(row.get("Petrol_Price_USD_per_Liter") or 0),
                diesel_price           = float(row.get("Diesel_Price_USD_per_Liter") or 0),
                natural_gas_price      = float(row.get("Natural_Gas_Price_USD_per_MMBtu") or 0),
                crude_oil_price        = float(row.get("Crude_Oil_Price_USD_per_Barrel") or 0),
                inflation_rate         = float(row.get("Inflation_Rate") or 0),
                exchange_rate          = float(row.get("Exchange_Rate_vs_USD") or 0),
                gdp_growth             = float(row.get("GDP_Growth") or 0),
                supply_index           = float(row.get("Supply_Index") or 0),
                demand_index           = float(row.get("Demand_Index") or 0),
                geopolitical_risk_index= float(row.get("Geopolitical_Risk_Index") or 0),
                event_flag             = int(row.get("Event_Flag") or 0),
                event_description      = str(row.get("Event_Description") or ""),
                currency_devaluation   = float(row.get("Currency_Devaluation (%)") or 0),
                subsidy_level          = str(row.get("Subsidy_Level") or ""),
                tax_rate               = float(row.get("Tax_Rate_on_Fuel (%)") or 0),
                petrol_7d_ma           = float(row.get("Petrol_7d_MA") or 0),
                petrol_28d_vol         = float(row.get("Petrol_28d_vol") or 0),
                petrol_lag_1           = float(row.get("Petrol_lag_1") or 0),
                crude_lag_1            = float(row.get("Crude_lag_1") or 0),
            )
            batch.append(record)

            if len(batch) >= BATCH_SIZE:
                db.bulk_save_objects(batch)
                db.commit()
                inserted += len(batch)
                batch = []
                print(f"  ✅ Inserted {inserted:,}/{total:,} rows...")

        # Insert remaining batch
        if batch:
            db.bulk_save_objects(batch)
            db.commit()
            inserted += len(batch)

        print(f"\n🎉 Done! {inserted:,} rows inserted into fuel_prices table.")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error during seeding: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()

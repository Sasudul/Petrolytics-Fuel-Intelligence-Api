"""
main.py — FastAPI application entry point.

This is the root of the entire web API.

What happens here:
  1. App is created with metadata for Swagger docs
  2. All DB tables are created on startup (if they don't exist)
  3. CSV data is pre-loaded into memory on startup
  4. All 5 routers are registered under their paths
  5. CORS is enabled for local development

Run command:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

Then open: http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, Base
from app.routers import predict, risk, trends, compare, alerts
from app.services.data_loader import load_data

# ---------------------------------------------------------------------------
# Create tables if they don't exist
# This runs once when the server starts.
# ---------------------------------------------------------------------------
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Create the FastAPI application with rich metadata
# (used by Swagger UI at /docs and ReDoc at /redoc)
# ---------------------------------------------------------------------------
app = FastAPI(
    title="🛢️ Petrolytics — Global Fuel Intelligence API",
    description=(
        "AI-powered fuel price intelligence system.\n\n"
        "Features:\n"
        "- **Price Prediction** using XGBoost ML models\n"
        "- **Fuel Instability Score (FIS)** — proprietary 0–100 stability metric\n"
        "- **Geopolitical Event Overlay** — wars, crises, COVID impact\n"
        "- **Real-time Alerts** — spike detection, trend reversals\n"
        "- **Country Comparison** — side-by-side economic analysis\n\n"
        "Data: Weekly global fuel prices (2015–2026), "
        "covering 10+ countries across all major regions."
    ),
    version="1.0.0",
    contact={
        "name": "Petrolytics Intelligence Platform",
        "email": "hello@petrolytics.ai"
    },
    license_info={"name": "MIT"}
)

# ---------------------------------------------------------------------------
# CORS — allows browser-based clients and Swagger UI to work
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)


# ---------------------------------------------------------------------------
# Startup event — pre-load CSV data into memory so the first
# API request doesn't pay the disk I/O cost
# ---------------------------------------------------------------------------
@app.on_event("startup")
def preload_data():
    """
    Pre-loads the full dataset into module-level cache on startup.
    This avoids a slow first-request for every worker process.
    """
    print("📊 Pre-loading fuel dataset into memory...")
    df = load_data()
    print(f"✅ Loaded {len(df):,} rows across {df['Country'].nunique()} countries.")


# ---------------------------------------------------------------------------
# Register all 5 routers
# ---------------------------------------------------------------------------
app.include_router(predict.router, prefix="/api/v1")
app.include_router(risk.router,    prefix="/api/v1")
app.include_router(trends.router,  prefix="/api/v1")
app.include_router(compare.router, prefix="/api/v1")
app.include_router(alerts.router,  prefix="/api/v1")


# ---------------------------------------------------------------------------
# Root health-check endpoint
# ---------------------------------------------------------------------------
@app.get("/", tags=["Health"])
def root():
    """
    Health-check endpoint.

    Returns:
        JSON with API name, version, and link to interactive docs.
    """
    return {
        "api":     "Petrolytics Fuel Intelligence API",
        "version": "1.0.0",
        "status":  "online",
        "docs":    "/docs"
    }


@app.get("/health", tags=["Health"])
def health():
    """Simple liveness check for deployment monitoring."""
    return {"status": "healthy"}

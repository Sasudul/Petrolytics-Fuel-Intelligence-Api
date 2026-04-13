"""
main.py — FastAPI application entry point.

This is the root of the entire web API.
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html

from app.database import engine, Base
from app.routers import predict, risk, trends, compare, alerts
from app.services.data_loader import load_data, get_available_countries

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

# Create the FastAPI application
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
    docs_url=None,    # Disable default so we can apply custom Zapier theme
    redoc_url=None,
    contact={
        "name": "Petrolytics Intelligence Platform",
        "email": "hello@petrolytics.ai"
    },
    license_info={"name": "MIT"}
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.on_event("startup")
def preload_data():
    print("📊 Pre-loading fuel dataset into memory...")
    try:
        df = load_data()
        print(f"✅ Loaded {len(df):,} rows across {df['Country'].nunique()} countries.")
    except Exception as e:
        print(f"⚠️ Could not load CSV data on startup: {e}")

# Register all routes
app.include_router(predict.router, prefix="/api/v1")
app.include_router(risk.router,    prefix="/api/v1")
app.include_router(trends.router,  prefix="/api/v1")
app.include_router(compare.router, prefix="/api/v1")
app.include_router(alerts.router,  prefix="/api/v1")

@app.get("/api/v1/countries", tags=["Meta"])
def get_countries():
    """Returns a list of all available countries in the dataset."""
    return get_available_countries()

@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui_html():
    """Custom Swagger endpoint pulling the Zapier-themed CSS."""
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - API Specs",
        swagger_css_url="/swagger.css"
    )

@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}

# Mount frontend directory to serve everything else (index.html, JS, CSS)
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
else:
    @app.get("/", tags=["Health"])
    def root():
        return {
            "api":     "Petrolytics Fuel Intelligence API",
            "version": "1.0.0",
            "status":  "online",
            "docs":    "/docs"
        }

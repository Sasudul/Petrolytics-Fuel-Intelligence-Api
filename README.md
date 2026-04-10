# Petrolytics — Global Fuel Intelligence API

Petrolytics is a FastAPI backend that analyzes global petrol and gas prices to provide predictive insights, trend analytics, and risk detection via a REST API. It uses a trained ML model and stores prediction history in PostgreSQL.

## Features
- Fuel price prediction (time-series based)
- Country-wise trend analytics
- Volatility-based risk detection
- Prediction history storage (PostgreSQL)
- Swagger/OpenAPI documentation

## Tech Stack
- **API:** Python, FastAPI
- **Database:** PostgreSQL
- **Data/ML:** Pandas, NumPy, Scikit-learn
- **Model Serialization:** Joblib

## Project Structure
```text
petrolytics-fuel-intelligence-api/
├── app/
│   ├── main.py
│   ├── model.py
│   ├── database.py
│   ├── schemas.py
│   └── routes/
│       ├── predict.py
│       ├── risk.py
│       └── analytics.py
├── notebooks/
│   └── data_analysis.ipynb
├── model.pkl
├── requirements.txt
└── README.md
```

## Requirements
- Python 3.10+ (recommended)
- PostgreSQL (if using persistence)

## Setup & Run
### 1) Clone
```bash
git clone https://github.com/Sasudul/Petrolytics-Fuel-Intelligence-Api.git
cd Petrolytics-Fuel-Intelligence-Api
```

### 2) Create virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3) Install dependencies
```bash
pip install -r requirements.txt
```

### 4) Configure environment variables
Create a `.env` file (or export env vars) with your database connection string:

```bash
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DB_NAME
```

> If your code uses a different env var name (e.g., `DB_URL`), update accordingly.

### 5) Start the API
```bash
uvicorn app.main:app --reload
```

## API Documentation
Once running:
- Swagger UI: `http://127.0.0.1:8000/docs`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Example Endpoints
### Predict fuel price
`GET /predict?year=2025&month=6`

Example response:
```json
{ "predicted_price": 182.45 }
```

### Risk analysis
`GET /risk`

Example response:
```json
{ "risk": "HIGH" }
```

### Trend analytics
`GET /trend`

### Country data
`GET /country/{country_name}`

## Database
**Table:** `predictions`

| Column | Type |
|-------|------|
| id    | Integer |
| year  | Integer |
| month | Integer |
| price | Float |

## Model Training (Offline)
Model training is performed separately in:
- `notebooks/data_analysis.ipynb`

The trained model is exported as `model.pkl` and loaded by the API at runtime.

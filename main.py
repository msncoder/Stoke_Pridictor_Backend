import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"  # Suppress TensorFlow INFO/WARNING noise

from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler
import uvicorn
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

import config
import pipeline
from db import init_db, import_historical

import os

os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

app = FastAPI(title="SMAP-FYP Stock Prediction API")

# ---------------------------------------------------------------------------
# CORS – allow_origins=["*"] + allow_credentials=True is rejected by browsers.
# List every origin explicitly.  Add extra origins via the ALLOWED_ORIGINS
# environment variable (comma-separated).
# ---------------------------------------------------------------------------
_default_origins = [
    "https://stoke-pridictor-frontend.vercel.app",  # production Vercel frontend
    "http://localhost:5173",                         # local Vite dev server
    "http://localhost:3000",                         # alternate local port
]
_extra = os.getenv("ALLOWED_ORIGINS", "")
_origins = _default_origins + [o.strip() for o in _extra.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Scheduler Setup ---
# scheduler = BackgroundScheduler()

# @app.on_event("startup")
# def startup_event():
#     # 1. Check/Initialize Database
#     print("[Main] Checking database existence...")
#     try:
#         # Try a simple query to see if tables exist
#         print("[Main] Executing test query...")
#         config.fetchall("SELECT 1 FROM historical_prices LIMIT 1")
#         print("[Main] Test query successful.")
#     except Exception as e:
#         print(f"[Main] Database check failed or tables missing: {e}")
#         print("[Main] Attempting auto-initialization...")
#         try:
#             success, msg = init_db.init_db()
#             if success:
#                 print(f"[Main] Database initialized: {msg}")
#             else:
#                 print(f"[Main] CRITICAL: Database initialization failed: {msg}")
#         except Exception as init_err:
#             print(f"[Main] CRITICAL: Auto-initialization failed: {init_err}")

#     # 2. Start Scheduler
#     scheduler.add_job(pipeline.run_full_pipeline, 'cron', hour=0, minute=0)
#     scheduler.start()
#     print("[Main] Scheduler started. Pipeline scheduled for 00:00 daily.")

# @app.on_event("shutdown")
# def shutdown_scheduler():
#     scheduler.shutdown()

# --- API Endpoints ---

@app.get("/")
def read_root():
    return {"message": "SMAP-FYP API is running"}

@app.get("/api/stocks")
def get_stocks():
    """Return available stock symbols."""
    try:
        rows = config.fetchall("SELECT DISTINCT symbol FROM historical_prices")
        return {"stocks": [r['symbol'] for r in rows]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/predictions/{symbol}")
def get_predictions(symbol: str):
    """Return latest predictions for a given stock."""
    try:
        rows = config.fetchall(
            "SELECT * FROM predictions WHERE symbol = %s ORDER BY predicted_at DESC LIMIT 50",
            (symbol,)
        )
        if not rows:
            return {"symbol": symbol, "predictions": [], "message": "No predictions found"}
        return {"symbol": symbol, "predictions": rows}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/historical/{symbol}")
def get_historical(symbol: str):
    """Return historical prices for a given stock."""
    try:
        rows = config.fetchall(
            "SELECT trade_date, close_price FROM historical_prices WHERE symbol = %s ORDER BY trade_date DESC LIMIT 100",
            (symbol,)
        )
        # Reverse to have chronological order for charts
        return {"symbol": symbol, "data": rows[::-1]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.post("/api/trigger")
def trigger_pipeline(background_tasks: BackgroundTasks):
    """Manually trigger the full pipeline in the background."""
    background_tasks.add_task(pipeline.run_full_pipeline)
    return {"message": "Pipeline triggered in background", "status": "processing"}

@app.post("/api/migrate")
def migrate_database():
    """Manually run the database migration (schema.sql)."""
    try:
        success, msg = init_db.init_db()
        if not success:
            raise HTTPException(status_code=500, detail=msg)
        return {"message": msg, "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Migration failed: {str(e)}")

@app.post("/api/import-historical")
def trigger_import_historical(background_tasks: BackgroundTasks):
    """Manually trigger historical data import in the background."""
    background_tasks.add_task(import_historical.run_import_all)
    return {"message": "Historical data import triggered in background", "status": "processing"}

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)

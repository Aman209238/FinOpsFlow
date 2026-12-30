"""
FinOpsFlow backend — FastAPI + Pandas + PyArrow + DuckDB.

Run:  uvicorn main:app --reload --port 8000
Frontend: set VITE_API_URL=http://localhost:8000 (default in src/lib/api.ts)

This stub preserves the intended integration points of the existing Python
project (CSV ingestion -> FOCUS normalization -> DuckDB -> IQR anomalies ->
PDF reports). Wire `ingest_csv`, `normalize_focus` and `detect_anomalies`
to the original project logic; do not replace them with mock behaviour.
"""
from __future__ import annotations

import hashlib
import io
import os

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="FinOpsFlow API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("FINOPSFLOW_CORS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_PATH = os.getenv("FINOPSFLOW_DB", "finopsflow.duckdb")
_seen_hashes: set[str] = set()


def _duckdb(sql: str, params: dict | None = None):
    """Lazy DuckDB access so the API starts even before the DB is created."""
    import duckdb

    con = duckdb.connect(DB_PATH)
    try:
        return con.execute(sql, params or {}).fetchdf()
    finally:
        con.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "finopsflow-api"}


@app.post("/api/billing/upload")
async def upload_billing(file: UploadFile = File(...)) -> dict:
    """Ingest an AWS/Azure billing CSV, normalize to FOCUS, persist in DuckDB.

    TODO: replace the validation below with the existing project's
    ingestion + FOCUS normalization (PyArrow) + batch tracking, keeping
    duplicate prevention (content hash) and invalid-row reporting.
    """
    raw = await file.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest in _seen_hashes:
        raise HTTPException(status_code=409, detail="Duplicate upload prevented (identical file).")
    try:
        df = pd.read_csv(io.BytesIO(raw))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not parse CSV: {exc}") from exc
    _seen_hashes.add(digest)
    return {
        "file": file.filename,
        "records_received": int(len(df)),
        "columns": list(df.columns),
        "sha256": digest,
        "status": "received — run ingestion/normalization to persist",
    }


@app.get("/api/overview")
def overview() -> dict:
    """Aggregates for the dashboard. TODO: compute from DuckDB billing table."""
    return {
        "total": 91657.29, "aws": 46868.12, "azure": 44789.17,
        "records": 394, "batches": 2, "sample": True,
    }


@app.get("/api/anomalies")
def anomalies(sensitivity: float = 1.5) -> dict:
    """IQR anomaly detection. TODO: run grouped IQR logic from the Python project."""
    return {"sensitivity_iqr_multiplier": sensitivity, "anomalies": [], "sample": True}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

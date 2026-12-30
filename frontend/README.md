# FinOpsFlow — Cloud Cost Intelligence & Unit Economics Engine

**Know your cloud. Control your costs.**

Premium dark-emerald SaaS dashboard for AWS + Azure cloud spend: FOCUS-normalized
billing ingestion, cost analytics, IQR anomaly monitoring, unit economics and PDF reports.

## Run the frontend

```bash
npm install
npm run dev        # http://localhost:5173
npm run build
```

## Run the backend (optional)

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

The frontend talks to the backend through `src/lib/api.ts` (`VITE_API_URL`).
Until connected, it shows clearly-labelled **sample data**
(total $91,657.29 · AWS $46,868.12 / 51.12% · Azure $44,789.17 / 48.88% · 394 records · 2 batches).

## Pages

Overview · Cost Analytics · Anomaly Monitoring · Billing Data (drag-and-drop CSV upload
with duplicate prevention) · Unit Economics · Reports · Settings

## Stack

React + TypeScript + Tailwind CSS v4 + Recharts + Lucide ·
Python FastAPI + Pandas + PyArrow + DuckDB (backend stub in `backend/`)

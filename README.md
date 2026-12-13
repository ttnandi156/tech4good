# Tech4Good

## Description

Open-source repository for **Tech4Good**, a Millennium Fellowship Project.

Web application that aggregates publicly available undergraduate research opportunities, funding grants, and fellowships for students.

## Stack

- **Backend:** FastAPI (Python) + SQLite / JSON data store (`data/opportunities.json`)
- **Scraping & Ingestion:** `requests` + `BeautifulSoup` (`backend/scrapers/`)
- **Frontend:** Next.js App Router (`frontend/`)

## Project Structure

- `data/opportunities.json` — Curated & ingested dataset of undergraduate research programs, grants, and fellowships.
- `backend/app/main.py` — FastAPI service exposing search, filtering, and deduplicated upload endpoints.
- `backend/app/storage.py` — SQLite + JSON repository with automatic seeding and deduplication.
- `backend/app/models.py` — Pydantic v2 schemas for opportunities and API responses.
- `backend/scrapers/` — BeautifulSoup scrapers (`sources.py`) and ingestion CLI (`ingest.py`).
- `backend/tests/` — Automated unit and ASGI endpoint tests.
- `frontend/` — Next.js web interface for browsing, filtering, and submitting opportunities.

## Quick Start

### Backend API

```bash
.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload
```

Key endpoints:
- `GET /` — Service status and total opportunity count
- `GET /health` — Health check
- `GET /opportunities` — Search and filter by `q`, `category`, `source_name`, `discipline`, `undergraduate_only`, `sort`
- `GET /opportunities/filters` — Available filter values
- `GET /opportunities/{id}` — Single opportunity details
- `POST /opportunities` — Submit a single opportunity (with deduplication)
- `POST /opportunities/bulk` — Bulk upload opportunities (with deduplication)

### Run Scraper / Ingestion CLI

```bash
.venv\Scripts\python.exe -m backend.scrapers.ingest --input path/to/opportunities.json
```

### Run Backend Tests

```bash
.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
```

### Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Set `NEXT_PUBLIC_API_URL` (defaults to `http://127.0.0.1:8000`) if the backend runs on a different host/port.

## Status

In active development.

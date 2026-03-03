# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Backend
```bash
cd backend
python run.py           # start server at http://localhost:8000
python run.py --reload  # with auto-reload (development)
```
The `.venv` is at the **project root**, not inside `backend/`. Activate it before running.

No test framework or linting configuration exists in this project.

### Frontend
```bash
cd frontend
npm run dev    # http://localhost:5173
npm run build
```

## Architecture

**Folio** is a two-process app: a FastAPI backend (port 8000) and a React SPA frontend (port 5173) that talks to it over REST.

### Backend layers

```
Routers  →  Services  →  Models (SQLAlchemy ORM)  →  SQLite DB
               ↑
           Parsers (CSV → HoldingCreate)
```

- **Routers** (`app/routers/`) are thin HTTP adapters — they decode requests and call services.
- **Services** (`app/services/`) hold all business logic. Each service receives an `AsyncSession` in its constructor, injected via FastAPI `Depends(get_session)`.
- **Models** (`app/models/`) are SQLAlchemy ORM classes. Tables are auto-created at startup by `init_db()` in `database.py` — no migrations needed for SQLite.
- **Parsers** (`app/parsers/`) convert raw CSV text into `HoldingCreate` Pydantic schemas.
- **Schemas** (`app/schemas/`) are the Pydantic layer between parsers/routers and the ORM.

### Key design: Upload superseding

Every import (CSV or API) creates an `Upload` record. Re-importing from the same brokerage marks the previous upload `SUPERSEDED` and the new one `ACTIVE`. All queries and analytics touch **only ACTIVE uploads**. `UploadService.activate_upload()` lets users switch between historical snapshots.

### CSV parsing: Template Method pattern

`BaseCSVParser.parse()` handles the full algorithm (header detection, row iteration, error recovery). Each brokerage subclass only implements `_extract_row(row: dict) -> HoldingCreate | None`. Use `_get(row, *keys)` for safe column access with fallback key variants. New parsers register in `ParserFactory._registry`.

### Robinhood: API import, not CSV

Robinhood data comes from `robin_stocks` (via `RobinhoodService`) — there is no CSV parser for it. `POST /robinhood/import` authenticates, fetches holdings, and passes pre-built `HoldingCreate` objects directly to `UploadService.process_direct_import()`.

> **Note:** `robin_stocks` is installed in the venv but is **missing from `requirements.txt`**. Add it if distributing.

### Analytics

`PortfolioService.get_portfolio_summary()` performs all aggregation in Python over the holdings list — no SQL aggregation. This keeps queries simple but means large portfolios aggregate in-memory.

## Important utilities (`app/utils/helpers.py`)

Always use these when building `HoldingCreate` from raw data:

- `safe_float(val)` — strips `$`, `,`, `%`, handles blanks/placeholders; never use `float()` directly on CSV strings
- `classify_asset(symbol, description)` — heuristic returning `AssetType` enum; use this for `asset_type` field
- `compute_derived_fields(...)` — fills in missing derived fields (e.g. `cost_basis_total` from `quantity × cost_basis_per_share`); always call this before constructing `HoldingCreate`

## Configuration

`app/config.py` exports a singleton `settings`. Key values:

- `DATABASE_URL` — defaults to `backend/data/folio.db` (SQLite). Set env var for PostgreSQL: `postgresql+asyncpg://user:pass@host/folio`
- `EXPORT_DIR` — where generated CSVs are written (`backend/data/exports/`)
- Reads from a `.env` file in the `backend/` directory if present

## Frontend

The entire React app lives in `frontend/src/App.jsx` (single file, ~42KB). It uses Recharts for charts and Tailwind for styling. The API base URL is hardcoded as `const API = "http://localhost:8000"` at the top of `App.jsx`.

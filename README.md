# Folio — Multi-Brokerage Portfolio Aggregator

A full-stack application that aggregates holdings from **Fidelity**, **WellsTrade**, and **Robinhood**, normalizes them into a unified schema persisted in a relational database, and presents a rich analytics dashboard.

Fidelity and WellsTrade are imported via CSV upload. Robinhood is imported live via API using your credentials.

## Architecture

```
┌─────────────────────┐       ┌──────────────────────────────────────┐
│   React Frontend    │       │   FastAPI Backend                    │
│   (Recharts, TW)    │─REST─▶│                                      │
│   Port 5173         │◀──────│   Routers → Services → Models → DB   │
└─────────────────────┘       └──────────────────────────────────────┘
```

### Backend Structure

```
backend/
├── run.py                          # CLI entrypoint
├── requirements.txt
├── data/
│   ├── folio.db                    # SQLite database (auto-created)
│   ├── samples/                    # Generated sample CSV files
│   └── exports/                    # Generated export CSV files
└── app/
    ├── main.py                     # FastAPI app factory + lifespan
    ├── config.py                   # Centralized settings (env vars, DB URL)
    ├── database.py                 # Async SQLAlchemy engine + session
    ├── models/
    │   ├── holding.py              # Holding ORM model + AssetType enum
    │   └── upload.py               # Upload ORM model + UploadStatus enum
    ├── schemas/
    │   ├── holding.py              # Pydantic request/response schemas
    │   ├── upload.py               # Upload response schema
    │   └── portfolio.py            # Analytics/summary response schemas
    ├── parsers/
    │   ├── base.py                 # Abstract BaseCSVParser (template method)
    │   ├── fidelity.py             # Fidelity-specific parser
    │   ├── wellstrade.py           # WellsTrade-specific parser
    │   └── factory.py              # ParserFactory (registry pattern)
    ├── services/
    │   ├── upload_service.py       # Upload lifecycle + superseding logic
    │   ├── holding_service.py      # Holdings CRUD (active uploads only)
    │   ├── portfolio_service.py    # Cross-brokerage aggregation analytics
    │   ├── robinhood_service.py    # Robinhood API login + holdings fetch
    │   ├── export_service.py       # CSV export generation
    │   └── sample_service.py       # Demo data generation + loading
    ├── routers/
    │   ├── uploads.py              # POST /uploads/{brokerage}, GET /uploads, etc.
    │   ├── holdings.py             # GET/DELETE /holdings
    │   ├── portfolio.py            # GET /portfolio/summary, /portfolio/brokerage/{b}
    │   ├── robinhood.py            # POST /robinhood/import
    │   ├── export.py               # GET /export/csv
    │   └── samples.py              # POST /samples/generate, /samples/load
    └── utils/
        └── helpers.py              # safe_float, classify_asset, compute_derived_fields
```

### Design Patterns

- **Template Method** — `BaseCSVParser` defines the parsing algorithm; subclasses implement `_extract_row()` for brokerage-specific column mapping
- **Factory** — `ParserFactory` creates the correct parser from a brokerage string; extensible via `register()` for new brokerages
- **Service Layer** — All business logic in service classes; routers are thin HTTP adapters
- **Upload Superseding** — Re-uploading for a brokerage marks the previous upload as `SUPERSEDED`; only `ACTIVE` uploads appear in queries and analytics
- **Dependency Injection** — FastAPI `Depends()` provides async DB sessions to routers

### Database

SQLite by default (async via `aiosqlite`). Switch to PostgreSQL by setting:
```
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/folio
```

Two tables:
- **uploads** — tracks each import event (brokerage, source filename, status, timestamp, holdings count, total value)
- **holdings** — individual positions linked to an upload via foreign key

## How to Get Your Data

### Fidelity (CSV)
1. Log in at Fidelity.com → **Accounts & Trade** → **Portfolio** → **Download** (CSV)
2. Upload via the dashboard or `POST /uploads/fidelity`

### WellsTrade (CSV)
1. Log in at WellsFargo.com → **Brokerage** → **Holdings** → **Export** (CSV)
2. Upload via the dashboard or `POST /uploads/wellstrade`

### Robinhood (API)
1. Use the dashboard's Robinhood import panel, or call `POST /robinhood/import` with your username and password
2. If MFA is enabled, approve the login push notification on your phone
3. Positions are fetched live and stored — no CSV needed

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
python run.py                  # http://localhost:8000
python run.py --reload         # with auto-reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/uploads/{brokerage}` | Upload a CSV file (fidelity, wellstrade) |
| GET | `/uploads` | Full upload history |
| GET | `/uploads/by-brokerage/{brokerage}` | All uploads for a specific brokerage |
| PUT | `/uploads/{upload_id}/activate` | Switch the active snapshot for a brokerage |
| DELETE | `/uploads/{upload_id}` | Delete an upload and its holdings |
| POST | `/robinhood/import` | Import holdings from Robinhood via API credentials |
| GET | `/holdings` | Active holdings (optional `?brokerage=` filter) |
| GET | `/holdings/symbol/{sym}` | Holdings for a symbol across all brokerages |
| DELETE | `/holdings/{brokerage}` | Remove all holdings for a brokerage |
| DELETE | `/holdings` | Clear all holdings |
| GET | `/portfolio/summary` | Cross-brokerage aggregated analytics |
| GET | `/portfolio/brokerage/{name}` | Per-brokerage analytics |
| GET | `/export/csv` | Download combined CSV of all active holdings |
| GET | `/export/csv/{brokerage}` | Download per-brokerage CSV |
| POST | `/samples/generate` | Write sample CSV files to disk (no DB import) |
| POST | `/samples/load` | Generate sample files and load them into the DB |

Interactive docs at `http://localhost:8000/docs`.

## Adding a New Brokerage

1. Create `app/parsers/newbroker.py` extending `BaseCSVParser`
2. Implement `_extract_row()` mapping CSV columns → `HoldingCreate`
3. Register in `ParserFactory._registry`

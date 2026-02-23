# Folio — Multi-Brokerage Portfolio Aggregator

A full-stack application that aggregates holdings from **Fidelity**, **WellsTrade**, and **Robinhood** via CSV uploads, normalizes them into a unified schema persisted in a relational database, and presents a rich analytics dashboard.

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
    │   ├── robinhood.py            # Robinhood-specific parser
    │   └── factory.py              # ParserFactory (registry pattern)
    ├── services/
    │   ├── upload_service.py       # Upload lifecycle + superseding logic
    │   ├── holding_service.py      # Holdings CRUD (active uploads only)
    │   ├── portfolio_service.py    # Cross-brokerage aggregation analytics
    │   ├── export_service.py       # CSV export generation
    │   └── sample_service.py       # Demo data generation + loading
    ├── routers/
    │   ├── uploads.py              # POST /uploads/{brokerage}, GET /uploads
    │   ├── holdings.py             # GET/DELETE /holdings
    │   ├── portfolio.py            # GET /portfolio/summary, /portfolio/brokerage/{b}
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
- **uploads** — tracks each CSV import event (brokerage, filename, status, timestamp)
- **holdings** — individual positions linked to an upload via foreign key

## How to Get Your CSV Data

### Fidelity
1. Log in at Fidelity.com → **Accounts & Trade** → **Portfolio** → **Download** (CSV)

### WellsTrade
1. Log in at WellsFargo.com → **Brokerage** → **Holdings** → **Export** (CSV)

### Robinhood
1. Log in at Robinhood.com → **Account** → **Statements & History** → Download CSV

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
| POST | `/uploads/{brokerage}` | Upload a brokerage CSV |
| GET | `/uploads` | Upload history |
| GET | `/holdings?brokerage=` | Active holdings (optional filter) |
| GET | `/holdings/symbol/{sym}` | Holdings by symbol across brokerages |
| DELETE | `/holdings/{brokerage}` | Remove brokerage data |
| DELETE | `/holdings` | Clear all |
| GET | `/portfolio/summary` | Cross-brokerage analytics |
| GET | `/portfolio/brokerage/{name}` | Per-brokerage analytics |
| GET | `/export/csv` | Download combined CSV |
| GET | `/export/csv/{brokerage}` | Download per-brokerage CSV |
| POST | `/samples/load` | Load demo data |

Docs at `http://localhost:8000/docs`.

## Adding a New Brokerage

1. Create `app/parsers/newbroker.py` extending `BaseCSVParser`
2. Implement `_extract_row()` mapping CSV columns → `HoldingCreate`
3. Register in `ParserFactory._registry`

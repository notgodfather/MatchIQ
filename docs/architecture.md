# MatchIQ Architecture

MatchIQ is an end-to-end Entity Resolution (Record Linkage) platform designed to link two tabular datasets (`A` and `B`) without relying on external APIs or sharing PII outside the host environment.

## System Overview

```mermaid
flowchart TB
    UI["React + Vite Frontend<br/>(Upload, Mapping, Progress, Results & Review)"]
    API["FastAPI Backend<br/>(/datasets, /jobs, /results, /review-queue, /reviews, /analytics, /export)"]
    BG["FastAPI BackgroundTasks<br/>(runner.py)"]
    CORE["matchiq Core Library<br/>(loader, profiler, normalizers, blocking, features, LightGBM, 1-to-1 resolution)"]
    DB["SQLAlchemy DB<br/>(SQLite locally / PostgreSQL via DATABASE_URL)"]
    DISK["Disk Storage<br/>(Uploaded CSVs & job result CSVs)"]

    UI -->|"/api/* (Vite dev proxy / Vercel rewrite)"| API
    API --> DB
    API --> DISK
    API --> BG
    BG --> CORE
    CORE --> DISK
    BG --> DB
```

## Layers & Module Responsibilities

### 1. Pure ML & Pipeline Core (`core/matchiq/`)
All data processing and ML code is decoupled from FastAPI and SQLAlchemy so it runs standalone via CLI (`python -m matchiq.cli`) or Python imports:
- **Ingestion & Profiling (`io/`)**: `load_csv` auto-detects UTF-8/Latin-1 encodings and delimiters (`csv.Sniffer`), rejecting empty files and duplicate/unnamed headers. `profile_dataframe` reports row/column counts, dtypes, missing percentages, and sample rows.
- **Schema Mapping & Normalization (`mapping.py`, `normalize/`)**: Maps arbitrary raw columns (including multi-column concatenation like `given_name` + `surname`) onto canonical fields (`name`, `phone`, `email`, `address`, `city`, `state`, `postcode`, `company`, `dob`, `other_text`) using pure normalizers and YAML alias/abbreviation tables under `normalize/resources/`.
- **Blocking (`blocking/`)**: Reduces `N × M` pairwise comparisons using a union of `block_exact` (phone/email), `block_name_key` (Metaphone of last token + first initial + city), `block_token` (capped at `max_block_size=1000`), and chunked `block_tfidf_knn` (char 3-gram cosine kNN, configurable via `MATCHIQ_ENABLE_TFIDF`).
- **Feature Engineering (`features/`)**: Builds schema-agnostic pairwise similarity vectors (`NaN` when either side is missing, paired with `<field>_missing` indicator flags).
- **Model & Calibration (`models/`)**: Loads serialized `model.pkl` (isotonic-calibrated LightGBM) and `model_card.json` (feature schema + validation-tuned thresholds `T_review` and `T_match`).
- **Resolution (`resolution.py`)**: `resolve_one_to_one` greedily resolves bipartite conflicts sorted by calibrated probability descending above `T_review`, assigning `MATCH` (`>= T_match`) or `REVIEW` (`[T_review, T_match)`).

### 2. Web API & Async Job Execution (`core/matchiq/api/`, `core/matchiq/db/`)
- **Async Pattern (Decision D8)**: `POST /jobs` validates inputs, inserts a `Job` row (`PENDING`), enqueues `run_job_background` on `FastAPI.BackgroundTasks`, and returns immediately. Clients poll `GET /jobs/{id}`.
- **Storage Split (Decision D9)**: Dataset metadata, job status/stats, resolved `MatchPair` records (with feature breakdown JSON), and human `ReviewLabel` rows live in SQLite/PostgreSQL; raw CSVs and pipeline result CSVs stay on disk.
- **Database Initialization**: Alembic manages schema migrations (`core/alembic/` reading `DATABASE_URL`), and FastAPI's lifespan hook ensures tables exist at startup.

### 3. Frontend Dashboard (`frontend/src/`)
- **Workspace (`App.jsx`)**: Uploads primary (`A`) and candidate (`B`) CSVs.
- **Schema Mapping (`MappingView.jsx`)**: Shows dataset profiles and interactive sample row previews (`GET /datasets/{id}/preview`), auto-guesses canonical mappings, and supports multi-column selection.
- **Progress (`ProgressView.jsx`)**: Polls `GET /jobs/{id}` for stage (`initializing` → `normalizing` → `blocking` → `features` → `scoring` → `resolution` → `completed`) and percentage.
- **Results & Review (`ResultsView.jsx`)**: Displays analytics cards, a 10-bin confidence histogram (`GET /jobs/{id}/analytics`), paginated results (`GET /jobs/{id}/results`), expandable side-by-side record comparisons + per-field similarity breakdowns, human review controls (`POST /jobs/{id}/reviews`), and enriched CSV export (`GET /jobs/{id}/export`).

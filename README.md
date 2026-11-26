# Solar Intelligence — Geospatial Solar Site Suitability & AI Advisory Platform

> **Enterprise Renewable-Energy GIS & Multi-Criteria Decision Analysis (MCDA) Platform**  
> Built with **Vue 3**, **TypeScript**, **Tailwind CSS**, **Leaflet.js**, **Chart.js**, **Django 5.1**, **Django REST Framework**, **PostgreSQL / PostGIS**, and **Google Gemini AI**.

---

## Overview & Business Problem

Utility-scale solar developers screening dozens of candidate land parcels must balance **solar resource potential** against **available parcel area, power grid proximity, terrain slope, and road access**. Spreadsheet workflows break down when criteria span incompatible units, stakeholders prioritize different investment weights, and engineering teams require auditable explanations.

**Solar Intelligence** transforms survey CSV datasets into an end-to-end spatial intelligence workflow:
- **Deterministic Suitability Scoring**: Exact 0–100 component normalization and weighted MCDA scoring in Python (`ROUND_HALF_UP` Decimal persistence, zero black-box math).
- **Interactive GIS Exploration**: Color-coded Leaflet.js point mapping over actual WGS84 CSV coordinates with marker clustering, Street/Satellite basemaps, and live filters.
- **Scenario Sensitivity & Run History**: Real-time weight sliders with unsaved rank-shift previews (`POST /api/analyze`), persisted analysis runs, and historical comparison.
- **Explainable Engineering & AI Solar Site Advisor**: Rule-based threshold breakdowns paired with an on-demand **Google Gemini AI Solar Site Advisor** that synthesizes locked deterministic scores into executive narratives, infrastructure recommendations, and investment-readiness assessments—**without ever altering scores**.

---

## Core Capabilities

| Module | Highlights |
|---|---|
| **Executive Overview (`/`)** | 5 live PostgreSQL KPI cards, portfolio readiness segmented tier bar, 6 Chart.js visualizations, top/low-suitability lists, and run switcher |
| **Geospatial Site Explorer (`/explorer`)** | Leaflet.js point markers (no fabricated polygons), 5-tier color coding, toggleable `markercluster`, Street/Satellite basemaps, filters, Fit-All bounds, and telemetry inspector |
| **Site Analysis Details (`/sites/:id`)** | SVG score ring, copyable coordinates, 6 telemetry cards, 5 explainable component cards, Radar/Bar charts, 30 km nearby-sites mini-map, run history, and **AI Solar Site Advisor** |
| **Site Comparison (`/compare`)** | Side-by-side comparison for 2–4 candidate sites with Radar overlay, grouped Bar chart, best-value row highlights, and strengths/weaknesses cards |
| **Scoring Configuration (`/scoring`)** | Interactive 5-factor weight sliders, live stacked allocation bar, auto-balance helper, scenario presets, unsaved **Preview Impact** with rank-delta badges, and persisted runs |
| **Analytics & Reports (`/analytics`)** | Regional and land-type aggregations, Top 10 / Bottom 10 tables, and filtered **CSV** (formula-injection hardened) and **JSON** exports |
| **Data Management (`/data`)** | Drag-and-drop CSV importer with Pandas schema/coordinate/overflow validation, duplicate skipping, sequence syncing, and sortable 50-site inventory |
| **AI Solar Site Advisor** | On-demand Google Gemini briefing (`GET`/`POST /api/sites/{id}/ai-advisor`) cached per `(site, run)` in PostgreSQL with `scores_locked: true` |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (Vue 3 + Vite + TypeScript + Tailwind CSS)"]
        UI["7 Enterprise Views<br/>(Overview, Explorer, Detail, Compare, Scoring, Analytics, Data)"]
        Map["Leaflet.js + MarkerCluster<br/>(Street & Satellite Basemaps)"]
        Charts["Chart.js Visualizations<br/>(Dark/Light Reactive)"]
        Store["Pinia Store + Typed Axios Client"]
    end

    subgraph Backend["Backend (Django 5.1 + DRF + drf-spectacular OpenAPI)"]
        API["REST API Endpoints (/api/*)<br/>+ Swagger UI (/api/docs/)"]
        Score["SuitabilityScorer<br/>services/scoring.py"]
        Explain["Explainability Engine<br/>services/explainability.py"]
        Advisor["AI Solar Site Advisor<br/>services/ai_advisor.py"]
        Import["CSV Importer<br/>apps/imports/services.py"]
        Spatial["Spatial Query Adapter<br/>apps/sites/spatial.py"]
    end

    subgraph External["External AI Service (Advisory Only)"]
        Gemini["Google Gemini API<br/>(gemini-3.5-flash-lite + fallback)"]
    end

    subgraph Data["Database Layer (PostgreSQL 18 / PostGIS)"]
        PG[("PostgreSQL<br/>sites, analysis_parameters,<br/>analysis_runs, analysis_results, ai_site_advice")]
    end

    UI --> Store
    Map --> Store
    Charts --> Store
    Store -->|HTTP/JSON| API
    API --> Score
    API --> Explain
    API --> Advisor
    API --> Import
    API --> Spatial
    Advisor -->|Locked Scores + Metrics| Gemini
    Score --> PG
    Advisor --> PG
    Import --> PG
    Spatial --> PG
```

---

## Database Decision: PostgreSQL / PostGIS Instead of MySQL

The original assessment specified MySQL (`database_schema.sql`). Per local database availability and project requirements, this platform uses **PostgreSQL** (verified on **PostgreSQL 18.3**) with optional **PostGIS** spatial support:

1. **Schema Translation**: MySQL `AUTO_INCREMENT`, `JSON_OBJECT`, `DECIMAL`, foreign keys, indexes, and `CHECK` constraints were translated cleanly to PostgreSQL (`GENERATED BY DEFAULT AS IDENTITY`, `JSONB`, `NUMERIC`, `CHECK` constraints, and B-tree/composite indexes) in Django migrations and [`database/schema/postgres_schema.sql`](database/schema/postgres_schema.sql).
2. **PostGIS + Standard PostgreSQL Fallback**: [`backend/apps/sites/spatial.py`](backend/apps/sites/spatial.py) executes native PostGIS `ST_DWithin` / `ST_Distance` on `geography(Point, 4326)` when `USE_POSTGIS=true` and the PostGIS extension is present (such as in [`docker-compose.yml`](docker-compose.yml) using `postgis/postgis:16-3.4`). On standard PostgreSQL installations without PostGIS/GDAL, it transparently falls back to indexed latitude/longitude bounding-box filtering plus exact spherical Haversine distance calculation (`postgresql_haversine_fallback`).
3. **Deterministic Run History**: Added `AnalysisRun` (`run_id`) and `AiSiteAdvice` models so score histories, weight snapshots (`NUMERIC(6, 5)` precision), and AI briefings remain tie-free and reproducible.

---

## Scoring Methodology (Single Source of Truth)

All scores are computed strictly by [`backend/services/scoring.py`](backend/services/scoring.py) (see [`docs/scoring-methodology.md`](docs/scoring-methodology.md) for full equations):

| Parameter | Weight | Optimal (`100`) | Floor (`0`) | Interpolation |
|---|---:|---|---|---|
| **Solar Irradiance** | **35%** | `>= 5.5` kWh/m²/day | `< 3.0` kWh/m²/day | Linear `(irr - 3.0) / 2.5 * 100` |
| **Available Land Area** | **25%** | `>= 50,000` m² | `< 5,000` m² | Linear `(area - 5000) / 45000 * 100` |
| **Grid Distance** | **20%** | `<= 1.0` km | `>= 20.0` km | Inverse linear `100 - ((d - 1) / 19) * 100` |
| **Terrain Slope** | **15%** | `<= 5.0°` | `> 20.0°` | Piecewise linear (`5–15°` → `100..50`, `15–20°` → `50..0`) |
| **Road Proximity** | **5%** | `<= 0.5` km | `>= 5.0` km | Inverse linear `100 - ((d - 0.5) / 4.5) * 100` |

**Suitability Categories**: `80–100` **Excellent** (Green) · `60–79` **Good** (Blue) · `40–59` **Moderate** (Yellow) · `20–39` **Poor** (Orange) · `0–19` **Very Poor** (Red).

> **Important AI Guardrail**: Google Gemini in [`backend/services/ai_advisor.py`](backend/services/ai_advisor.py) receives locked deterministic scores as read-only context and **cannot calculate or modify** any site or component score.

---

## REST API Overview

Interactive Swagger UI: `http://127.0.0.1:8000/api/docs/` · OpenAPI 3 Schema: `http://127.0.0.1:8000/api/schema/` · Detailed docs: [`docs/api-documentation.md`](docs/api-documentation.md).

| Method & Path | Purpose |
|---|---|
| `GET /api/health` | Database connectivity, site count, run count, and active spatial mode |
| `GET /api/sites` | Filtered, sorted, paginated site list (`search`, `region`, `land_type`, `category`, `min_score`, `max_score`, spatial radius) |
| `GET /api/sites/map` | Unpaginated markers, bounding box, and GeoJSON `FeatureCollection` |
| `GET /api/sites/top-ranked` | Top `N` ranked sites (`1..100`) |
| `GET /api/sites/{id}` | Site telemetry, 5-component breakdown, rule-based explainability, 30 km nearby sites, and run history |
| `GET / POST /api/sites/{id}/ai-advisor` | Cached or newly generated Google Gemini advisory briefing (`scores_locked: true`) |
| `POST /api/analyze` | Weight validation (`sum == 1.0`), unsaved `preview: true` rank shifts, or persisted `AnalysisRun` |
| `GET /api/analysis/history` & `/{id}` | Historical analysis runs and full site ranking snapshots |
| `GET /api/configuration/weights` | Active database weights and default assessment weights |
| `GET /api/statistics` | Portfolio KPIs, score/category distributions, regional & land-type breakdowns, Top/Bottom 10 |
| `GET /api/export` | Filtered `csv` (formula-injection protected) and `json` downloads |
| `POST /api/data/import` | Validated, idempotent multipart CSV upload |

---

## Technology Stack

- **Frontend**: Vue 3, Vite, TypeScript, Tailwind CSS, Pinia, Vue Router, Axios, Leaflet.js, `leaflet.markercluster`, Chart.js (`vue-chartjs`), Lucide Icons, Vitest
- **Backend**: Python 3.12, Django 5.1, Django REST Framework, `drf-spectacular`, `django-cors-headers`, Pandas, `psycopg[binary]`, `google-genai`, Pytest + `pytest-django`
- **Database**: PostgreSQL 18.3 (with PostGIS 3.4 support via Docker)

---

## Project Structure

```text
solar-intelligence/
├── backend/
│   ├── config/               # Django settings, URLs, WSGI/ASGI, DRF exception handler
│   ├── apps/
│   │   ├── sites/            # Site ORM model & PostGIS/Haversine spatial service
│   │   ├── analysis/         # AnalysisParameter, AnalysisRun, AnalysisResult, AiSiteAdvice
│   │   ├── analytics/        # REST API views, serializers, shared query pipeline, CSV/JSON exports
│   │   └── imports/          # Pandas CSV validation & `import_sites` management command
│   ├── services/             # Scoring engine, rule-based explainability, Gemini AI Advisor
│   ├── tests/                # 34 Pytest unit & integration tests
│   ├── requirements.txt
│   ├── manage.py
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/       # KpiCard, ScoreBadge, AiSiteAdvisorPanel, Chart.js wrappers
│   │   ├── views/            # 7 application views
│   │   ├── layouts/          # Enterprise sidebar & topbar shell
│   │   ├── services/         # Typed Axios API client
│   │   ├── stores/           # Pinia global state
│   │   ├── router/           # Vue Router routes
│   │   └── __tests__/        # Vitest component & view tests
│   └── package.json
├── database/
│   ├── schema/postgres_schema.sql
│   └── seed/solar_sites_data.csv
├── docs/
│   ├── architecture.md
│   ├── api-documentation.md
│   └── scoring-methodology.md
├── docker-compose.yml
└── README.md
```

---

## Setup & Running Instructions

### 1. Create PostgreSQL Database

```sql
CREATE DATABASE solar_intelligence;
-- Optional if PostGIS extension is installed on your PostgreSQL server:
-- \c solar_intelligence
-- CREATE EXTENSION IF NOT EXISTS postgis;
```

### 2. Backend Setup

```bash
cd solar-intelligence/backend
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Configure PostgreSQL credentials and set GEMINI_API_KEY in .env
```

Apply migrations and import the 50-site assessment dataset:

```bash
python manage.py migrate
python manage.py import_sites ../database/seed/solar_sites_data.csv
python manage.py runserver 0.0.0.0:8000
```

### 3. Frontend Setup

```bash
cd solar-intelligence/frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173/` (or `http://127.0.0.1:8000/api/docs/` for Swagger UI).

### 4. Docker Compose (PostgreSQL + PostGIS + Backend + Frontend)

```bash
cd solar-intelligence
docker compose up --build
docker compose exec backend python manage.py import_sites /seed/solar_sites_data.csv
```

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Description | Example |
|---|---|---|
| `DJANGO_SECRET_KEY` | Django cryptographic key | `replace-with-strong-key` |
| `DJANGO_DEBUG` | Enable debug mode | `True` |
| `DJANGO_ALLOWED_HOSTS` | Allowed hostnames | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | Allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `DB_NAME` | PostgreSQL database name | `solar_intelligence` |
| `DB_USER` | PostgreSQL username | `postgres` |
| `DB_PASSWORD` | PostgreSQL password | `` |
| `DB_HOST` | PostgreSQL host | `localhost` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `USE_POSTGIS` | Enable `django.contrib.gis` PostGIS engine | `false` |
| `GEMINI_API_KEY` | Google Gemini API key for AI Solar Site Advisor | `your-gemini-api-key-here` |
| `GEMINI_MODEL` | Default Gemini model (with automatic flash fallback) | `gemini-3.5-flash-lite` |

### Frontend (`frontend/.env`)

| Variable | Description | Example |
|---|---|---|
| `VITE_API_BASE_URL` | Backend API base URL or Vite proxy path | `/api` or `http://127.0.0.1:8000/api` |

---

## Verification & Testing

- **Backend (`pytest -v`)**: **34 / 34 tests passed** covering all 5 scoring formulas, boundary conditions, invalid inputs, 5-decimal weight persistence, CSV import validation & duplicate detection, CSV formula-injection protection, REST API endpoints, and AI Solar Site Advisor score immutability.
- **Frontend (`npm run build && npm test`)**: `vue-tsc --noEmit && vite build` passed with zero errors, and Vitest passed **6 / 6 tests**.

```bash
# Run backend suite
cd solar-intelligence/backend && pytest -v

# Run frontend typecheck, production build, and unit tests
cd solar-intelligence/frontend && npm run build && npm test
```

---

## Screenshots

### 1. Executive Overview Dashboard
Portfolio KPIs, readiness tier breakdown, and live PostgreSQL analytics.  
![Executive Overview Dashboard](image.png)

### 2. Geospatial Site Explorer (Street, Popup, Satellite & Dark Mode Clustered)
All 50 CSV coordinates plotted with score-based colors, interactive popups, Esri Satellite layer, and dark-mode clustering with ranked inspector.  
![Geospatial Explorer — Street Map](image-1.png)  
![Geospatial Explorer — Interactive Site Popup](image-2.png)  
![Geospatial Explorer — Satellite Basemap](image-3.png)  
![Geospatial Explorer — Dark Mode & Marker Clustering](image-12.png)

### 3. Site Analysis Details & AI Solar Site Advisor (Google Gemini)
Deterministic score ring, raw telemetry strip, 5 explainable component breakdowns, score history, and on-demand Gemini advisory output with locked scores.  
![Site Analysis Details — Telemetry & Component Breakdown](image-6.png)  
![AI Solar Site Advisor — Ready State & Score History](image-13.png)  
![AI Solar Site Advisor — Live Gemini Executive Assessment](image-14.png)

### 4. Multi-Site Comparison
Side-by-side comparison for 2–4 sites with leading-candidate highlight, Radar & Bar charts, best-in-row matrix, and strengths/weaknesses cards.  
![Site Comparison — Selector & Winner Banner](image-4.png)  
![Site Comparison — Radar & Grouped Charts](image-5.png)  
![Site Comparison — Matrix & Strengths/Weaknesses](image-7.png)

### 5. Dynamic Scoring Configuration
Live MCDA weight sliders, allocation bar, and unsaved rank-shift preview table.  
![Scoring Configuration — Weight Sliders & Live Preview](image-8.png)

### 6. Analytics, Reports & Filtered Exports
Active-scope filtering, distribution charts, Top 10 / Bottom 10 rankings, and CSV/JSON exports.  
![Analytics & Reports — Scope & Distribution Charts](image-9.png)  
![Analytics & Reports — Top 10 & Bottom 10 Sites](image-10.png)

### 7. Data Management
Drag-and-drop CSV upload validator, PostgreSQL/spatial diagnostics, and sortable 50-site inventory.  
![Data Management — CSV Uploader & Site Inventory](image-11.png)

---

## Assumptions & Known Limitations

- **Point Coordinates Only**: `solar_sites_data.csv` supplies centroid `latitude`/`longitude` coordinates and scalar `area_sqm` without parcel polygons; the map strictly renders point markers rather than synthetic boundaries.
- **No Fabricated Auxiliary Data**: All scores, regional breakdowns, and capacity estimates (`1 MW ≈ 10,000 m²`) derive solely from the 50 imported CSV rows and the supplied reference formulas.
- **Single-Region Seed Dataset**: All 50 supplied records are in Tamil Nadu; multi-region analytics automatically expand as additional regions are uploaded via CSV.

## Future Improvements

- Parcel polygon GeoJSON/Shapefile ingestion with PostGIS `PolygonField` environmental setback checks.
- Integration with real-time PVWatts / Solcast irradiance feeds and substation capacity datasets.
- Role-based authentication and team-shared saved scoring scenarios.

# API Documentation — Solar Intelligence Platform

Base URL: `http://127.0.0.1:8000/api`  
Interactive Swagger UI: `http://127.0.0.1:8000/api/docs/`  
OpenAPI 3 Schema: `http://127.0.0.1:8000/api/schema/`

## Endpoints

### 1. `GET /api/health`
Returns database connectivity status, site count, analysis run count, and active spatial mode (`mysql_spatial_st_distance_sphere` or `haversine_bbox_fallback`).

### 2. `GET /api/sites`
List sites with suitability scores, filtering, sorting, and pagination.
- **Query Params**: `search`, `region`, `land_type`, `category`, `min_score`, `max_score`, `sort_by`, `order` (`asc` | `desc`), `limit`, `offset`, `page`, `page_size`, `run_id`, `lat`, `lng`, `radius_km`.

### 3. `GET /api/sites/map`
Returns all filtered site markers (`sites`), bounding box (`bounds`), and a standard GeoJSON `FeatureCollection` (`geojson`) for Leaflet rendering.

### 4. `GET /api/sites/top-ranked`
Returns top-ranked sites (`limit`, default `10`, `run_id`).

### 5. `GET /api/sites/{id}`
Returns full telemetry, 5-component scoring breakdown, rule-based explainable analysis (`strengths`, `limitations`, `improvement_opportunities`), estimated MW capacity, nearby sites within 30 km, and site analysis history.

### 5b. `GET / POST /api/sites/{id}/ai-advisor`
Retrieves a cached briefing (`GET`) or generates a structured **AI Solar Site Advisor** briefing via Google Gemini (`POST` with optional `run_id`, `refresh`). Grounded strictly in the locked deterministic scores (`scores_locked: true`).

### 6. `POST /api/analyze`
Validates custom weights (`solar`, `area`, `grid`, `slope`, `infrastructure` summing to `1.0`) and returns recalculated rankings with rank deltas vs baseline.
- **Body**:
```json
{
  "name": "Solar Priority Scenario",
  "preview": false,
  "update_active_weights": true,
  "weights": {
    "solar": 0.50,
    "area": 0.20,
    "grid": 0.15,
    "slope": 0.10,
    "infrastructure": 0.05
  }
}
```
- When `preview: true`, computes and returns rankings without mutating the database.
- Returns `400 Bad Request` with structured error details if weights are negative, missing, unknown, or do not sum to `1.0` within tolerance.

### 7. `GET /api/analysis/history` & `GET /api/analysis/history/{id}`
Lists persisted `AnalysisRun` records and retrieves full site rankings and weight snapshots for a specific historical run.

### 8. `GET /api/configuration/weights`
Returns current active weights, original assessment default weights, and parameter descriptions.

### 9. `GET /api/statistics`
Returns live MySQL-computed KPIs, score distribution, category distribution, top 10 & bottom 10 sites, regional & land-type breakdowns, parameter averages, and recent activity. Supports `region`, `land_type`, `min_score`, `max_score`, and `run_id` query filters.

### 10. `GET /api/export`
Exports filtered sites and active scoring results as downloadable CSV (`format=csv`) or JSON (`format=json`). Respects `search`, `region`, `land_type`, `category`, `min_score`, `max_score`, and `run_id`.

### 11. `POST /api/data/import`
Accepts `multipart/form-data` (`file` CSV + optional `recalculate`) to validate, deduplicate, and import new solar sites atomically.

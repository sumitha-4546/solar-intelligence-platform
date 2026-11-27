# Solar Intelligence Platform — Architecture & Design Decisions

## System Architecture

```mermaid
flowchart LR
    UI["Vue 3 + TypeScript + Tailwind<br/>Leaflet.js & Chart.js"] -->|Axios REST| API["Django REST Framework API<br/>(drf-spectacular OpenAPI)"]
    API --> SC["Scoring Engine<br/>services/scoring.py"]
    API --> EX["Explainable Analysis<br/>services/explainability.py"]
    API --> AI["AI Solar Site Advisor<br/>services/ai_advisor.py"]
    API --> IMP["CSV Importer<br/>apps/imports/services.py"]
    API --> SP["Spatial Service<br/>apps/sites/spatial.py"]
    SP -->|MySQL 8+| MY["MySQL 8.4 (InnoDB)<br/>ST_Distance_Sphere + B-Tree Indexes"]
    SP -->|Fallback| HAV["Indexed BBox + Haversine"]
    SC --> ORM["Django ORM (PyMySQL)<br/>Site / AnalysisRun / AnalysisResult / AiSiteAdvice"]
    ORM --> MY
    AI -->|Locked Scores| GEM["Google Gemini API"]
```

## Database Architecture: MySQL 8.4 (InnoDB)

The platform runs on **MySQL 8.4** via `PyMySQL` (`django.db.backends.mysql`) with strict transactional mode (`STRICT_TRANS_TABLES`) and `utf8mb4` encoding, matching the assessment's relational design:

1. **Schema Alignment**: Preserves `sites`, `analysis_parameters`, `analysis_results`, `sites_with_scores` view, and adds `analysis_runs` and `ai_site_advice` in [`database/schema/mysql_schema.sql`](../database/schema/mysql_schema.sql) and Django migrations.
2. **Spatial Proximity (`apps/sites/spatial.py`)**: Uses MySQL 8's native spherical distance function `ST_Distance_Sphere(POINT(longitude, latitude), POINT(lng, lat))` combined with indexed `latitude`/`longitude` bounding-box pre-filtering, with a Haversine fallback when needed.
3. **Run Grouping & Tie-Free History**: The assessment's `sites_with_scores` view sorted solely by `analysis_timestamp DESC`, which can cause ties during bulk inserts. Adding `AnalysisRun` (`run_id`) and sorting by `(analysis_timestamp DESC, result_id DESC)` ensures deterministic historical retrieval.

## Assessment Document Inconsistencies Identified

1. **`Scoring_Calculation_Reference.md` Line 362 ("Actual database score: 87.45" vs 100.0)**:
   - For Site #9 (*Sulur Airbase Adjacent*: irradiance `6.2`, area `95000`, grid `0.5`, slope `0.8`, road `0.2`), all five component scores equal `100.0`, producing a weighted total of `100.00`. The reference note claiming `87.45` does not match either the Python reference formulas or the SQL `calculate_suitability_scores()` stored procedure in `database_schema.sql`. This platform strictly follows the mathematical formulas (`100.00`).
2. **Slope Formula Simplification in `Full_Stack_Developer_Assessment.md`**:
   - The assessment brief lists `100: 0-5°`, `50: 5-15°`, `0: > 20°` as a high-level summary, whereas `Scoring_Calculation_Reference.md` and `database_schema.sql` specify continuous two-tier piecewise linear interpolation across `5–15°` and `15–20°`. This platform implements the exact piecewise linear equations.
3. **Category Label `40–59` ("Fair" vs "Moderate")**:
   - `Scoring_Calculation_Reference.md` labels `40–59` as `"Fair"`, while the platform specification uses `"Moderate"` (Yellow). We standardize on `"Moderate"` across API responses, legend, and badges.

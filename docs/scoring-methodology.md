# Scoring Methodology — Solar Intelligence Platform

Implemented in `backend/services/scoring.py` (`SuitabilityScorer`).

## 1. Component Normalization (0–100)

1. **Solar Irradiance (`solar_irradiance_kwh`)**:
   - `>= 5.5` kWh/m²/day → `100`
   - `< 3.0` kWh/m²/day → `0`
   - Otherwise → `((irradiance - 3.0) / 2.5) * 100`

2. **Available Land Area (`area_sqm`)**:
   - `>= 50,000` m² → `100`
   - `< 5,000` m² → `0`
   - Otherwise → `((area - 5000) / 45000) * 100`

3. **Grid Distance (`grid_distance_km`)**:
   - `<= 1.0` km → `100`
   - `>= 20.0` km → `0`
   - Otherwise → `100 - ((distance - 1.0) / 19.0) * 100`

4. **Terrain Slope (`slope_degrees`)**:
   - `<= 5.0°` → `100`
   - `> 20.0°` → `0`
   - `5° < slope <= 15°` → `100 - ((slope - 5.0) / 10.0) * 50`
   - `15° < slope <= 20°` → `50 - ((slope - 15.0) / 5.0) * 50`

5. **Infrastructure Proximity (`road_distance_km`)**:
   - `<= 0.5` km → `100`
   - `>= 5.0` km → `0`
   - Otherwise → `100 - ((road_distance - 0.5) / 4.5) * 100`

## 2. Composite Weighted Score

Default assessment weights:
- Solar Irradiance: `0.35` (35%)
- Available Land Area: `0.25` (25%)
- Grid Distance: `0.20` (20%)
- Terrain Slope: `0.15` (15%)
- Infrastructure Proximity: `0.05` (5%)

$$\text{Final Score} = 0.35 S_{\text{solar}} + 0.25 S_{\text{area}} + 0.20 S_{\text{grid}} + 0.15 S_{\text{slope}} + 0.05 S_{\text{infra}}$$

Persisted scores are clamped to `[0, 100]` and rounded to 2 decimal places (`ROUND_HALF_UP`).

## 3. Suitability Categories

| Score Range | Category | Map Color |
|---|---|---|
| 80 – 100 | Excellent | Green (`#10b981`) |
| 60 – 79.99 | Good | Blue (`#3b82f6`) |
| 40 – 59.99 | Moderate | Yellow (`#eab308`) |
| 20 – 39.99 | Poor | Orange (`#f97316`) |
| 0 – 19.99 | Very Poor | Red (`#ef4444`) |

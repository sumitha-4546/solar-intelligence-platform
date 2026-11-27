-- Solar Intelligence Platform - MySQL 8.4 Reference Schema
-- Preserves the assessment's database_schema.sql tables, view, and stored procedure
-- extended with analysis_runs and ai_site_advice for reproducible run history & Gemini caching.

CREATE DATABASE IF NOT EXISTS solar_site_analyzer
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;
USE solar_site_analyzer;

CREATE TABLE IF NOT EXISTS sites (
    site_id INT PRIMARY KEY AUTO_INCREMENT,
    site_name VARCHAR(255) NOT NULL,
    latitude DECIMAL(10, 7) NOT NULL,
    longitude DECIMAL(10, 7) NOT NULL,
    area_sqm INT NOT NULL,
    solar_irradiance_kwh DECIMAL(4, 2) NOT NULL COMMENT 'Average daily solar irradiance in kWh/m2/day',
    grid_distance_km DECIMAL(5, 2) NOT NULL COMMENT 'Distance to nearest power grid in kilometers',
    slope_degrees DECIMAL(4, 2) NOT NULL COMMENT 'Terrain slope in degrees',
    road_distance_km DECIMAL(5, 2) NOT NULL COMMENT 'Distance to nearest road in kilometers',
    elevation_m INT NOT NULL COMMENT 'Elevation above sea level in meters',
    land_type VARCHAR(50) NOT NULL,
    region VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_sites_latitude (latitude),
    INDEX idx_sites_longitude (longitude),
    INDEX idx_sites_coords (latitude, longitude),
    INDEX idx_sites_region (region),
    INDEX idx_sites_land_type (land_type),
    INDEX idx_sites_name (site_name),
    CHECK (latitude >= -90 AND latitude <= 90),
    CHECK (longitude >= -180 AND longitude <= 180),
    CHECK (area_sqm >= 0),
    CHECK (solar_irradiance_kwh >= 0),
    CHECK (grid_distance_km >= 0),
    CHECK (slope_degrees >= 0 AND slope_degrees <= 90),
    CHECK (road_distance_km >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS analysis_parameters (
    param_id INT PRIMARY KEY AUTO_INCREMENT,
    parameter_name VARCHAR(100) NOT NULL UNIQUE,
    weight_value DECIMAL(6, 5) NOT NULL COMMENT 'Weight value between 0 and 1',
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CHECK (weight_value >= 0 AND weight_value <= 1)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS analysis_runs (
    run_id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(150) NOT NULL,
    weights_snapshot JSON NOT NULL,
    is_default BOOLEAN DEFAULT FALSE,
    sites_analyzed INT NOT NULL DEFAULT 0,
    average_score DECIMAL(5, 2) NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_runs_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS analysis_results (
    result_id INT PRIMARY KEY AUTO_INCREMENT,
    site_id INT NOT NULL,
    run_id INT NULL,
    solar_irradiance_score DECIMAL(5, 2) NOT NULL,
    area_score DECIMAL(5, 2) NOT NULL,
    grid_distance_score DECIMAL(5, 2) NOT NULL,
    slope_score DECIMAL(5, 2) NOT NULL,
    infrastructure_score DECIMAL(5, 2) NOT NULL,
    total_suitability_score DECIMAL(5, 2) NOT NULL COMMENT 'Final weighted score out of 100',
    analysis_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    parameters_snapshot JSON NOT NULL COMMENT 'JSON snapshot of weights used for this analysis',
    FOREIGN KEY (site_id) REFERENCES sites(site_id) ON DELETE CASCADE,
    FOREIGN KEY (run_id) REFERENCES analysis_runs(run_id) ON DELETE CASCADE,
    INDEX idx_results_total_score (total_suitability_score),
    INDEX idx_results_site_id (site_id),
    INDEX idx_results_run_id (run_id),
    INDEX idx_results_timestamp (analysis_timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS ai_site_advice (
    advice_id INT PRIMARY KEY AUTO_INCREMENT,
    site_id INT NOT NULL,
    run_id INT NULL,
    model_name VARCHAR(100) NOT NULL,
    weights_snapshot JSON NOT NULL,
    advice_payload JSON NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (site_id) REFERENCES sites(site_id) ON DELETE CASCADE,
    FOREIGN KEY (run_id) REFERENCES analysis_runs(run_id) ON DELETE CASCADE,
    UNIQUE KEY uq_ai_advice_site_run (site_id, run_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO analysis_parameters (parameter_name, weight_value, description, is_active) VALUES
('solar_irradiance_weight', 0.35000, 'Weight for solar irradiance in suitability calculation', TRUE),
('area_weight', 0.25000, 'Weight for available land area in suitability calculation', TRUE),
('grid_distance_weight', 0.20000, 'Weight for distance to power grid in suitability calculation', TRUE),
('slope_weight', 0.15000, 'Weight for terrain slope in suitability calculation', TRUE),
('infrastructure_weight', 0.05000, 'Weight for road/infrastructure proximity in suitability calculation', TRUE);

CREATE OR REPLACE VIEW sites_with_scores AS
SELECT
    s.site_id,
    s.site_name,
    s.latitude,
    s.longitude,
    s.area_sqm,
    s.solar_irradiance_kwh,
    s.grid_distance_km,
    s.slope_degrees,
    s.road_distance_km,
    s.elevation_m,
    s.land_type,
    s.region,
    ar.solar_irradiance_score,
    ar.area_score,
    ar.grid_distance_score,
    ar.slope_score,
    ar.infrastructure_score,
    ar.total_suitability_score,
    ar.analysis_timestamp
FROM sites s
LEFT JOIN (
    SELECT
        site_id,
        solar_irradiance_score,
        area_score,
        grid_distance_score,
        slope_score,
        infrastructure_score,
        total_suitability_score,
        analysis_timestamp,
        ROW_NUMBER() OVER (PARTITION BY site_id ORDER BY analysis_timestamp DESC, result_id DESC) AS rn
    FROM analysis_results
) ar ON s.site_id = ar.site_id AND ar.rn = 1;

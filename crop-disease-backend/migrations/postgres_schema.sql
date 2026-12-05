-- Production PostgreSQL Schema Migration for CropCare AI
-- Mirrors SQLite schema in crop-disease-backend/app/database.py 1:1

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    identifier TEXT NOT NULL UNIQUE,
    username TEXT DEFAULT '',
    display_name TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'farmer' CHECK (role IN ('farmer', 'agronomist')),
    license_id TEXT DEFAULT '',
    dob TEXT DEFAULT '',
    qualification TEXT DEFAULT '',
    issuing_body TEXT DEFAULT '',
    document_url TEXT DEFAULT '',
    document_sha256 TEXT DEFAULT '',
    is_verified BOOLEAN DEFAULT FALSE
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
ON users (LOWER(username)) WHERE TRIM(COALESCE(username, '')) != '';

CREATE TABLE IF NOT EXISTS agronomist_registry (
    id BIGSERIAL PRIMARY KEY,
    license_id TEXT NOT NULL UNIQUE,
    dob TEXT NOT NULL,
    qualification TEXT NOT NULL,
    issuing_body TEXT NOT NULL,
    full_name TEXT NOT NULL,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS otp_challenges (
    id TEXT PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    identifier TEXT NOT NULL,
    channel TEXT NOT NULL,
    purpose TEXT NOT NULL,
    otp_hash TEXT NOT NULL,
    attempts INTEGER DEFAULT 0,
    used BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS farms (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    owner_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    name TEXT NOT NULL UNIQUE,
    owner_name TEXT DEFAULT '',
    location TEXT DEFAULT '',
    role TEXT DEFAULT 'farmer',
    area_acres DOUBLE PRECISION DEFAULT 1.0
);

CREATE TABLE IF NOT EXISTS scans (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    owner_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    class_key TEXT NOT NULL,
    crop TEXT NOT NULL,
    disease_name TEXT NOT NULL,
    cause_type TEXT DEFAULT '',
    confidence DOUBLE PRECISION NOT NULL,
    severity_level TEXT DEFAULT 'Unknown',
    severity_percent DOUBLE PRECISION DEFAULT 0.0,
    latency_ms DOUBLE PRECISION DEFAULT 0.0,
    is_ood BOOLEAN DEFAULT FALSE,
    notes TEXT DEFAULT '',
    plot_tag TEXT DEFAULT '',
    farm_name TEXT DEFAULT 'Default Farm',
    growth_stage TEXT DEFAULT '',
    image_url TEXT DEFAULT '',
    heatmap_url TEXT DEFAULT '',
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    leaf_quality_score DOUBLE PRECISION DEFAULT 0.0,
    user_feedback TEXT DEFAULT '',
    corrected_label TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS spray_logs (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    owner_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    farm_name TEXT DEFAULT 'Default Farm',
    plot_tag TEXT DEFAULT '',
    product_name TEXT NOT NULL,
    frac_code TEXT NOT NULL,
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS consultations (
    id BIGSERIAL PRIMARY KEY,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    owner_id BIGINT REFERENCES users(id) ON DELETE SET NULL,
    scan_id BIGINT REFERENCES scans(id) ON DELETE SET NULL,
    farm_name TEXT DEFAULT 'Default Farm',
    farmer_name TEXT DEFAULT '',
    location TEXT DEFAULT '',
    crop TEXT DEFAULT '',
    disease_name TEXT DEFAULT '',
    confidence DOUBLE PRECISION DEFAULT 0.0,
    severity_percent DOUBLE PRECISION DEFAULT 0.0,
    image_url TEXT DEFAULT '',
    heatmap_url TEXT DEFAULT '',
    question TEXT DEFAULT '',
    status TEXT DEFAULT 'open',
    officer_reply TEXT DEFAULT '',
    resolved_at TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_scans_farm_created ON scans (farm_name, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scans_plot_tag ON scans (plot_tag);
CREATE INDEX IF NOT EXISTS idx_scans_owner ON scans (owner_id);
CREATE INDEX IF NOT EXISTS idx_spray_logs_plot ON spray_logs (farm_name, plot_tag, id DESC);
CREATE INDEX IF NOT EXISTS idx_consultations_status ON consultations (status, id DESC);

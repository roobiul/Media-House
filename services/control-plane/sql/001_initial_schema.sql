-- Robiul AI Studio — Initial PostgreSQL Schema (Neon Free Tier)
-- Safe, idempotent migration for Phase 2 Cloud Foundation

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Topics researched & ranked by Research Agent
CREATE TABLE IF NOT EXISTS topics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'awareness',
    source_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    trend_score NUMERIC(5,2) NOT NULL DEFAULT 0.0,
    status TEXT NOT NULL DEFAULT 'PROPOSED'
        CHECK (status IN ('PROPOSED', 'SELECTED', 'IN_PRODUCTION', 'COMPLETED', 'REJECTED')),
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Bengali scripts & shot-by-shot storyboards
CREATE TABLE IF NOT EXISTS scripts_storyboards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    topic_id UUID REFERENCES topics(id) ON DELETE SET NULL,
    format TEXT NOT NULL DEFAULT 'VERTICAL_SHORT_9_16'
        CHECK (format IN ('VERTICAL_SHORT_9_16', 'HORIZONTAL_16_9')),
    target_duration_sec INTEGER NOT NULL DEFAULT 60,
    bengali_script TEXT NOT NULL,
    storyboard_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    version INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL DEFAULT 'DRAFT'
        CHECK (status IN ('DRAFT', 'READY_FOR_PRODUCTION', 'APPROVED', 'ARCHIVED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Recurring characters & environment assets (Rahim Kaka, Karim Kaka, Suman)
CREATE TABLE IF NOT EXISTS characters_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL UNIQUE,
    asset_type TEXT NOT NULL CHECK (asset_type IN ('CHARACTER', 'ENVIRONMENT', 'PROP', 'VOICE_PROFILE')),
    description TEXT NOT NULL,
    reference_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    blender_asset_path TEXT,
    prompt_anchor TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Registered On-Demand Local GPU Workers
CREATE TABLE IF NOT EXISTS workers (
    worker_id TEXT PRIMARY KEY,
    hostname TEXT NOT NULL,
    gpu_name TEXT,
    vram_total_mb INTEGER,
    vram_free_mb INTEGER,
    ram_free_mb INTEGER,
    disk_free_gb NUMERIC(8,2),
    status TEXT NOT NULL DEFAULT 'OFFLINE' CHECK (status IN ('ONLINE', 'BUSY', 'OFFLINE')),
    last_heartbeat TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Persistent Job Queue (Cloud <-> Local GPU Worker)
CREATE TABLE IF NOT EXISTS render_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    script_id UUID REFERENCES scripts_storyboards(id) ON DELETE CASCADE,
    job_type TEXT NOT NULL CHECK (job_type IN ('COMFYUI_IMAGE', 'BLENDER_RENDER', 'PIPER_TTS', 'FFMPEG_ASSEMBLE', 'FULL_SHORT_PIPELINE')),
    priority INTEGER NOT NULL DEFAULT 5,
    status TEXT NOT NULL DEFAULT 'PENDING_LOCAL_GPU'
        CHECK (status IN ('PENDING_LOCAL_GPU', 'CLAIMED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    assigned_worker_id TEXT REFERENCES workers(worker_id) ON DELETE SET NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    checkpoint_data JSONB NOT NULL DEFAULT '{}'::jsonb,
    output_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    output_sha256 TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    error_message TEXT,
    claimed_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_render_jobs_queue
    ON render_jobs (status, priority DESC, created_at ASC);

-- 6. Mandatory Human Approval Gate (Never auto-publish without APPROVED_BY_ROBIUL)
CREATE TABLE IF NOT EXISTS approvals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    script_id UUID REFERENCES scripts_storyboards(id) ON DELETE CASCADE,
    render_job_id UUID REFERENCES render_jobs(id) ON DELETE SET NULL,
    video_preview_url TEXT,
    seo_report JSONB NOT NULL DEFAULT '{}'::jsonb,
    qc_report JSONB NOT NULL DEFAULT '{}'::jsonb,
    approval_status TEXT NOT NULL DEFAULT 'PENDING_HUMAN_REVIEW'
        CHECK (approval_status IN ('PENDING_HUMAN_REVIEW', 'APPROVED_BY_ROBIUL', 'REJECTED', 'CHANGES_REQUESTED')),
    reviewer_note TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 7. Free-Tier LLM Usage & Quota Tracking
CREATE TABLE IF NOT EXISTS llm_usage_logs (
    id BIGSERIAL PRIMARY KEY,
    provider TEXT NOT NULL,
    model TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    status_code INTEGER NOT NULL DEFAULT 200,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Seed initial recurring characters
INSERT INTO characters_assets (name, asset_type, description, prompt_anchor)
VALUES
    ('Rahim Kaka', 'CHARACTER', 'Middle-aged Bangladeshi small shopkeeper who makes common financial & business mistakes.', 'friendly Bangladeshi middle-aged man, panjabi, lungi, village shopkeeper, stylized 3D Pixar-like character'),
    ('Karim Kaka', 'CHARACTER', 'Experienced, wise Bangladeshi businessman who advises others calmly.', 'wise Bangladeshi elder businessman, glasses, neat panjabi, calm expression, stylized 3D character'),
    ('Suman', 'CHARACTER', 'Young, tech-aware Bangladeshi helper who explains digital tools simply.', 'young Bangladeshi man in his 20s, casual t-shirt, holding smartphone, stylized 3D character'),
    ('Bangladeshi Village Set', 'ENVIRONMENT', 'Fictional Bangladeshi village with tea stall, grocery shop, dirt/brick road, trees, and market.', 'vibrant Bangladeshi rural village market, small tin-roof shop, green trees, warm natural sunlight, stylized 3D')
ON CONFLICT (name) DO NOTHING;

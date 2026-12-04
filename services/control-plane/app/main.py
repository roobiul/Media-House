"""Robiul AI Studio — 24/7 Cloud Control Plane API."""

import hmac
from typing import Any, Optional
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, Field

from .config import Settings, get_settings
from .db import check_db_health, get_db_connection
from .llm_gateway import get_configured_providers_status
from .orchestrator import run_text_production_pipeline
from .telegram import send_telegram_message

app = FastAPI(title="Robiul AI Studio Control Plane", version="0.1.0")


def verify_worker_token(
    x_worker_token: Optional[str] = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> str:
    """Authenticate local worker or admin requests via shared secret header."""
    if not settings.worker_shared_token:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="WORKER_SHARED_TOKEN is not configured on server.",
        )
    if not x_worker_token or not hmac.compare_digest(x_worker_token, settings.worker_shared_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Worker-Token.",
        )
    return x_worker_token


class HeartbeatPayload(BaseModel):
    worker_id: str = Field(..., min_length=1, max_length=64)
    hostname: str = Field(..., min_length=1, max_length=128)
    gpu_name: Optional[str] = None
    vram_total_mb: Optional[int] = None
    vram_free_mb: Optional[int] = None
    ram_free_mb: Optional[int] = None
    disk_free_gb: Optional[float] = None
    status: str = Field(default="ONLINE", pattern="^(ONLINE|BUSY|OFFLINE)$")


class CreateJobPayload(BaseModel):
    script_id: Optional[UUID] = None
    job_type: str = Field(
        ...,
        pattern="^(COMFYUI_IMAGE|BLENDER_RENDER|PIPER_TTS|FFMPEG_ASSEMBLE|FULL_SHORT_PIPELINE)$",
    )
    priority: int = Field(default=5, ge=1, le=10)
    payload: dict[str, Any] = Field(default_factory=dict)


class ClaimJobPayload(BaseModel):
    worker_id: str = Field(..., min_length=1, max_length=64)


class CompleteJobPayload(BaseModel):
    worker_id: str
    output_urls: list[str] = Field(default_factory=list)
    output_sha256: Optional[str] = None


class FailJobPayload(BaseModel):
    worker_id: str
    error_message: str


async def check_redis_health(settings: Settings) -> str:
    """Verify Upstash Redis REST connectivity if configured."""
    if not settings.upstash_redis_rest_url or not settings.upstash_redis_rest_token:
        return "not_configured"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                f"{settings.upstash_redis_rest_url.rstrip('/')}/ping",
                headers={"Authorization": f"Bearer {settings.upstash_redis_rest_token}"},
            )
            return "connected" if resp.status_code == 200 else f"http_{resp.status_code}"
    except httpx.HTTPError as exc:
        return f"error: {type(exc).__name__}"


@app.get("/health")
async def health_check(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    """Return real connectivity status for Control Plane dependencies."""
    db_status = check_db_health()
    redis_status = await check_redis_health(settings)
    telegram_configured = bool(settings.telegram_bot_token and settings.telegram_chat_id)
    return {
        "service": settings.app_name,
        "status": "ok" if db_status == "connected" else "degraded",
        "database": db_status,
        "redis": redis_status,
        "telegram_configured": telegram_configured,
        "llm_providers": get_configured_providers_status(),
    }


class PipelineRunPayload(BaseModel):
    niche_hint: str = Field(
        default="Bangladeshi small business mistakes, digital payments, and rural awareness",
        min_length=3,
        max_length=300,
    )


@app.post("/pipeline/run")
async def trigger_text_pipeline(
    data: PipelineRunPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, Any]:
    """Run Phase 3 LangGraph pipeline: Research -> Bengali Script -> Storyboard -> SEO -> Queue."""
    result = await run_text_production_pipeline(data.niche_hint)
    if result.get("error"):
        raise HTTPException(status_code=503, detail=result["error"])
    return {
        "status": "queued_for_local_gpu",
        "topic_id": result.get("topic_id"),
        "script_id": result.get("script_id"),
        "render_job_id": result.get("render_job_id"),
        "selected_topic": result.get("selected_topic"),
        "bengali_script": result.get("bengali_script"),
        "scenes_count": len(result.get("storyboard", {}).get("scenes", [])),
        "seo_report": result.get("seo_report"),
    }


@app.post("/workers/heartbeat")
def worker_heartbeat(
    data: HeartbeatPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, str]:
    """Upsert local GPU worker status and hardware telemetry."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO workers (
                    worker_id, hostname, gpu_name, vram_total_mb,
                    vram_free_mb, ram_free_mb, disk_free_gb, status, last_heartbeat
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (worker_id) DO UPDATE SET
                    hostname = EXCLUDED.hostname,
                    gpu_name = EXCLUDED.gpu_name,
                    vram_total_mb = EXCLUDED.vram_total_mb,
                    vram_free_mb = EXCLUDED.vram_free_mb,
                    ram_free_mb = EXCLUDED.ram_free_mb,
                    disk_free_gb = EXCLUDED.disk_free_gb,
                    status = EXCLUDED.status,
                    last_heartbeat = NOW();
                """,
                (
                    data.worker_id,
                    data.hostname,
                    data.gpu_name,
                    data.vram_total_mb,
                    data.vram_free_mb,
                    data.ram_free_mb,
                    data.disk_free_gb,
                    data.status,
                ),
            )
            conn.commit()
    return {"status": "recorded", "worker_id": data.worker_id}


@app.post("/jobs", status_code=status.HTTP_201_CREATED)
def create_job(
    data: CreateJobPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, Any]:
    """Enqueue a new job for the on-demand Local GPU Worker."""
    import json

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO render_jobs (script_id, job_type, priority, payload)
                VALUES (%s, %s, %s, %s::jsonb)
                RETURNING id, job_type, priority, status, created_at;
                """,
                (
                    str(data.script_id) if data.script_id else None,
                    data.job_type,
                    data.priority,
                    json.dumps(data.payload),
                ),
            )
            job = cur.fetchone()
            conn.commit()
    return {"job": job}


@app.post("/jobs/claim")
def claim_next_job(
    data: ClaimJobPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, Any]:
    """Atomically claim the highest-priority pending job (prevents duplicates)."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                WITH next_job AS (
                    SELECT id
                    FROM render_jobs
                    WHERE status = 'PENDING_LOCAL_GPU'
                    ORDER BY priority DESC, created_at ASC
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                )
                UPDATE render_jobs r
                SET status = 'CLAIMED',
                    assigned_worker_id = %s,
                    claimed_at = NOW(),
                    updated_at = NOW()
                FROM next_job
                WHERE r.id = next_job.id
                RETURNING r.id, r.script_id, r.job_type, r.priority, r.payload, r.checkpoint_data;
                """,
                (data.worker_id,),
            )
            job = cur.fetchone()
            conn.commit()
    return {"job": job}


@app.post("/jobs/{job_id}/complete")
async def complete_job(
    job_id: UUID,
    data: CompleteJobPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, str]:
    """Mark a claimed job as completed and notify Robiul on Telegram."""
    import json

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE render_jobs
                SET status = 'COMPLETED',
                    output_urls = %s::jsonb,
                    output_sha256 = %s,
                    completed_at = NOW(),
                    updated_at = NOW()
                WHERE id = %s AND assigned_worker_id = %s
                RETURNING id, job_type;
                """,
                (json.dumps(data.output_urls), data.output_sha256, str(job_id), data.worker_id),
            )
            updated = cur.fetchone()
            if not updated:
                raise HTTPException(status_code=404, detail="Job not found or not assigned to worker.")
            conn.commit()

    await send_telegram_message(
        f"✅ <b>Job Completed</b>\nID: <code>{job_id}</code>\nType: {updated['job_type']}\nWorker: {data.worker_id}"
    )
    return {"status": "completed", "job_id": str(job_id)}


@app.post("/jobs/{job_id}/fail")
async def fail_job(
    job_id: UUID,
    data: FailJobPayload,
    _: str = Depends(verify_worker_token),
) -> dict[str, Any]:
    """Handle job failure with automatic retry up to max_retries."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE render_jobs
                SET retry_count = retry_count + 1,
                    status = CASE
                        WHEN retry_count + 1 < max_retries THEN 'PENDING_LOCAL_GPU'
                        ELSE 'FAILED'
                    END,
                    error_message = %s,
                    updated_at = NOW()
                WHERE id = %s AND assigned_worker_id = %s
                RETURNING id, status, retry_count, max_retries;
                """,
                (data.error_message, str(job_id), data.worker_id),
            )
            updated = cur.fetchone()
            if not updated:
                raise HTTPException(status_code=404, detail="Job not found or not assigned to worker.")
            conn.commit()

    if updated["status"] == "FAILED":
        await send_telegram_message(
            f"❌ <b>Job Failed</b>\nID: <code>{job_id}</code>\nError: {data.error_message}"
        )
    return {"status": updated["status"], "retry_count": updated["retry_count"]}

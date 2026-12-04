# Robiul AI Studio

**Hybrid Cloud + Local AI Virtual Media Production House** (100% Free-First, Human-Approved Publishing).

## Architecture Overview
- **Cloud Control Plane (24/7)**: FastAPI Control Plane + LangGraph Agents + LiteLLM Gateway + Neon PostgreSQL + Upstash Redis + Supabase Storage / Cloudflare R2 + Telegram Bot.
- **Local GPU Worker (On-Demand)**: Windows 11 + NVIDIA RTX 3050 (4GB VRAM) running ComfyUI (SD 1.5), Blender (Eevee), Piper TTS, and FFmpeg via secure outbound polling.

## Project Structure
- `apps/control-center/` — Web Dashboard (Laptop & iPhone)
- `services/control-plane/` — 24/7 Cloud API, Orchestrator, & Database Migrations
- `services/worker/` — On-Demand Local GPU Worker Daemon
- `docs/` — Architecture, Decision Log, Implementation Checklist, & Known Issues
- `projects/` — Local workspace for sample video assets and outputs (media binaries gitignored)

# Implementation Checklist — Robiul AI Studio

## Phase 0: Discovery & Audit
- [x] Understand vision & 100% free-first rules
- [x] Audit hardware (RTX 3050 4GB, Driver 616.64, CUDA 13.4, 12 logical CPUs)
- [x] Audit storage (`F:\` 54.19 GB free verified)
- [x] Audit installed tools (Python 3.14.0, Node v24.18.0, Git 2.55.0)

## Phase 1: Architecture & Research
- [x] Evaluate hosting, LLM gateways, TTS, 4GB VRAM video/3D tools
- [x] Deliver 16-section Master Project Plan & lock core decisions

## Phase 2: Cloud Foundation
- [x] Step 2.1: Initialize `f:\Media House` skeleton, `.gitignore`, and `docs/`
- [x] Step 2.2: Create Neon PostgreSQL schema & migrations
- [x] Step 2.3: Build Control Plane FastAPI service (`/health`, `/workers/heartbeat`, `/jobs/claim`, Telegram notifier)
- [x] Step 2.4: Connect Neon, Upstash, Render/Koyeb, Storage & Telegram Bot and verify live `/health`

## Phase 3: Agent Foundation
- [x] Step 3.1: Configure Free-First LLM Gateway (`litellm` Router: Gemini + Groq + OpenRouter `:free`) & `llm_usage_logs`
- [x] Step 3.2: Build Specialist Agents (Research, Bengali Scriptwriter, Director/Storyboard, SEO & Growth)
- [x] Step 3.3: Build LangGraph Main Manager Orchestrator & Control Plane `/pipeline/run` endpoint
- [ ] Step 3.4: Test end-to-end text pipeline (Topic → Bengali Script → Storyboard → SEO → Queued Render Job)

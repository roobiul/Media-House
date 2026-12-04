# Project Decision Log — Robiul AI Studio

| ID | Date | Decision | Rationale / Context | Status |
| :--- | :--- | :--- | :--- | :--- |
| D-001 | 2026-12-04 | **No-Card Free-First Cloud Stack**: Neon PostgreSQL + Supabase + Render/Koyeb + Upstash Redis + Cloudflare R2 (Supabase Storage as card-free fallback) | Avoids credit card / billing risk while keeping 24/7 Cloud Control Plane online for \$0. | Approved |
| D-002 | 2026-12-04 | **Local Storage Target**: `F:\` drive (54.19 GB verified free) | `C:\` (11.32 GB) and `D:\` (8.56 GB) are too tight for media tools and models. | Approved |
| D-003 | 2026-12-04 | **First Sample Video Format**: 60-second Vertical Short/Reel (`9:16`) | Fastest end-to-end test across YouTube Shorts, FB Reels, IG Reels, and TikTok. | Approved |
| D-004 | 2026-12-04 | **Bengali Voiceover**: Piper TTS initially, user's own voice later | 100% offline, open-source, and commercially safe (avoids `edge-tts` ToS risk). | Approved |
| D-005 | 2026-12-04 | **Notifications**: Telegram Bot + Web Dashboard | Instant alerts on iPhone & laptop without polling overhead. | Approved |
| D-006 | 2026-12-04 | **Orchestration**: LangGraph + n8n + LiteLLM Proxy | Clean separation of state-machine agents, workflow webhooks, and free-tier LLM routing. | Approved |
| D-007 | 2026-12-04 | **Human-in-the-Loop Gate**: Mandatory explicit approval before publishing | Strict safety rule: zero auto-publishing without Robiul's approval. | Approved |

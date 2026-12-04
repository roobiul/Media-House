# Known Issues & Hardware Constraints — Robiul AI Studio

1. **4GB VRAM Limit (RTX 3050 Laptop GPU)**:
   - Heavyweight local video generation models (e.g., LTX-2, 14B Wan models) are not practical on 4GB VRAM.
   - **Mitigation**: Hybrid approach using Blender (Eevee) for consistent 3D characters (Rahim Kaka, Karim Kaka, Suman) & village sets, ComfyUI with SD 1.5 Low-VRAM for illustrations/backgrounds, and FFmpeg for final assembly.
2. **Python 3.14.0 Installed Globally**:
   - System has Python 3.14.0 (`C:\Program Files\Python314\python.exe`). Many AI/ML packages (PyTorch, ComfyUI, LangGraph dependencies) may lack prebuilt wheels for 3.14.
   - **Mitigation**: Use `uv` or dedicated Python 3.11/3.12 virtual environments for local worker and AI packages in Phase 4.
3. **Cloudflare R2 Card Verification**:
   - Cloudflare R2 free tier (10 GB) may prompt for a payment method on file during activation.
   - **Mitigation**: Use Supabase Storage (1 GB free, no credit card) as immediate fallback if R2 requires a card.
4. **Render / Koyeb Free-Tier Cold Starts**:
   - Render sleeps after 15 mins of inactivity; Koyeb after 1 hour.
   - **Mitigation**: Worker outbound polling uses 60s timeout and exponential backoff.

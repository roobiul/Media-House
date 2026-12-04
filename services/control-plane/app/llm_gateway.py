"""Unified Free-First LLM Gateway powered by LiteLLM Router.

Strict rules:
- Never fall back to paid models.
- Cooldown after 429 rate limits and retry eligible temporary failures.
- Log token usage to PostgreSQL (llm_usage_logs).
"""

from typing import Any, Optional
import litellm
from litellm import Router

from .config import get_settings
from .db import get_db_connection

litellm.drop_params = True


class QuotaExhaustedError(RuntimeError):
    """Raised when all configured free-tier LLM providers are unavailable or rate-limited."""


def _build_free_model_list() -> list[dict[str, Any]]:
    """Build LiteLLM model_list exclusively from configured free-tier providers."""
    settings = get_settings()
    models: list[dict[str, Any]] = []

    if settings.gemini_api_key:
        for group in ("smart-writer", "bengali-scriptwriter", "fast-worker", "vision-reviewer"):
            models.append(
                {
                    "model_name": group,
                    "litellm_params": {
                        "model": settings.gemini_model,
                        "api_key": settings.gemini_api_key,
                    },
                }
            )

    if settings.groq_api_key:
        for group in ("smart-writer", "bengali-scriptwriter"):
            models.append(
                {
                    "model_name": group,
                    "litellm_params": {
                        "model": "groq/llama-3.3-70b-versatile",
                        "api_key": settings.groq_api_key,
                    },
                }
            )
        models.append(
            {
                "model_name": "fast-worker",
                "litellm_params": {
                    "model": "groq/llama-3.1-8b-instant",
                    "api_key": settings.groq_api_key,
                },
            }
        )

    if settings.openrouter_api_key:
        for group in ("smart-writer", "bengali-scriptwriter", "fast-worker"):
            models.append(
                {
                    "model_name": group,
                    "litellm_params": {
                        "model": "openrouter/meta-llama/llama-3.3-70b-instruct:free",
                        "api_key": settings.openrouter_api_key,
                    },
                }
            )

    if settings.openai_compat_base_url and settings.openai_compat_api_key:
        for group in ("smart-writer", "bengali-scriptwriter", "fast-worker", "vision-reviewer"):
            models.append(
                {
                    "model_name": group,
                    "litellm_params": {
                        "model": f"openai/{settings.openai_compat_model}",
                        "api_base": settings.openai_compat_base_url,
                        "api_key": settings.openai_compat_api_key,
                    },
                }
            )

    return models


def get_router() -> Router:
    """Create a LiteLLM Router configured with free-tier cooldowns and retries."""
    model_list = _build_free_model_list()
    if not model_list:
        raise QuotaExhaustedError(
            "No free LLM API keys configured (GEMINI_API_KEY, GROQ_API_KEY, or OPENROUTER_API_KEY)."
        )
    return Router(
        model_list=model_list,
        routing_strategy="simple-shuffle",
        num_retries=2,
        cooldown_time=60,
        allowed_fails=2,
    )


def _log_usage(
    provider: str,
    model: str,
    agent_name: str,
    prompt_tokens: int,
    completion_tokens: int,
    status_code: int,
) -> None:
    """Persist token usage to Neon PostgreSQL without breaking agent execution."""
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO llm_usage_logs
                        (provider, model, agent_name, prompt_tokens, completion_tokens, status_code)
                    VALUES (%s, %s, %s, %s, %s, %s);
                    """,
                    (provider, model, agent_name, prompt_tokens, completion_tokens, status_code),
                )
                conn.commit()
    except Exception:
        # Never crash production pipeline if telemetry logging fails
        pass


async def call_free_llm(
    model_group: str,
    system_prompt: str,
    user_prompt: str,
    agent_name: str,
    temperature: float = 0.7,
    response_format: Optional[dict[str, Any]] = None,
) -> str:
    """Call a free-tier model group with automatic fallback and usage logging."""
    router = get_router()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    kwargs: dict[str, Any] = {
        "model": model_group,
        "messages": messages,
        "temperature": temperature,
    }
    if response_format is not None:
        kwargs["response_format"] = response_format

    try:
        response = await router.acompletion(**kwargs)
    except Exception as exc:
        _log_usage("router", model_group, agent_name, 0, 0, 429)
        raise QuotaExhaustedError(
            f"All free-tier providers in '{model_group}' failed or hit rate limits: {type(exc).__name__}: {str(exc)[:200]}"
        ) from exc

    used_model = getattr(response, "model", model_group) or model_group
    provider = used_model.split("/")[0] if "/" in used_model else "free-tier"
    usage = getattr(response, "usage", None)
    prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
    completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)

    _log_usage(provider, used_model, agent_name, prompt_tokens, completion_tokens, 200)
    content = response.choices[0].message.content
    return content or ""


def get_configured_providers_status() -> dict[str, bool]:
    """Return boolean availability of configured free providers (never exposes keys)."""
    settings = get_settings()
    return {
        "gemini_free": bool(settings.gemini_api_key),
        "groq_free": bool(settings.groq_api_key),
        "openrouter_free": bool(settings.openrouter_api_key),
        "openai_compat_proxy": bool(settings.openai_compat_base_url and settings.openai_compat_api_key),
    }

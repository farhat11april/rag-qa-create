import os
import time
import random
from typing import Optional

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

DEFAULT_XAI_MODEL = "grok-beta"
FALLBACK_XAI_MODEL = "grok-2-latest"
DEFAULT_XAI_BASE_URL = "https://api.x.ai/v1"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
FALLBACK_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GROQ_BASE_URL = "https://api.groq.com/openai/v1"
PLACEHOLDER_KEYS = {
    "your_grok_api_key",
    "GROK_API_KEY",
    "your_api_key",
    "changeme",
    "replace_me",
}


def _get_api_key() -> str:
    api_key = os.getenv("GROK_API_KEY", "").strip() or os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "No LLM API key is set. Add `GROK_API_KEY` (xAI) or `GROQ_API_KEY` (Groq) to `.env`."
        )
    if api_key.lower() in PLACEHOLDER_KEYS:
        raise ValueError(
            "GROK_API_KEY is set to a placeholder value. Replace it with a real key from xAI console."
        )
    return api_key


def _detect_provider(api_key: str) -> str:
    explicit = os.getenv("LLM_PROVIDER", "").strip().lower()
    if explicit in {"xai", "grok", "groq"}:
        return "groq" if explicit == "groq" else "xai"
    return "groq" if api_key.startswith("gsk_") else "xai"


def _provider_config(api_key: str) -> dict[str, str]:
    provider = _detect_provider(api_key)
    if provider == "groq":
        model = (
            os.getenv("GROQ_MODEL", "").strip()
            or os.getenv("LLM_MODEL", "").strip()
            or DEFAULT_GROQ_MODEL
        )
        if model.startswith("grok"):
            model = DEFAULT_GROQ_MODEL
        return {
            "provider": provider,
            "base_url": os.getenv("GROQ_BASE_URL", DEFAULT_GROQ_BASE_URL).strip()
            or DEFAULT_GROQ_BASE_URL,
            "model": model,
            "fallback_model": FALLBACK_GROQ_MODEL,
        }

    return {
        "provider": provider,
        "base_url": os.getenv("GROK_BASE_URL", DEFAULT_XAI_BASE_URL).strip()
        or DEFAULT_XAI_BASE_URL,
        "model": os.getenv("GROK_MODEL", "").strip() or os.getenv("LLM_MODEL", "").strip() or DEFAULT_XAI_MODEL,
        "fallback_model": FALLBACK_XAI_MODEL,
    }


def get_llm_client() -> tuple[OpenAI, dict[str, str]]:
    api_key = _get_api_key()
    config = _provider_config(api_key)
    client = OpenAI(api_key=api_key, base_url=config["base_url"])
    return client, config


def generate_answer(
    prompt: str,
    model_name: Optional[str] = None,
    max_retries: int = 3,
) -> str:
    client, config = get_llm_client()
    provider = config["provider"]
    primary_model = model_name or config["model"]
    fallback_model = config["fallback_model"]

    # Try the primary model first, then fall back to the lighter model if overloaded
    models_to_try = [primary_model]
    if primary_model != fallback_model:
        models_to_try.append(fallback_model)

    last_error = None

    for current_model in models_to_try:
        for attempt in range(max_retries):
            try:
                response = client.chat.completions.create(
                    model=current_model,
                    messages=[
                        {"role": "system", "content": "You are a helpful RAG assistant."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                )
                text = (
                    response.choices[0].message.content
                    if response.choices and response.choices[0].message
                    else None
                )
                return text.strip() if text else "I couldn't generate a response."

            except Exception as exc:
                message = str(exc)
                body_text = str(getattr(exc, "body", "") or "")
                combined = f"{message} {body_text}".lower()

                if (
                    "invalid_api_key" in combined
                    or "incorrect api key" in combined
                    or "api key provided" in combined
                    or "api key" in combined and "incorrect" in combined
                ):
                    raise ValueError(
                        "Invalid API key for configured LLM provider. "
                        "If using xAI Grok, set GROK_API_KEY. If using Groq, set GROQ_API_KEY."
                    ) from exc
                if (
                    ("not found" in combined and "model" in combined)
                    or "model" in combined and "does not exist" in combined
                    or "model" in combined and "do not have access" in combined
                ):
                    raise ValueError(
                        f"Selected model (`{current_model}`) is unavailable for provider `{provider}`. "
                        "Set GROK_MODEL (xAI) or GROQ_MODEL (Groq) to a supported model and retry."
                    ) from exc
                last_error = exc
                if (
                    any(s in combined for s in ["timeout", "unavailable", "rate limit", "503"])
                    and attempt < max_retries - 1
                ):
                    # Exponential backoff with jitter: ~1s, ~2s, ~4s...
                    delay = (2 ** attempt) + random.uniform(0, 0.5)
                    time.sleep(delay)
                    continue
                # Move on to fallback model if available, otherwise raise
                break

    if last_error and "unavailable" in str(last_error).lower():
        raise RuntimeError(
            f"{provider.upper()} service is temporarily unavailable (high demand). Please retry in a few moments."
        ) from last_error
    raise RuntimeError(f"{provider.upper()} service error: {last_error}") from last_error
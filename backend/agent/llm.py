"""
llm.py — Provider-switchable LLM client for PersonaX.

Supports:
  - groq  : openai SDK → https://api.groq.com/openai/v1
  - gemini: openai SDK → https://generativelanguage.googleapis.com/v1beta/openai/

VISION_ENABLED=false → never send images (Groq free tier has no vision models).
Pydantic validates every step response; repairs once on bad JSON.
429/5xx → exponential backoff via tenacity.
LLM_MIN_INTERVAL_SECONDS → rate-limit guard between calls.
Cache key = provider + model + prompt + temperature (hash).
DEMO_MODE=cached → no network calls, cache-only.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import time
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Type, TypeVar

import diskcache
from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

# ── Load env ────────────────────────────────────────────────────────────────
_root_env = Path(__file__).parent.parent.parent / ".env"
_backend_env = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=_root_env, override=True)
load_dotenv(dotenv_path=_backend_env, override=True)

# ── Config ──────────────────────────────────────────────────────────────────
LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
XAI_API_KEY: str = os.getenv("XAI_API_KEY", "")
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
LLM_MODEL: str = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
VISION_ENABLED: bool = os.getenv("VISION_ENABLED", "false").lower() in ("1", "true", "yes")
LLM_CACHE_ENABLED: bool = os.getenv("LLM_CACHE_ENABLED", "true").lower() in ("1", "true", "yes")
DEMO_MODE: str = os.getenv("DEMO_MODE", "live")          # "live" | "cached"
LLM_MIN_INTERVAL: float = float(os.getenv("LLM_MIN_INTERVAL_SECONDS", "1.0"))
CACHE_DIR_PATH: Path = Path(__file__).parent.parent / "cache" / "llm_responses"

# ── Resolve API key ──────────────────────────────────────────────────────────
def _resolve_api_key() -> str:
    if LLM_PROVIDER == "groq":
        return GROQ_API_KEY
    if LLM_PROVIDER == "gemini":
        return GEMINI_API_KEY
    if LLM_PROVIDER == "xai":
        return XAI_API_KEY
    raise RuntimeError(f"Unknown LLM_PROVIDER '{LLM_PROVIDER}'")

# ── Cache ────────────────────────────────────────────────────────────────────
if LLM_CACHE_ENABLED:
    CACHE_DIR_PATH.mkdir(parents=True, exist_ok=True)
    _cache: Optional[diskcache.Cache] = diskcache.Cache(str(CACHE_DIR_PATH))
else:
    _cache = None

# ── Helpers ──────────────────────────────────────────────────────────────────
def _hash(*parts: str) -> str:
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode()).hexdigest()

def _hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _hash_prompt(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()

def _resize_and_encode(image_path: Path, max_width: int = 1280, quality: int = 80) -> str:
    """Resize and base64-encode an image as a JPEG data URL."""
    try:
        from PIL import Image
    except ImportError:
        raise RuntimeError("Pillow required for vision support.")
    img = Image.open(image_path)
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((max_width, int(img.height * ratio)), Image.Resampling.LANCZOS)
    buf = BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=quality)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/jpeg;base64,{b64}"

# ── Pydantic models ──────────────────────────────────────────────────────────
class StepResponse(BaseModel):
    """Expected JSON from the LLM at each agent step."""
    persona_thought: str
    action: Literal["click", "type", "press", "scroll", "wait", "give_up", "done"]
    target_id: Optional[str] = None
    text: Optional[str] = None
    confusion: int
    friction_note: Optional[str] = None

T = TypeVar("T", bound=BaseModel)

# ── Rate-limit guard ─────────────────────────────────────────────────────────
_last_call_time: float = 0.0

def _rate_limit_wait() -> None:
    global _last_call_time
    elapsed = time.monotonic() - _last_call_time
    if elapsed < LLM_MIN_INTERVAL:
        time.sleep(LLM_MIN_INTERVAL - elapsed)
    _last_call_time = time.monotonic()

# ── OpenAI client factory ────────────────────────────────────────────────────
def _make_client():
    import openai
    key = _resolve_api_key()
    if not key:
        raise RuntimeError(f"No API key set for provider '{LLM_PROVIDER}'.")
    return openai.OpenAI(base_url=LLM_BASE_URL, api_key=key)

# ── Core API call with retry ─────────────────────────────────────────────────
@retry(
    retry=retry_if_exception_type(Exception),
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def _raw_api_call(
    messages: List[Dict[str, Any]],
    temperature: float = 0.3,
) -> str:
    """Call the LLM and return raw content string. Retries on 429/5xx."""
    import openai
    _rate_limit_wait()
    client = _make_client()
    try:
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        return resp.choices[0].message.content
    except openai.RateLimitError as e:
        raise  # tenacity will retry
    except openai.APIStatusError as e:
        if e.status_code >= 500:
            raise  # tenacity will retry
        raise  # 4xx that are not rate limits re-raise immediately

# ── Validate & repair ────────────────────────────────────────────────────────
def _validate_and_parse(raw: str, model_cls: Type[T], messages: List[Dict]) -> T:
    """Parse JSON → Pydantic, repair once on failure."""
    try:
        data = json.loads(raw)
        return model_cls(**data)
    except (json.JSONDecodeError, ValidationError) as first_err:
        # Attempt one repair call
        repair_messages = messages + [
            {"role": "assistant", "content": raw},
            {
                "role": "user",
                "content": (
                    f"Your response was not valid JSON matching the required schema. "
                    f"Error: {first_err}. "
                    f"Return ONLY a valid JSON object matching the schema. No prose."
                ),
            },
        ]
        try:
            repaired_raw = _raw_api_call(repair_messages)
            data = json.loads(repaired_raw)
            return model_cls(**data)
        except Exception as e2:
            raise RuntimeError(
                f"LLM returned invalid JSON twice. "
                f"First error: {first_err}. Second error: {e2}. Raw: {raw[:300]}"
            ) from e2

# ── Public LLM client ────────────────────────────────────────────────────────
class LLMClient:
    """
    Main LLM client.

    Public methods:
      - step(system, user) -> StepResponse     (agent loop step)
      - complete(system, user) -> dict          (generic JSON completion)
    """

    @staticmethod
    def _cache_key(system: str, user: str, temperature: float = 0.3) -> str:
        return _hash(LLM_PROVIDER, LLM_MODEL, system, user, str(temperature))

    @staticmethod
    def _get_cached(key: str) -> Optional[str]:
        if _cache is None:
            return None
        return _cache.get(key)

    @staticmethod
    def _set_cached(key: str, value: str) -> None:
        if _cache is not None:
            _cache.set(key, value)

    def step(
        self,
        system_prompt: str,
        user_prompt: str,
        bypass_cache: bool = False,
        temperature: float = 0.3,
    ) -> StepResponse:
        """Run one agent step. Returns validated StepResponse."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        key = self._cache_key(system_prompt, user_prompt, temperature)
        if not bypass_cache:
            cached = LLMClient._get_cached(key)
            if cached:
                data = json.loads(cached)
                return StepResponse(**data)
        if DEMO_MODE == "cached":
            raise RuntimeError("Cache miss in DEMO_MODE=cached")
        raw = _raw_api_call(messages, temperature)
        result = _validate_and_parse(raw, StepResponse, messages)
        LLMClient._set_cached(key, result.model_dump_json())
        return result

    def complete(
        self,
        system_prompt: str,
        user_prompt: str,
        bypass_cache: bool = False,
        temperature: float = 0.2,
    ) -> dict:
        """Generic JSON completion. Returns parsed dict."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        key = self._cache_key(system_prompt, user_prompt, temperature)
        if not bypass_cache:
            cached = self._get_cached(key)
            if cached:
                return json.loads(cached)
        if DEMO_MODE == "cached":
            raise RuntimeError("Cache miss in DEMO_MODE=cached")
        raw = _raw_api_call(messages, temperature)
        try:
            result = json.loads(raw)
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Invalid JSON from LLM: {e}. Raw: {raw[:300]}")
        self._set_cached(key, json.dumps(result))
        return result

    # Legacy compatibility
    def _call_api(self, messages: List[Dict[str, Any]]) -> str:
        return _raw_api_call(messages)

    @staticmethod
    def _make_cache_key(*parts: str) -> str:
        return _hash(*parts)

    # Legacy instance cache methods removed to prevent overriding static implementations.

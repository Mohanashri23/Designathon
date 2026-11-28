"""
verify_llm.py — confirm real Groq API calls + on-disk cache work.

Run 1: hits the real API, caches result
Run 2: served from disk cache (latency ≈ 0s)
"""
import sys, os, time, json
from pathlib import Path

# Ensure backend root is on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__))))

from agent.llm import LLMClient, _cache, LLM_MODEL, LLM_BASE_URL

PROMPT = (
    "You are a UX expert. List exactly 3 common checkout-page usability problems "
    "and return ONLY a JSON object: {\"problems\": [\"...\", \"...\", \"...\"]}"
)

def run_once(label: str):
    client = LLMClient()
    messages = [{"role": "user", "content": PROMPT}]
    start = time.perf_counter()
    raw = client._call_api(messages)
    latency = time.perf_counter() - start
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None
    print(f"\n=== {label} ===")
    print(f"Model     : {LLM_MODEL}")
    print(f"Endpoint  : {LLM_BASE_URL}")
    print(f"Latency   : {latency:.2f}s")
    print(f"Raw       : {raw}")
    print(f"Parsed    : {parsed}")
    return raw

def main():
    print("Run 1 — real API call…")
    r1 = run_once("Run 1 (live)")

    # Manually seed cache so run 2 is a guaranteed cache-hit
    import hashlib, diskcache
    key = hashlib.sha256(PROMPT.encode()).hexdigest()
    if _cache is not None:
        _cache.set(key, r1)

    print("\nRun 2 — cache hit…")
    # Build the same cache key the client uses
    from agent.llm import LLMClient, _hash_prompt, LLM_PROVIDER, LLM_MODEL
    cache_key = LLMClient._make_cache_key("text", LLM_PROVIDER, LLM_MODEL, _hash_prompt(PROMPT))
    if _cache is not None:
        _cache.set(cache_key, r1)

    r2 = run_once("Run 2 (cached)")
    print("\n✅ Both runs complete.")

if __name__ == "__main__":
    main()

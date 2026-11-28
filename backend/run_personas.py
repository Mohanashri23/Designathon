"""
run_personas.py — CLI entry point for Phase 3 persona agent loop.

Usage:
    python run_personas.py [--url URL] [--persona PERSONA_ID]

Runs all (or one) persona(s) against the demo app and prints a findings report.
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path

# Ensure backend root is on path
sys.path.insert(0, str(Path(__file__).parent))

from db import init_db
from store import save_finding_set
from agent.runner import PersonaRunner, FindingSet

PERSONAS_FILE = Path(__file__).parent / "personas" / "personas.json"
DEFAULT_URL = "http://127.0.0.1:5001/v1"

SEVERITY_ORDER = {"critical": 0, "major": 1, "minor": 2}
SEVERITY_EMOJI = {"critical": "[CRITICAL]", "major": "[MAJOR]  ", "minor": "[minor]  "}


def print_report(fs: FindingSet):
    print()
    print("=" * 70)
    print(f"  PERSONA : {fs.persona_name} ({fs.persona_id})")
    print(f"  URL     : {fs.url}")
    print(f"  LATENCY : {fs.latency_s:.2f}s {'(cache hit)' if fs.from_cache else '(live API)'}")
    print(f"  SHOT    : {fs.screenshot_path}")
    print("=" * 70)

    if fs.error:
        print(f"  ERROR: {fs.error}")
        print(f"  RAW: {fs.raw_llm_response[:300]}")
        return

    sorted_findings = sorted(fs.findings, key=lambda f: SEVERITY_ORDER.get(f.severity, 9))
    for i, f in enumerate(sorted_findings, 1):
        badge = SEVERITY_EMOJI.get(f.severity, f.severity.upper())
        print(f"\n  {i}. {badge} [{f.category.upper()}]")
        print(f"     Problem   : {f.description}")
        if f.element:
            print(f"     Element   : {f.element}")
        if f.suggestion:
            print(f"     Fix       : {f.suggestion}")

    print()
    print(f"  Total findings: {len(sorted_findings)}")
    print("=" * 70)


async def run_one(persona: dict, url: str) -> FindingSet:
    runner = PersonaRunner(persona=persona, url=url)
    return await runner.execute()


async def main(url: str, persona_filter: str | None):
    init_db()
    personas = json.loads(PERSONAS_FILE.read_text(encoding="utf-8"))

    if persona_filter:
        personas = [p for p in personas if p["id"] == persona_filter]
        if not personas:
            print(f"ERROR: No persona with id '{persona_filter}'")
            sys.exit(1)

    print(f"\nPersonaX Agent Loop — running {len(personas)} persona(s) against {url}")
    print(f"Models : see backend/.env")

    all_findings: list[FindingSet] = []
    for persona in personas:
        print(f"\n  -> Running persona: {persona['name']} ...")
        fs = await run_one(persona, url)
        save_finding_set(fs)
        all_findings.append(fs)
        print_report(fs)

    # Summary
    print()
    print("SUMMARY")
    print("-" * 70)
    total = sum(len(fs.findings) for fs in all_findings)
    critical = sum(1 for fs in all_findings for f in fs.findings if f.severity == "critical")
    major = sum(1 for fs in all_findings for f in fs.findings if f.severity == "major")
    minor = sum(1 for fs in all_findings for f in fs.findings if f.severity == "minor")
    print(f"  Personas tested : {len(all_findings)}")
    print(f"  Total findings  : {total}  (critical={critical}, major={major}, minor={minor})")
    print("-" * 70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="PersonaX agent loop")
    parser.add_argument("--url", default=DEFAULT_URL, help="Target URL to test")
    parser.add_argument("--persona", default=None, help="Run only this persona ID")
    args = parser.parse_args()
    asyncio.run(main(args.url, args.persona))

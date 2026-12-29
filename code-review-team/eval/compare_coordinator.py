"""Порівняння графа з координатором: 3 запити x 3 повтори (потрібен Gemini).

uv run python -m eval.compare_coordinator   -> eval/coordinator_comparison.csv, eval/coordinator_runs/*.json
Готові запуски пропускаються, тому після збою команду можна повторити.
"""

import asyncio
import csv
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from run_cli import run_once

HERE = Path(__file__).parent
OUT = HERE / "coordinator_runs"
REQUESTS = ("R1", "R3", "R4")
REPEATS = 3
EXPERTS = {
    "style_expert": "style",
    "bug_expert": "bug",
    "security_expert": "security",
    "style_reviewer": "style",
    "bug_hunter": "bug",
    "security_reviewer": "security",
}


def summarize(request: str, repeat: int, system: str, result: dict) -> dict:
    calls = result["llm_calls"]
    return {
        "id": request,
        "repeat": repeat,
        "system": system,
        "experts": "+".join(sorted({EXPERTS[a] for a in calls if a in EXPERTS})),
        "llm_calls": sum(calls.values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def main(pause: float = 15.0) -> int:
    load_dotenv()
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.coordinator import build_coordinator

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    builders = {"graph": build_workflow, "coordinator": build_coordinator}
    files = {
        r["id"]: r["file"]
        for r in json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    }
    OUT.mkdir(exist_ok=True)
    rows, failed = [], 0
    for repeat in range(1, REPEATS + 1):
        for request in REQUESTS:
            code = (HERE / files[request]).read_text(encoding="utf-8")
            for system, build in builders.items():
                path = OUT / f"{request}_{system}_{repeat}.json"
                if not path.exists():
                    try:
                        result = await run_once(build(model), code)
                    except Exception as error:
                        failed += 1
                        print(f"{path.stem}: {type(error).__name__} {str(error)[:80]}")
                        await asyncio.sleep(pause * 2)
                        continue
                    path.write_text(
                        json.dumps(result, ensure_ascii=False, indent=2, default=str),
                        encoding="utf-8",
                    )
                    await asyncio.sleep(pause)
                result = json.loads(path.read_text(encoding="utf-8"))
                rows.append(summarize(request, repeat, system, result))
                print(rows[-1], flush=True)
    with open(
        HERE / "coordinator_comparison.csv", "w", newline="", encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

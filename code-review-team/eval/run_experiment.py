"""Експеримент: команда агентів проти одного агента на тих самих фрагментах коду (потрібен Gemini).

uv run python -m eval.run_experiment          -> eval/results.csv, eval/blind/*.md, eval/blind_key.json
Без ключа GEMINI_API_KEY нічого не виконує і завершується з кодом 2.
"""

import asyncio
import csv
import json
import os
import random
import sys
from pathlib import Path

from dotenv import load_dotenv

from app.nodes import invalid_lines, merged_findings, render_report
from run_cli import run_once, solo_state

HERE = Path(__file__).parent


def metrics(state: dict, result: dict) -> dict:
    """Детерміновані ознаки якості результату + вартість."""
    findings = merged_findings(state)
    return {
        "findings": len(findings),
        "critical": sum(f.get("severity") == "critical" for f in findings),
        "invalid_lines": len(invalid_lines(findings, state.get("line_count", 0))),
        "dropped": len(state.get("dropped", [])),
        "rounds": state.get("rounds", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def experiment(
    team, solo, requests: list[dict], pause: float = 10.0
) -> tuple[list[dict], dict]:
    rows, reports = [], {}
    for item in requests:
        code = (HERE / item["file"]).read_text(encoding="utf-8")
        for system, agent in (("team", team), ("solo", solo)):
            init = solo_state(code) if system == "solo" else None
            result = await run_once(agent, code, init)
            state = result["state"]
            rows.append({"id": item["id"], "system": system, **metrics(state, result)})
            reports[(item["id"], system)] = render_report(state).split("## Рішення")[
                0
            ]  # без рядка «Рішення»
            (HERE / "runs").mkdir(exist_ok=True)
            (HERE / "runs" / f"{item['id']}_{system}_trace.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2, default=str),
                encoding="utf-8",
            )
            await asyncio.sleep(
                pause
            )  # пауза між запусками: ліміти безкоштовного рівня
    return rows, reports


def blind(reports: dict) -> None:
    """Перемішує звіти для сліпої ручної оцінки: файли A..J, ключ – окремо."""
    keys = list(reports)
    random.Random(2026).shuffle(keys)
    (HERE / "blind").mkdir(exist_ok=True)
    key = {}
    for i, k in enumerate(keys):
        name = chr(ord("A") + i)
        (HERE / "blind" / f"{name}.md").write_text(reports[k], encoding="utf-8")
        key[name] = {"id": k[0], "system": k[1]}
    (HERE / "blind_key.json").write_text(
        json.dumps(key, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def main() -> int:
    load_dotenv()
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print(
            "GEMINI_API_KEY не задано (.env). Експеримент не виконано, даних не записано."
        )
        return 2
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    rows, reports = asyncio.run(
        experiment(build_workflow(model), build_solo_agent(model), requests)
    )
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[*rows[0], "quality_0_2"])
        writer.writeheader()
        writer.writerows(rows)
    blind(reports)
    for row in rows:
        print(row)
    return 0


if __name__ == "__main__":
    sys.exit(main())

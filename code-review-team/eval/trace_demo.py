"""Трасування оркестрації на ПІДМІННІЙ моделі (без Gemini) – для пояснення маршрутів графа.

Сценарій: security_reviewer спершу посилається на неіснуючий рядок (line_check → fix),
lead_reviewer у першому раунді повертає REVISE, у другому – APPROVE.
uv run python -m eval.trace_demo
"""

import asyncio

from app.agent import build_workflow
from run_cli import run_once
from tests.fixtures import (
    BAD_SEC,
    BUGS,
    CODE,
    M_BUG,
    M_LEAD,
    M_SEC,
    M_STYLE,
    SEC,
    STYLE,
    lead,
)
from tests.scripted import ScriptedLlm


def main() -> None:
    script = {
        M_STYLE: [STYLE],
        M_BUG: [BUGS],
        M_SEC: [BAD_SEC, SEC],
        M_LEAD: [lead("REVISE", ["bug_hunter: перевір рядок 6"]), lead()],
    }
    result = asyncio.run(
        run_once(build_workflow(ScriptedLlm(model="scripted", script=script)), CODE)
    )
    print(f"{'author':<18} {'node':<22} route")
    for step in result["trace"]:
        if step["node"] or step["route"]:
            print(f"{step['author']:<18} {step['node']:<22} {step['route'] or '-'}")
    s = result["state"]
    print(f"\nllm_calls: {result['llm_calls']}")
    print(
        f"rounds: {s['rounds']}, stop_reason: {s['stop_reason']}, dropped: {len(s['dropped'])}"
    )


if __name__ == "__main__":
    main()

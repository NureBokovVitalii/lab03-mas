"""Запуск системи з термінала зі збереженням звіту, SARIF і трасування.

uv run python run_cli.py path/to/code.py [--mode team|solo|coordinator]
"""

import argparse
import asyncio
import json
import time
from collections import defaultdict
from pathlib import Path

from google.adk import Workflow
from google.adk.agents.run_config import RunConfig
from google.adk.runners import InMemoryRunner
from google.genai import types

APP_NAME = "code_review_team"
MAX_LLM_CALLS = 20  # запобіжник: граф потребує не більше 12 викликів


async def run_once(agent, request: str, initial_state: dict | None = None) -> dict:
    """Виконує агента або граф один раз і повертає стан, трасування і метрики."""
    runner = InMemoryRunner(agent=agent, app_name=APP_NAME)
    session = await runner.session_service.create_session(
        app_name=APP_NAME, user_id="student", state=initial_state or {}
    )
    trace, calls, tokens = [], defaultdict(int), defaultdict(int)
    answer = ""
    started = time.perf_counter()
    message = types.Content(role="user", parts=[types.Part(text=request)])
    async for event in runner.run_async(
        user_id="student",
        session_id=session.id,
        new_message=message,
        run_config=RunConfig(max_llm_calls=MAX_LLM_CALLS),
    ):
        text = ""
        if event.content and event.content.parts:
            text = "".join(p.text or "" for p in event.content.parts)
        answer = text or answer
        route = event.actions.route if event.actions else None
        # Події вузлів-функцій мають автором сам граф; їх не рахуємо як виклики LLM
        from_model = (
            text
            and event.author != "user"
            and not (isinstance(agent, Workflow) and event.author == agent.name)
        )
        if event.usage_metadata or from_model:
            calls[event.author] += 1
        if event.usage_metadata:
            tokens[event.author] += event.usage_metadata.total_token_count or 0
        node = (event.node_info.path or "") if getattr(event, "node_info", None) else ""
        trace.append(
            {
                "t": round(time.perf_counter() - started, 2),
                "author": event.author,
                "node": node.split("/")[-1],
                "route": route,
                "text": text[:300],
            }
        )
    session = await runner.session_service.get_session(
        app_name=APP_NAME, user_id="student", session_id=session.id
    )
    assert session is not None
    return {
        "state": dict(session.state),
        "trace": trace,
        "answer": answer,
        "llm_calls": dict(calls),
        "tokens": dict(tokens),
        "seconds": round(time.perf_counter() - started, 2),
    }


def solo_state(code: str) -> dict:
    """Базова лінія отримує ту саму нумерацію рядків, що й команда."""
    from app.nodes import number_code

    return {
        "code": code,
        "code_numbered": number_code(code),
        "line_count": len(code.splitlines()),
        "rounds": 1,
        "stop_reason": "single call",
    }


def main() -> None:
    from google.adk.models import Gemini

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent
    from app.coordinator import build_coordinator
    from app.nodes import render_report, to_sarif

    parser = argparse.ArgumentParser()
    parser.add_argument("file", help="файл з кодом Python для рев'ю")
    parser.add_argument(
        "--mode", choices=["team", "solo", "coordinator"], default="team"
    )
    args = parser.parse_args()
    code = Path(args.file).read_text(encoding="utf-8")

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
    agent = {
        "team": build_workflow,
        "solo": build_solo_agent,
        "coordinator": build_coordinator,
    }[args.mode](model)
    init = solo_state(code) if args.mode == "solo" else None
    result = asyncio.run(run_once(agent, code, init))
    out = Path("runs") / time.strftime("%Y%m%d_%H%M%S")
    out.mkdir(parents=True, exist_ok=True)
    if args.mode == "coordinator":
        for step in result["trace"]:
            print(f"{step['t']:>6}s  {step['author']:<20} {step['text'][:90]!r}")
    else:
        state = result["state"]
        report = state.get("report") or render_report(state)
        print(report)
        (out / f"{args.mode}_report.md").write_text(report, encoding="utf-8")
        (out / f"{args.mode}_report.sarif.json").write_text(
            json.dumps(
                to_sarif(state, Path(args.file).name), ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )
    print(
        f"\n[{args.mode}] LLM calls: {result['llm_calls']}, tokens: {sum(result['tokens'].values())}, "
        f"time: {result['seconds']} s"
    )
    (out / f"{args.mode}_trace.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    print(f"saved: {out.as_posix()}")


if __name__ == "__main__":
    main()

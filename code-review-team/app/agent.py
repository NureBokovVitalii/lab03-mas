"""Мультиагентна система «Команда рев'ю коду Python» на графі ADK 2.x."""

import os

from dotenv import load_dotenv
from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import JoinNode
from google.genai import types

from .agents import build_agents
from .nodes import dispatch, gate, intake, line_check, publish, reject

load_dotenv()  # .env читаємо до MODEL, інакше GEMINI_MODEL з .env ігнорується
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")


def build_workflow(model: BaseLlm | str) -> Workflow:
    a = build_agents(model)
    reviews = JoinNode(name="reviews")  # чекає на всі три паралельні гілки
    return Workflow(
        name="code_review_team",
        max_concurrency=3,  # три рецензенти одночасно
        edges=[
            ("START", intake),
            (intake, {"ok": dispatch, "reject": reject}),
            (dispatch, (a["style"], a["bugs"], a["security"])),
            (a["style"], reviews),
            (a["bugs"], reviews),
            (a["security"], reviews),
            (reviews, line_check),
            (line_check, {"ok": a["lead"], "fix": dispatch}),
            (a["lead"], gate),
            (gate, {"revise": dispatch, "publish": publish}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
)

app = App(root_agent=root_agent, name="app")

"""Базова лінія: один агент виконує роботу всієї команди за один виклик (та сама вихідна схема)."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE, LINES_RULE
from .schemas import LeadReview


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You are a whole code review team in one person. Review the Python code below:
1) PEP 8 and readability; 2) logic errors and runtime failures; 3) security vulnerabilities (CWE).
Return one merged review: deduplicated findings with source (style / bug / security),
priority 1-3 and severity, max 12 findings, a 2-4 sentence summary, decision APPROVE.
{LINES_RULE}
Numbered code:
{{code_numbered}}
{LANGUAGE}
""",
        output_schema=LeadReview,
        output_key="lead_review",
    )

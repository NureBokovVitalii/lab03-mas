"""Альтернативна архітектура (просунуто): координатор сам вирішує, кого з експертів залучити."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, focus: str) -> Agent:
        return Agent(
            name=name,
            model=model,
            description=description,
            mode="single_turn",
            # без цього експерт може викликати transfer_to_agent і запустити координатора по колу
            disallow_transfer_to_parent=True,
            disallow_transfer_to_peers=True,
            instruction=f"You are a {focus}. Review the delegated Python code briefly and concretely, "
            f"max 8 bullet points, each with a line number. {LANGUAGE}",
        )

    experts = [
        expert(
            "style_expert",
            "Checks PEP 8 and readability of Python code.",
            "Python style reviewer",
        ),
        expert(
            "bug_expert",
            "Finds logic errors and runtime failures in Python code.",
            "bug hunter",
        ),
        expert(
            "security_expert",
            "Finds vulnerabilities (CWE, OWASP) in Python code.",
            "application security engineer",
        ),
    ]
    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate a code review team: style_expert, bug_expert, security_expert.
For the user's code call only the experts whose competence is needed, pass each of them the code,
then merge their answers into one review ordered by priority. Do not review the code yourself.
Call each expert at most once.
{LANGUAGE}
""",
        sub_agents=experts,
    )

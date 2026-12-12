"""Тести оркестрації графа на підмінній моделі (без мережі і ключа)."""

import asyncio

from app.agent import build_workflow
from app.nodes import MAX_ROUNDS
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


def run(script, code=CODE):
    model = ScriptedLlm(model="scripted", script=script)
    return asyncio.run(run_once(build_workflow(model), code)), model


def test_approved_on_first_round():
    result, model = run(
        {M_STYLE: [STYLE], M_BUG: [BUGS], M_SEC: [SEC], M_LEAD: [lead()]}
    )
    state = result["state"]
    assert state["stop_reason"] == "approved" and state["rounds"] == 1
    assert "| 1 | 5 | critical | security | CWE-89" in state["report"]
    assert sorted(model.calls) == sorted([M_STYLE, M_BUG, M_SEC, M_LEAD])


def test_revise_loop_then_approve():
    result, model = run(
        {
            M_STYLE: [STYLE],
            M_BUG: [BUGS],
            M_SEC: [SEC],
            M_LEAD: [lead("REVISE", ["перевір обробку порожнього результату"]), lead()],
        }
    )
    assert (
        result["state"]["rounds"] == 2 and result["state"]["stop_reason"] == "approved"
    )
    assert model.calls.count(M_BUG) == 2 and model.calls.count(M_LEAD) == 2


def test_loop_is_bounded():
    result, model = run(
        {
            M_STYLE: [STYLE],
            M_BUG: [BUGS],
            M_SEC: [SEC],
            M_LEAD: [lead("REVISE", ["ще"])],
        }
    )
    assert result["state"]["stop_reason"] == "max_rounds"
    assert model.calls.count(M_LEAD) == MAX_ROUNDS


def test_invalid_line_goes_back_to_reviewers_without_lead():
    result, model = run(
        {M_STYLE: [STYLE], M_BUG: [BUGS], M_SEC: [BAD_SEC, SEC], M_LEAD: [lead()]}
    )
    assert model.calls.count(M_SEC) == 2 and model.calls.count(M_LEAD) == 1
    first_lead = model.calls.index(M_LEAD)
    assert model.calls[:first_lead].count(M_SEC) == 2  # повтор до виклику lead_reviewer
    assert result["state"]["stop_reason"] == "approved"


def test_invalid_line_dropped_on_last_round():
    result, model = run(
        {M_STYLE: [STYLE], M_BUG: [BUGS], M_SEC: [BAD_SEC], M_LEAD: [lead()]}
    )
    state = result["state"]
    assert state["sec_review"]["findings"] == [] and len(state["dropped"]) == 1
    assert model.calls.count(M_SEC) == MAX_ROUNDS


def test_bad_input_rejected_without_llm():
    model = ScriptedLlm(model="scripted", script={})
    result = asyncio.run(run_once(build_workflow(model), "def broken(:\n    pass"))
    assert model.calls == []
    assert any("Запит відхилено" in r["text"] for r in result["trace"])

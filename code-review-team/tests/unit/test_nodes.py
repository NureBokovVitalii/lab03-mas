"""Модульні тести детермінованих функцій."""

import json

from app.nodes import (
    invalid_lines,
    number_code,
    render_report,
    strip_fences,
    to_sarif,
    validate_code,
)
from tests.fixtures import CODE, STYLE, lead


def test_number_code():
    assert number_code("a = 1\nb = 2").splitlines() == ["1: a = 1", "2: b = 2"]


def test_validate_code():
    assert validate_code(CODE) is None
    assert "синтаксично" in (validate_code("def f(:\n  pass") or "")
    assert validate_code("x") is not None
    assert "ліміт" in (validate_code("x = 1\n" * 401) or "")


def test_strip_fences():
    assert strip_fences("```python\nx = 1\n```") == "x = 1"


def test_invalid_lines():
    findings = [{"line": 1}, {"line": 7}, {"line": 0}, {"line": 8}, {"line": "3"}]
    assert invalid_lines(findings, 7) == [{"line": 0}, {"line": 8}, {"line": "3"}]


def test_render_report_sorted_by_priority():
    state = {
        "code": CODE,
        "line_count": 7,
        "lead_review": lead(),
        "rounds": 1,
        "stop_reason": "approved",
    }
    report = render_report(state)
    rows = [ln for ln in report.splitlines() if ln.startswith("| ") and ln[2].isdigit()]
    assert rows[0].startswith("| 1 | 5 | critical") and rows[-1].startswith(
        "| 3 | 3 | minor"
    )


def test_report_without_lead_uses_reviews():
    state = {"code": CODE, "line_count": 7, "style_review": STYLE}
    assert "PEP257-D103" in render_report(state)


def test_sarif_structure():
    sarif = to_sarif({"lead_review": lead()}, "find_user.py")
    json.dumps(sarif)
    run = sarif["runs"][0]
    assert sarif["version"] == "2.1.0" and len(run["results"]) == 3
    assert run["results"][0]["level"] == "error"
    assert (
        run["results"][0]["locations"][0]["physicalLocation"]["region"]["startLine"]
        == 5
    )
    assert {r["id"] for r in run["tool"]["driver"]["rules"]} == {
        "CWE-89",
        "BUG-INDEX",
        "PEP257-D103",
    }

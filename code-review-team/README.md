# code-review-team

ЛР 3 «Мультиагентна система на Google ADK 2.x», варіант 1 – рев'ю коду Python:
style_reviewer, bug_hunter, security_reviewer → lead_reviewer; детермінована перевірка –
кожне зауваження має номер рядка, що існує у вхідному коді.

```bash
uv run pytest tests/unit            # 14 тестів з підмінною моделлю, без ключа
agents-cli lint
agents-cli playground               # граф у ADK Playground
uv run python run_cli.py eval/samples/r1_users.py [--mode team|solo|coordinator]
uv run python -m eval.trace_demo    # трасування оркестрації на підмінній моделі
uv run python -m eval.run_experiment
scripts\run_real.cmd                # усі запуски з Gemini (потрібен GEMINI_API_KEY у .env)
```

Структура: `app/schemas.py` (контракти Pydantic), `app/agents.py` (4 LLM-агенти),
`app/nodes.py` (детерміновані вузли, звіт, SARIF), `app/agent.py` (граф Workflow),
`app/baseline.py` (один агент), `app/coordinator.py` (координатор з експертами), `MAS-CARD.md` (паспорт).

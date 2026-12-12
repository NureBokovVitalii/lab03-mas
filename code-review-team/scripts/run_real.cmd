@echo off
rem Запуски ЛР 3 з Gemini (потрібен GEMINI_API_KEY у .env): два трасування і експеримент
cd /d "%~dp0\.."
uv run python run_cli.py eval\samples\r1_users.py --mode team
uv run python run_cli.py eval\samples\r3_stats.py --mode team
uv run python -m eval.run_experiment

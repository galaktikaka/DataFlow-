.DEFAULT_GOAL := help

.PHONY: help lite full down logs backend-check frontend-check compose-check check

help:
	@printf '%s\n' 'make lite            Start API and web status page' 'make full            Start API, web and PostgreSQL' 'make down            Stop both profiles' 'make logs            Follow service logs' 'make check           Run local quality checks'

lite:
	docker compose --profile lite up --build -d

full:
	docker compose --profile full up --build -d

down:
	docker compose --profile lite --profile full down

logs:
	docker compose --profile lite --profile full logs -f

backend-check:
	uv run --extra dev ruff check .
	uv run --extra dev ruff format --check .
	uv run --extra dev mypy src
	uv run --extra dev pytest

frontend-check:
	npm --prefix frontend run check
	npm --prefix frontend test

compose-check:
	docker compose --profile lite config --quiet
	docker compose --profile full config --quiet

check: backend-check frontend-check compose-check

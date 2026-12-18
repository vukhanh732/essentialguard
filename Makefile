V=.venv/bin
.PHONY: setup build migrate run test check e2e demo
setup:
	python3 -m venv .venv
	$(V)/pip install -r api/requirements-dev.lock
	npm --prefix web ci
build:
	npm --prefix web run build
migrate:
	$(V)/alembic -c api/alembic.ini upgrade head
run: migrate build
	$(V)/uvicorn app.main:app --app-dir api --host 127.0.0.1 --port 8000
test: migrate
	$(V)/pytest -q
check:
	$(V)/ruff check api tests
	$(V)/ruff format --check api tests
	npm --prefix web run lint
e2e:
	$(V)/python tests/e2e/run.py
demo:
	docker compose --profile app up --build --wait

.PHONY: dev-setup test-db-up test-db-upgrade test-db-downgrade test-db check dev test-tls

dev-setup:
	python3.12 -m venv backend/.venv
	backend/.venv/bin/python -m pip install -r backend/requirements-dev.lock
	cd frontend && npm ci

test-db-up:
	docker compose up -d --wait db

test-db-upgrade:
	cd backend && .venv/bin/python -m app.db head

test-db-downgrade:
	cd backend && .venv/bin/python -m app.db base

test-db:
	cd backend && .venv/bin/python -m pytest tests/integration

check:
	cd backend && .venv/bin/python -m pytest
	backend/.venv/bin/ruff check backend/app backend/migrations scripts
	backend/.venv/bin/ruff format --check backend/app backend/migrations scripts
	cd frontend && npm run typecheck && npm test && npm run build && npm run lint

dev:
	backend/.venv/bin/python scripts/dev.py

test-tls:
	backend/.venv/bin/python scripts/tls_check.py

.PHONY: test-load test-load-smoke
test-load:
	backend/.venv/bin/python scripts/load.py

test-load-smoke:
	backend/.venv/bin/python scripts/load.py --smoke

.PHONY: serve-built test-e2e
serve-built:
	cd frontend && npm run build
	backend/.venv/bin/python scripts/serve_built.py

test-e2e:
	cd frontend && npm run build
	backend/.venv/bin/python scripts/e2e.py

.PHONY: test-https-cookie
test-https-cookie:
	backend/.venv/bin/python scripts/https_cookie_check.py

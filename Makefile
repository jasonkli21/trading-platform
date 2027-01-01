export MODE ?= demo
export DATABASE_URL ?= postgresql+psycopg://postgres:local@127.0.0.1:55439/research_$(MODE)
API=cd services/api && .venv/bin
WEB=pnpm --dir apps/web
.PHONY: setup migrate demo api test build check worker
setup:
	uv sync --locked --directory services/api
	$(WEB) install --frozen-lockfile
migrate:
	$(API)/alembic upgrade head
demo: migrate
	$(API)/python -m app.cli seed $(STAGE)
api:
	$(API)/uvicorn app.main:app --host 127.0.0.1 --no-proxy-headers --no-access-log
worker:
	$(API)/python -m app.cli worker
test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate pytest
pytest:
	$(API)/pytest -q
schema:
	$(API)/python -m app.cli schema
	$(WEB) generate
build:
	$(WEB) build
check:
	$(API)/ruff check app tests migrations
	$(API)/ruff format --check app tests migrations
	$(API)/mypy app
	$(WEB) lint
	$(MAKE) build
web:
	$(WEB) dev
replay verify watchdog tick:
	$(API)/python -m app.cli $@
smoke:
	$(API)/python -m app.cli smoke $(SOURCE)
reset-demo:
	$(API)/python -m app.cli reset-demo confirm
e2e:
	$(WEB) test
restore:
	bash infra/restore.sh
paper-demo: migrate
	$(API)/python -m app.cli paper-demo $(STEP)
paper-tick paper-worker paper-verify:
	$(API)/python -m app.cli $@
.PHONY: investigation-demo investigation-verify investigation-tick sandbox-demo
investigation-demo: migrate
	$(API)/python -m app.cli investigation-demo $(STEP)
investigation-verify investigation-tick:
	$(API)/python -m app.cli $@
sandbox-demo:
	$(API)/python -m app.cli sandbox-demo confirm

.PHONY: stream-demo stream-worker stream-verify stream-benchmark
stream-demo stream-benchmark:
	@test "$(MODE)" = demo && test "$$HOSTED" != 1 && test -z "$$K_SERVICE" || { echo "Isolated demo only"; exit 1; }
	$(MAKE) migrate
	$(API)/python -m app.cli $@ $(STEP)
stream-worker stream-verify:
	$(API)/python -m app.cli $@

.PHONY: provider-doctor provider-demo provider-verify provider-test provider-examples
provider-doctor provider-examples provider-demo provider-verify:
	@$(API)/python -m app.integrations.cli $(subst provider-,,$@)
provider-test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate provider-pytest
provider-pytest:
	$(API)/pytest -q tests/test_provider*.py

.PHONY: provider-local provider-pytest
provider-local:
	bash infra/providers.sh

.PHONY: history-demo history-sync history-verify history-preview history-confirm history-test history-local history-pytest
history-demo history-sync history-verify history-preview history-confirm:
	@$(API)/python -m app.history.cli $(subst history-,,$@) $(ARGS)
history-local:
	bash infra/history.sh
history-test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate history-pytest
history-pytest:
	$(API)/pytest -q tests/test_history*.py
.PHONY: history-serve
history-serve: build
	bash infra/history.sh serve

.PHONY: strategy-local strategy-serve strategy-demo strategy-verify strategy-test strategy-pytest strategy
strategy-local:
	bash infra/history.sh strategies
strategy-serve: build
	bash infra/history.sh strategies serve
strategy-demo strategy-verify:
	@$(API)/python -m app.strategies.cli $(subst strategy-,,$@) $(ARGS)
strategy:
	@$(API)/python -m app.strategies.cli $(ARGS)
strategy-test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate strategy-pytest
strategy-pytest:
	$(API)/pytest -q tests/test_strateg*.py

.PHONY: analyst-local analyst-serve analyst-demo analyst-tick analyst-verify analyst-eval analyst-test analyst-pytest
SCENARIO ?= weekly
analyst-local:
	bash infra/history.sh analyst weekly recorded
	bash infra/history.sh analyst history
	$(MAKE) analyst-eval
analyst-serve: build
	bash infra/history.sh analyst "$(SCENARIO)" serve
analyst-demo analyst-tick analyst-verify analyst-eval:
	@export PYTHONPATH="$(CURDIR)/infra/offline"; $(API)/python -m app.analysts.cli $(subst analyst-,,$@) $(ARGS)
analyst-test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate analyst-pytest
analyst-pytest:
	$(API)/pytest -q tests/test_analysts*.py

.PHONY: recommendation recommendation-local recommendation-serve recommendation-verify recommendation-test recommendation-pytest
recommendation:
	@export PYTHONPATH="$(CURDIR)/infra/offline"; $(API)/python -m app.recommendations.cli $(or $(STEP),generate)
recommendation-verify:
	@export PYTHONPATH="$(CURDIR)/infra/offline"; $(API)/python -m app.recommendations.cli verify
recommendation-local:
	bash infra/history.sh recommendation correct
	bash infra/history.sh recommendation expired
	bash infra/history.sh recommendation outcomes
	bash infra/history.sh analyst history
recommendation-serve: build
	bash infra/history.sh recommendation "$(SCENARIO)" serve
recommendation-test:
	$(MAKE) MODE=test DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://postgres:local@127.0.0.1:55439/research_test} migrate recommendation-pytest
recommendation-pytest:
	$(API)/pytest -q tests/test_recommendations.py

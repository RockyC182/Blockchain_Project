# TraceLedger developer tasks. Targets are the reproducibility contract:
#   make install && make demo   must work from a clean clone.
PY ?= python3.12
VENV ?= .venv
BIN := $(VENV)/bin

.PHONY: help install dev run demo seed test lint fmt bench verify-cert clean reset

help:
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

install: ## create venv and install pinned dependencies
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -U pip
	$(BIN)/pip install -r requirements.txt
	$(BIN)/pip install -e . --no-deps
	@echo "done - run 'make demo'"

dev: ## start one node with reload
	$(BIN)/uvicorn traceledger.api.app:create_app --factory --reload --port 8001

run: ## start all four nodes (background) + dashboard
	$(BIN)/python scripts/run_network.py --nodes 4

demo: ## seed deterministic data and open the dashboard
	$(BIN)/python scripts/seed_demo_data.py --seed 42
	$(BIN)/python scripts/demo_pharma_coldchain.py

seed: ## reseed demo data only
	$(BIN)/python scripts/seed_demo_data.py --seed 42 --reset

test: ## run the full test suite with coverage
	$(BIN)/pytest

lint: ## ruff + black --check
	$(BIN)/ruff check src tests
	$(BIN)/black --check src tests

fmt: ## autoformat
	$(BIN)/ruff check --fix src tests
	$(BIN)/black src tests

bench: ## PoA vs PoW benchmark -> bench/results/*.csv
	$(BIN)/python -m bench.benchmark_consensus --all --out bench/results

verify-cert: ## verify the exported certificate offline
	$(BIN)/python scripts/verify_certificate.py bench/results/cert.json

clean: ## remove caches and build artefacts (keeps data/)
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	rm -rf .pytest_cache .coverage htmlcov build dist *.egg-info

reset: ## DESTRUCTIVE: delete runtime data and reseed
	@printf "This deletes data/ (keys, chain, docs). Continue? [y/N] " && read ans && [ "$$ans" = "y" ]
	rm -rf data/node* data/keys data/docs
	$(MAKE) demo

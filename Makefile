# Prefer the project venv if it exists, so `make test` works without activating it.
# Falls back to python3 — never bare `python`, which is absent on many macOS setups.
PY := $(shell [ -x .venv/bin/python ] && echo .venv/bin/python || echo python3)

.DEFAULT_GOAL := help
.PHONY: help install install-all test lint fixture clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install:  ## Core + dev deps — enough to run the tests (every dev starts here)
	uv venv --python 3.11 && uv pip install -e ".[dev]" || $(PY) -m pip install -e ".[dev]"

install-all:  ## Every extra: ingest + model + app (slow)
	uv pip install -e ".[ingest,model,app,dev]" || $(PY) -m pip install -e ".[ingest,model,app,dev]"

test:  ## Run the test suite
	$(PY) -m pytest

lint:  ## Lint the package and tests
	$(PY) -m ruff check aqaba_chl tests

fixture:  ## Print a summary of the synthetic fixture
	@$(PY) -c "from aqaba_chl.fixtures import load_fixture; \
	d = load_fixture(); \
	print(dict(d.sizes)); \
	print('null fraction:', round(float(d.chlor_a.isnull().mean()), 3)); \
	print('days with no data:', int((d.n_valid == 0).sum()))"

clean:  ## Remove build and cache artifacts
	rm -rf build dist *.egg-info .pytest_cache .ruff_cache .benchmarks .deepeval
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find . -name '.DS_Store' -not -path './.git/*' -delete

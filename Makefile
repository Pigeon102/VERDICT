# Common commands. Run from the repo root.
# On Windows without make: run the commands after each target by hand.

PY ?= python
export PYTHONPATH := src

.PHONY: help install-dev test check onto-build codegraph clean-build

help:
	@echo "install-dev  - install the package in editable mode with dev deps"
	@echo "test         - run unit tests"
	@echo "onto-build   - compile ontology/entries/*.yaml into ontology/build/"
	@echo "codegraph    - regenerate docs/codegraph.generated.md and docs/codegraph.json"
	@echo "check        - tests + codegraph freshness (run before every commit)"

install-dev:
	$(PY) -m pip install -e ".[dev]"

test:
	$(PY) -m pytest -q

onto-build:
	$(PY) -m verdict.ontology.compiler --ontology ontology --out ontology/build

codegraph:
	$(PY) scripts/gen_codegraph.py

check: test
	$(PY) scripts/gen_codegraph.py --check

clean-build:
	rm -rf ontology/build/*.csv ontology/build/*.json ontology/build/*.lp

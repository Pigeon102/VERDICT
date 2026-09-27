# Common commands. Run from the repo root.
# On Windows without make: run the commands after each target by hand.

PY ?= python
export PYTHONPATH := src

.PHONY: help install-dev test check ci asp-mutation annotator onto-build codegraph clean-build coverage refs ontology-report ontology-graph ontology-browser data roadbuddy prelabel packets selftest smoke-synthetic

help:
	@echo "install-dev  - install the package in editable mode with dev deps"
	@echo "test         - run unit tests"
	@echo "onto-build   - compile ontology/entries/*.yaml into ontology/build/"
	@echo "codegraph    - regenerate docs/codegraph.generated.md and docs/codegraph.json"
	@echo "check        - tests + codegraph freshness (run before every commit)"
	@echo "ci           - the same checks as .github/workflows/ci.yml (needs clingo + OpenCV)"
	@echo "coverage     - detector classes not yet mapped to a QCVN code (Person A)"
	@echo "refs         - download QCVN 41:2024 PDFs into docs/refs/ and extract the text"
	@echo "ontology-report - regenerate docs/ontology_report.md from ontology/ and asp/tests/"
	@echo "--- GPU server (see docs/06_viec_lam_ngay.md) ---"
	@echo "selftest     - week-1 server check (GPU, torch, tests, checkpoint, resume)"
	@echo "data         - download public datasets into data/00_raw/"
	@echo "roadbuddy    - RoadBuddy -> clip folders (RB_VIDEOS=/path: original videos rbv_*, else HF frames rb_*)"
	@echo "prelabel     - detector + supplement candidates on RoadBuddy -> results/prelabel/roadbuddy_v1"
	@echo "packets      - pipeline up to evidence packets on RoadBuddy (input of the MLLM smoke test)"
	@echo "smoke-synthetic - MLLM smoke test on built-in scenes (needs a running vLLM server, MODEL=...)"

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

# Same steps as .github/workflows/ci.yml, for when Actions cannot run (docs/reports/02_ci.md)
ci:
	$(PY) -m pytest -q -rs
	$(PY) -m verdict.ontology.compiler --ontology ontology --out ontology/build
	$(PY) scripts/gen_codegraph.py --check
	$(PY) scripts/ontology_report.py --check
	$(PY) scripts/build_annotator.py --check
	$(PY) scripts/ontology_graph.py --check
	$(PY) scripts/build_ontology_browser.py --check

clean-build:
	rm -rf ontology/build/*.csv ontology/build/*.json ontology/build/*.lp

coverage:
	$(PY) scripts/ontology_class_coverage.py

selftest:
	bash scripts/server_selftest.sh

data:
	$(PY) scripts/download_public_data.py

# RoadBuddy -> clip folders. RB_VIDEOS=/path/to/roadbuddy uses the original videos (rbv_*),
# otherwise the HF frames downloaded by `make data` (rb_*).
RB_VIDEOS ?=
roadbuddy:
	$(PY) scripts/prepare_roadbuddy.py $(if $(RB_VIDEOS),--videos-root $(RB_VIDEOS),)

# Which clip folders under data/01_videos the GPU targets run on.
CLIPS ?= rb*_train_*
SMOKE_CFG = configs/experiments/smoke_roadbuddy.yaml
prelabel:
	$(PY) -m verdict.pipeline.run --clips-dir data/01_videos --glob "$(CLIPS)" --preset prelabel --experiment $(SMOKE_CFG) --prelabel-dir results/prelabel/roadbuddy_v1

packets:
	$(PY) -m verdict.pipeline.run --clips-dir data/01_videos --glob "$(CLIPS)" --preset packets --experiment $(SMOKE_CFG)

MODEL ?= Qwen/Qwen2.5-VL-3B-Instruct
smoke-synthetic:
	$(PY) experiments/x3_mllm/smoke.py --model $(MODEL) --synthetic

annotator:
	$(PY) scripts/build_annotator.py

asp-mutation:
	$(PY) scripts/asp_mutation_check.py

REFS_URL = https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/11
refs:
	curl -fL -o docs/refs/51-bgtvt.pdf $(REFS_URL)/51-bgtvt.pdf
	curl -fL -o docs/refs/51-bgtvt-kem.pdf $(REFS_URL)/51-bgtvt-kem.pdf
	$(PY) scripts/extract_refs.py

ontology-report:
	$(PY) scripts/ontology_report.py

# Needs Graphviz (dot) for the .svg/.png; without it only the .dot sources are written
ontology-graph:
	$(PY) scripts/ontology_graph.py

ontology-browser:
	$(PY) scripts/build_ontology_browser.py

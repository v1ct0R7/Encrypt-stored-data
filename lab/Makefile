# T4-A replication package.  Run the heavy targets as root (sudo): block devices, LUKS and cache dropping need it.
# Complete re-run on a fresh VM:   sudo make pin   ->   sudo make all
SHELL := /bin/bash
PAPER_DIR ?= ../03_FINAL_java4/paper
DEMO_DIR  ?= ../02_DEMO_java2/progress_report
# The heavy targets run as root; give results/ and secrets/ back to the normal user afterwards, so that
# `make analyze-demo` / `make summary` work WITHOUT sudo (analysis writes results/tables).
OWN = if [ -n "$$SUDO_USER" ]; then chown -R "$$SUDO_USER": results secrets 2>/dev/null || true; fi
RUNS_ARGS  = --runs results/runs.csv --storage results/storage.csv --canary results/threat_canary.csv --expected threat/expected.csv

.PHONY: help pin env smoke rehearsal demo perf threats analyze analyze-demo summary paper all test clean-results

help:
	@echo "make pin        Week 0: freeze image tags into digests (commit the result)"
	@echo "make env        record hardware/kernel/crypto speed + effective configuration -> results/env.txt"
	@echo "make smoke      ~1 min end-to-end rehearsal with Docker (PostgreSQL), output in results/smoke - never used by the paper"
	@echo "make rehearsal  same rehearsal WITHOUT Docker/LUKS (PostgreSQL from apt, 3 reps) + analysis -> results/smoke/out"
	@echo "make demo       Week 2: PostgreSQL, small data, 2 repetitions, all configs + threat tests (~1-2 h) - REAL data"
	@echo "make perf       full performance matrix, 120 runs (many hours, resumable)"
	@echo "make threats    canary tests for RQ3 (stolen disk / backups / privileged DBA)"
	@echo "make analyze    statistics, tables and figures -> $(PAPER_DIR)/generated and /figures"
	@echo "make analyze-demo  same, for the Week-2 progress report -> $(DEMO_DIR)"
	@echo "make summary    print the numbers of results/tables as readable text (for the demo)"
	@echo "make paper      compile the paper (needs the IEEEtran class: TeX Live full, or upload to Overleaf)"
	@echo "make all        env + perf + threats + analyze + paper"
	@echo "make test       self-test of the analysis code on SYNTHETIC data (not results!)"

pin:
	scripts/pin_versions.sh

env:
	@rc=0; scripts/collect_env.sh || rc=$$?; $(OWN); exit $$rc

smoke:
	@rc=0; { SMOKE=1 DBMS=pg scripts/run_matrix.sh && SMOKE=1 DBMS=pg scripts/run_threats.sh; } || rc=$$?; $(OWN); exit $$rc

rehearsal:
	T4A_RUNTIME=local T4A_NO_BLOCK=1 SMOKE=1 SMOKE_REPS=3 DBMS=pg ONLY_CONFIGS="none pgcrypto_pgp" scripts/run_matrix.sh
	T4A_RUNTIME=local T4A_NO_BLOCK=1 SMOKE=1 DBMS=pg ONLY_CONFIGS="none pgcrypto_pgp" scripts/run_threats.sh
	python3 analysis/analyze.py --allow-synthetic --runs results/smoke/runs.csv --storage results/smoke/storage.csv \
	  --canary results/smoke/threat_canary.csv --expected threat/expected.csv --paper-dir results/smoke/out

demo:
	@rc=0; { ONLY_SIZES=small MAX_REP=2 DBMS=pg scripts/run_matrix.sh && DBMS=pg scripts/run_threats.sh; } || rc=$$?; $(OWN); exit $$rc

perf:
	@rc=0; scripts/run_matrix.sh || rc=$$?; $(OWN); exit $$rc

threats:
	@rc=0; scripts/run_threats.sh || rc=$$?; $(OWN); exit $$rc

analyze:
	python3 analysis/analyze.py $(RUNS_ARGS) --paper-dir $(PAPER_DIR)

analyze-demo:
	python3 analysis/analyze.py $(RUNS_ARGS) --paper-dir $(DEMO_DIR)

summary:
	python3 analysis/summary.py --tables results/tables

paper:
	cd $(PAPER_DIR) && latexmk -pdf -interaction=nonstopmode main.tex

all: env perf threats analyze paper

test:
	python3 tests/test_parsers.py
	@if python3 -c "import pandas, scipy, matplotlib" 2>/dev/null; then \
	  python3 tests/make_synthetic.py tests/synthetic && \
	  python3 analysis/analyze.py --allow-synthetic --runs tests/synthetic/runs.csv --storage tests/synthetic/storage.csv \
	    --canary tests/synthetic/threat_canary.csv --expected threat/expected.csv --paper-dir tests/synthetic/out; \
	else echo "NOTE: pandas/scipy/matplotlib are not installed: only the parser tests ran (the analysis is run off the VM)."; fi

clean-results:
	@echo "This deletes ALL measurements in results/. Type: make clean-results CONFIRM=yes"
	@[ "$(CONFIRM)" = "yes" ] && rm -rf results/runs.csv results/storage.csv results/threat_canary.csv results/raw results/tables || true

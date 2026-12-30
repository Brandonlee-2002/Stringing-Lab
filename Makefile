PYTHON ?= python3.12
BIN := .venv/bin

.PHONY: setup check import analyze report update auto-on auto-off

setup:
	$(PYTHON) -m venv .venv
	$(BIN)/pip install --quiet --editable '.[dev]'

check:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/pytest --quiet

import:
	$(BIN)/python -m stringing_lab.importer

analyze:
	$(BIN)/python -m stringing_lab.analysis

report:
	$(BIN)/python -m stringing_lab.report
	quarto render report

update:
	@$(BIN)/python -m stringing_lab.update

auto-on:
	@$(BIN)/python -m stringing_lab.auto on

auto-off:
	@$(BIN)/python -m stringing_lab.auto off

PYTHON ?= python3.12
BIN := .venv/bin

.PHONY: setup check import

setup:
	$(PYTHON) -m venv .venv
	$(BIN)/pip install --quiet --editable '.[dev]'

check:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/pytest --quiet

import:
	$(BIN)/python -m stringing_lab.importer

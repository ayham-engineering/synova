# iGEM software requirements: install, run, test and reproduce from a clean clone.
# Needs Python 3.12 or newer. `make reproduce` also needs network access (GitHub).
PYTHON ?= python3
VENV   ?= venv
PORT   ?= 8000
PY     := $(VENV)/bin/python

.PHONY: install run test reproduce

install: $(VENV)/.installed

$(VENV)/.installed: requirements.txt requirements-dev.txt
	$(PYTHON) -m venv $(VENV)
	$(PY) -m pip install -r requirements-dev.txt
	touch $@

# The shell: landing page plus Engine 1, Engine 2 and Strain comparison.
run: install
	$(VENV)/bin/uvicorn shell.app:app --reload --port $(PORT)

# Browser tests skip themselves if Chromium is missing: `$(PY) -m playwright install chromium`.
test: install
	$(PY) -m pytest
	$(PY) -m mypy

# Rebuild strains/data/trivellin_phenotypes.csv from the pinned upstream commit
# (ADR-0007), check it against the committed hash, then run the Engine 1
# date-waste validation check, which is a known, expected failure (xfail).
reproduce: install
	$(PY) -m strains.build_trivellin_table
	git diff --exit-code -- strains/data
	$(PY) -m pytest tests/strains/test_trivellin_table.py -q
	$(PY) -m pytest tests/engine1/test_date_waste_validation.py -rx -q

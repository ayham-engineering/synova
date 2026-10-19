# iGEM software requirements: install, run, test and reproduce from a clean clone.
# Needs Python 3.12 (the version the pins and mypy.ini target). `make reproduce` also needs network access (GitHub).
PYTHON ?= python3.12
VENV   ?= venv
PORT   ?= 8000
PY     := $(VENV)/bin/python

.PHONY: install run test reproduce

install: $(VENV)/.installed

$(VENV)/.installed: requirements.txt requirements-dev.txt
	@command -v $(PYTHON) >/dev/null || { echo "make: $(PYTHON) not found. This project needs Python 3.12: install it, or run 'make install PYTHON=/path/to/python3.12'." >&2; exit 1; }
	@$(PYTHON) -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' || { echo "make: $(PYTHON) is not Python 3.12. Run 'make install PYTHON=/path/to/python3.12'." >&2; exit 1; }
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
# (ADR-0007), check it against the committed hash, then run the retired
# Engine 1's date-waste check (tests/legacy), which is a known, expected
# failure (xfail) kept as the record of why that engine was replaced.
reproduce: install
	$(PY) -m strains.build_trivellin_table
	git diff --exit-code -- strains/data
	$(PY) -m pytest tests/strains/test_trivellin_table.py -q
	$(PY) -m pytest tests/legacy/engine1/test_date_waste_validation.py -rx -q

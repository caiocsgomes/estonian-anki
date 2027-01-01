PYTHON ?= python3
VENV_PYTHON := .venv/bin/python

.PHONY: help setup check build preview-sync sync

help:
	@echo "make setup        Create the environment and install dependencies"
	@echo "make check        Run the tests"
	@echo "make build        Build Anki packages and the browser preview"
	@echo "make preview-sync Preview changes for Anki"
	@echo "make sync         Apply changes to Anki"

setup:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -r requirements.txt

check:
	$(VENV_PYTHON) -m unittest discover -s tests -v

build:
	$(VENV_PYTHON) scripts/build.py

preview-sync:
	$(VENV_PYTHON) scripts/sync.py

sync:
	$(VENV_PYTHON) scripts/sync.py --apply

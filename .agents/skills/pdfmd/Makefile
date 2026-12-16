PREFIX ?= .venv
PY     ?= $(PREFIX)/bin/python

.PHONY: all setup test clean

all: setup

setup:
	uv sync

test:
	$(PY) -m unittest discover -s tests -v

clean:
	rm -rf $(PREFIX) build dist src/*.egg-info
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

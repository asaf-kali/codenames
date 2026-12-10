RUN := "uv run"

# Install

install: install-dev lint

install-all:
    uv sync --all-groups --all-extras

install-dev: install-all
    {{ RUN }} pre-commit install

# Lock

lock:
    uv lock

check-lock:
    uv lock --check

# Lint

format:
    {{ RUN }} ruff format

lint: format
    {{ RUN }} ruff check --fix --unsafe-fixes

check-ruff:
    {{ RUN }} ruff format --check
    {{ RUN }} ruff check

check-mypy:
    {{ RUN }} mypy .

RUN := "uv run"

# Install

install: install-dev lint test

install-all:
    uv sync --all-groups --all-extras

install-dev: install-all install-browsers
    {{ RUN }} pre-commit install

# Browsers for web tests (playwright). Pass --with-deps to also install system libraries (needs sudo).
install-browsers *args:
    {{ RUN }} playwright install {{ args }} chromium

# Lock

lock:
    uv lock

check-lock:
    uv lock --check

# Test

test *args:
    {{ RUN }} pytest {{ args }}

test-fast:
    {{ RUN }} pytest -m "not web"

cover-base *args:
    {{ RUN }} coverage run -m pytest {{ args }}

cover-xml *args: (cover-base args)
    {{ RUN }} coverage xml
    {{ RUN }} coverage report

cover-html *args: (cover-base args)
    {{ RUN }} coverage html
    {{ RUN }} coverage report

cover-fast:
    just cover-html -m "'not web'"

# Packaging

build:
    rm -rf dist
    uv build

upload-test:
    {{ RUN }} twine upload --repository testpypi dist/*

upload:
    {{ RUN }} twine upload dist/*

# Semantic release

semrel:
    @echo "Releasing version..."
    {{ RUN }} semantic-release version

semrel-dev:
    @echo "Releasing dev version..."
    {{ RUN }} semantic-release version --no-commit --no-push
    # Replace "-dev.1" with epoch time in version
    sed -i "s/-dev.1/.dev.$(date +%s)/g" pyproject.toml
    just build

# Lint

format:
    {{ RUN }} ruff format

lint: format
    {{ RUN }} ruff check --fix --unsafe-fixes
    {{ RUN }} pre-commit run --all-files
    just check-pylint

check-ruff:
    {{ RUN }} ruff format --check
    {{ RUN }} ruff check

check-mypy:
    {{ RUN }} mypy .

check-ty:
    {{ RUN }} ty check

check-pylint:
    {{ RUN }} pylint codenames/ --fail-under=10

# Quick and dirty

wip: format
    git add .
    git commit -m "Auto commit." --no-verify

amend: format
    git add .
    git commit --amend --no-edit --no-verify

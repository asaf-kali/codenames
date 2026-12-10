# Codenames

Python library implementing Codenames board game logic (Classic, Duet, Mini).
It is a base for building players (agents); see [codenames-solvers](https://github.com/asaf-kali/codenames-solvers).
Published to PyPI as `codenames`.

## Layout

- `codenames/generic/` - game-agnostic core: board, card, move, player, state, runner. Heavily generic over
  card color `C`, team `T` and state `S` (PEP 695 type parameters).
- `codenames/classic/`, `codenames/duet/`, `codenames/mini/` - game variants built on `generic`.
- `codenames/online/` - Selenium adapter playing on codenames.game (optional `web` extra).
- `codenames/utils/` - vocabulary and helpers.
- `tests/` - pytest suite, mirrors the package layout. `tests/utils/players/` has scripted (dictated) and cheater
  players for driving games in tests.

## Commands

Tooling: [uv](https://docs.astral.sh/uv/) for dependencies, [just](https://github.com/casey/just) for tasks.

- `just install` - install dependencies, pre-commit hooks, lint and test
- `just lint` - format and lint everything (ruff, pre-commit, pylint)
- `just test` / `just test-fast` - run tests (`test-fast` skips `@pytest.mark.web` tests)
- `just check-ruff`, `just check-mypy`, `just check-ty`, `just check-pylint`, `just check-lock` - individual checks
- `just lock` - update `uv.lock` after changing dependencies in `pyproject.toml`

Python 3.13 for development (`.python-version`); the package supports `>=3.12`.

## Lint suppressions

This codebase contains many `# noqa`, `# type: ignore` and `# ty: ignore` comments.
They are NOT a coding standard: they are a baseline (added by [pimp-my-repo](https://github.com/asaf-kali/pimp-my-repo))
so that all new code is inspected with full linting and typing rules (ruff `ALL`, mypy `strict`, ty).

When writing or refactoring code:

- Do not add new suppression comments unless specifically required.
- Do remove existing ones when it's straightforward.
- Parametrize generics (`SpymasterState[C, T]`, or the class's own type parameter) instead of using them bare.
- Mark overriding methods with `@typing.override`, which also satisfies ruff's unused-argument rules (`ARG002`).

## Tests

- Web tests (`@pytest.mark.web`) hit the real codenames.game site and need Chrome. CI runs them on `main` only,
  or on any branch via `gh workflow run pipeline.yml --ref <branch> -f web=true`.

## Commits and releases

- Releases are automated by python-semantic-release with the emoji commit parser, on every push to `main`.
- Commit messages start with an emoji that sets the version bump (see `[tool.semantic_release.commit_parser_options]`
  in `pyproject.toml`), e.g. `✨`/`🔥` minor, `🐛`/`🌴`/`🏗️` patch, `💥` major.
- Dev releases to TestPyPI from a branch are opt-in: `gh workflow run pipeline.yml --ref <branch> -f test-release=true`.

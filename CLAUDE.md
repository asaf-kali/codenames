# Codenames

## Lint suppressions

This codebase contains many `# noqa`, `# type: ignore` and `# ty: ignore` comments.
They are NOT a coding standard: they are a baseline (added by [pimp-my-repo](https://github.com/asaf-kali/pimp-my-repo))
so that all new code is inspected with full linting and typing rules.

When writing or refactoring code:

- Do not add new suppression comments unless specifically required.
- Do remove existing ones when it's straightforward.

## Commands

- `just install` - install dependencies and pre-commit hooks
- `just lint` - format and lint
- `just test` / `just test-fast` - run tests (`test-fast` skips web tests)
- `just check-ruff`, `just check-mypy`, `just check-ty`, `just check-pylint` - individual checks

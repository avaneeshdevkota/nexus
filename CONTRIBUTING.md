# Contributing to Nexus

Thanks for your interest in contributing. Here's everything you need to get started.

## Setup

```bash
git clone https://github.com/avaneeshdevkota/nexus
cd nexus
uv sync
```

## Running tests

```bash
uv run pytest -m "not integration"
```

Integration tests hit real external APIs and require credentials — skip them in CI and run them locally if you have the relevant keys.

## Branching

- `main` — stable, released code. Never commit here directly.
- `dev` — active development, where all PRs merge into.

Branch off `dev` for your work:

```bash
git checkout dev
git checkout -b feat/your-feature
```

Open your PR against `dev`, not `main`.

## Adding a source

Each source lives in `nexus/sources/<name>/` and consists of two files:

- `<name>_config.py` — a `@dataclass` with all config the source needs
- `<name>_source.py` — a class that inherits from `Source` and implements `produce()`

`produce()` should yield one or more `Artifact(content=..., metadata=...)` objects. Content is typically a `list[dict]`.

Look at `nexus/sources/stripe/` or `nexus/sources/postgres/` as reference implementations.

## Adding a step

Steps live in `nexus/steps/` and inherit from `Step`. Implement `transform(artifact) -> Artifact`. Steps should be stateless and never mutate the input artifact — use `artifact.with_content()` and `artifact.with_metadata()`.

## Adding a sink

Sinks live in `nexus/sinks/<name>/` and inherit from `Sink`. Implement `consume(artifact) -> None`.

## Tests

Every source, step, and sink needs tests. Mock external dependencies — no test should require a live API connection. Look at `tests/test_stripe_source.py` or `tests/test_postgres_source.py` for examples.

Coverage must stay above 90%. CI will fail if it drops.

## Commit messages

Use [Conventional Commits](https://www.conventionalcommits.org):

```
feat: add SlackSource
fix: handle empty response in HTTPSource
docs: update README examples
chore: bump dependencies
test: add coverage for FilterRows edge cases
refactor: simplify pagination logic in HTTPSource
```

The format is `<type>: <short description>`. Keep it lowercase, no trailing period.

## Submitting a PR

1. Make sure tests pass: `uv run pytest -m "not integration"`
2. Push your branch and open a PR against `dev`
3. Fill in what the PR does and why
4. A maintainer will review and merge

## Questions

Open an issue if you're unsure about anything before spending time on an implementation.

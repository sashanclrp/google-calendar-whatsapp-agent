# Repository Guidelines

## Project Structure & Module Organization
The project centers on the `app` package, which wires the Wappa bot runtime.
- `app/main.py` bootstraps the `Wappa` instance and registers the `MasterEventHandler`.
- `app/master_event.py` contains the async webhook logic; extend this when new triggers arrive.
- `app/services/`, `app/scores/`, and `app/symphony/` host domain modules; keep subpackages focused and import them through `app/__init__.py`.
- `.docs/plans/` stores planning artifacts—update diagrams or flow notes alongside code.
- `pyproject.toml` and `uv.lock` define dependencies; regenerate the lock via `uv lock` rather than manual edits.

## Build, Test, and Development Commands
Use `uv` for environment management (Python 3.12).
- `uv sync` installs pinned dependencies into the managed virtual environment.
- `uv run python -m app.main` launches the local webhook consumer for smoke checks.
- `uv run python -m pytest` executes the test suite once populated.
- `uv run python -m pip check` validates dependency metadata before release.

## Coding Style & Naming Conventions
- Follow PEP 8: four-space indentation, lowercase `snake_case` modules/functions, `PascalCase` classes.
- Name event handlers with the `*EventHandler` suffix and keep async methods annotated with `async def`.
- Prefer explicit type hints on public functions and dataclasses for structured payloads.
- Keep external integrations in `app/services/` and guard them behind small facades for easier mocking.

## Testing Guidelines
- Store tests under `tests/` mirroring the `app/` layout (e.g., `tests/test_master_event.py`).
- Use `pytest` with `pytest.mark.asyncio` for coroutine handlers; inject stub messengers to avoid network calls.
- Target coverage of every webhook branch before merging; document gaps in the PR if unavoidable.

## Commit & Pull Request Guidelines
- Write commit subjects in imperative mood (`Add master event handler`), limited to 72 characters.
- Group related changes together and include tests or docs updates in the same commit.
- Pull requests should outline context, the implemented change, and validation steps; link issues or planning notes from `.docs/`.
- Request review once CI and local tests pass; attach terminal output or screenshots when altering runtime behavior.

## Security & Configuration Tips
- Never commit secrets; export `WAPPA_API_KEY` and related credentials via `.env` loaded by your shell.
- Rotate tokens regularly and review dependency updates with `uv pip list --outdated` on a monthly cadence.

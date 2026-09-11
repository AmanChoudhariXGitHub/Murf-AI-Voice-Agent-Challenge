# Contributing to VoxPilot

## Development setup

See [README.md](./README.md#running-locally) for prerequisites and setup steps.

## Workflow

1. Fork the repo and create a branch: `git checkout -b feat/your-feature`
2. Make changes — backend and frontend can be worked on independently
3. Run tests before pushing:
   ```bash
   cd backend && uv run pytest -v
   cd frontend && pnpm lint && pnpm exec tsc --noEmit
   ```
4. Open a pull request against `main`

## Backend conventions

- Formatter/linter: `ruff` (configured in `pyproject.toml`)
- Run: `uv run ruff check src/ tests/ && uv run ruff format src/ tests/`
- All agent tools must be `async def` and decorated with `@function_tool`
- New tools need at least one pytest eval case in `tests/test_agent.py`

## Frontend conventions

- TypeScript strict mode — no `any` unless unavoidable
- Components go in `components/app/` (app-level) or `components/livekit/` (LiveKit primitives)
- Hooks go in `hooks/`
- CSS uses Tailwind utility classes + the design tokens in `styles/globals.css`

## Commit style

```
type(scope): short description

Types: feat, fix, refactor, test, docs, chore
Examples:
  feat(agent): add web search tool
  fix(frontend): correct auto-scroll on agent messages
  test(agent): add eval for date tool invocation
```

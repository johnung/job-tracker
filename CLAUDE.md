# Job Tracker

Personal job-application tracker. Portfolio project on GitHub, and my way of learning
production Python backend work.

## Scope
See docs/MVP.md and follow its "Revised order". Only build what's in v1, plus the v1.5
posting analyzer, which comes before the follow-up email and web UI. The rest of v1.5
starts after v1.
Ask before adding anything beyond that.

## Stack
FastAPI, Pydantic, SQLAlchemy 2.0, Alembic, PostgreSQL 16, pytest, Ruff,
Docker Compose, GitHub Actions. Later: APScheduler/cron + AWS SES, deploy to EC2 + RDS.

## How I want to work
- I write the models, routes, queries, and main tests myself. You write config, boilerplate,
  deployment scripts, and repetitive tests (401s, 404s) once I've written the first of
  each kind. You also help with debugging and review my code.
- Explain anything you generate. Map concepts to Rails when it helps
  (SQLAlchemy ≈ ActiveRecord, Alembic ≈ rails db:migrate, pytest ≈ RSpec, Ruff ≈ RuboCop).
- Use plan mode for anything touching more than one file. Show the plan before editing.
- Small commits. No redesigning mid-build. New ideas go on the v2 list in docs/MVP.md.

## Commands
- Run locally: `docker compose up --build`, then http://localhost:8000/health
- Tests: `pytest -v`
- Lint: `ruff check .`

## Data model (MVP)
Tables: users, applications, contacts, events, job_runs.

## Status
- [x] Repo, venv, FastAPI /health endpoint
- [x] First pytest test passing
- [x] Docker Compose (app + Postgres)
- [x] SQLAlchemy models + first Alembic migration
- [x] GitHub Actions CI (ruff + pytest)

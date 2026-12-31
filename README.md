# Job Tracker

[![CI](https://github.com/johnung/job-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/johnung/job-tracker/actions/workflows/ci.yml)

A REST API for tracking my own job applications, built with Python and FastAPI.
It's a working tool for my job search and my hands-on project for production Python backend work.

**Status:** in progress. The core API is done and deployed; see [Roadmap](#roadmap).

**Live demo:** https://16-59-182-14.sslip.io/docs (interactive API docs; routes other than login need an account).

## What it does

- **Login with JWT.** Passwords are hashed with Argon2, and every route except login needs a bearer token.
- **Applications API.** Create, list (with a `?stage=` filter), view, partially update, and delete applications. Deleting one also removes its contacts and events.
- **Contacts API.** Add, edit, and delete the people you've talked to for each application.
- **Events API.** Log calls, emails, interviews and notes on an application's timeline. `stage_change` events are written only by the system: the API refuses to create them (422) or delete them (409).
- **Automatic audit trail.** Creating an application or changing its stage writes a `stage_change` timeline event, so history lives in its own table, not just in a status field.
- **Per-user data.** Every query is scoped to the logged-in user; another user's application returns a 404 (covered by tests).

## Stack

| Layer | Choice | Rails equivalent |
| --- | --- | --- |
| Web framework | FastAPI + Pydantic | Controllers + strong params |
| ORM | SQLAlchemy 2.0 | ActiveRecord |
| Migrations | Alembic | `rails db:migrate` |
| Database | PostgreSQL 16 | PostgreSQL |
| Tests | pytest | RSpec |
| Lint/format | Ruff | RuboCop |
| Local dev | Docker Compose | Docker |
| CI | GitHub Actions | GitLab CI/CD |

## Data model

`users`, `applications`, `contacts`, `events`, `job_runs`.
`applications.stage` is a Postgres enum (wishlist → applied → screen → technical → onsite → offer, plus rejected, ghosted, withdrawn).
Contacts and events are their own tables, not JSON columns, so search and "last activity" stay plain SQL.
Full design: [docs/MVP.md](docs/MVP.md).

## Design decisions

- **Events as an append-only history.** A stage change adds a row instead of only overwriting a column, so "days since last activity" is one `MAX(occurred_on)` query and the timeline comes for free.
- **404, not 403, for another user's records,** so the API doesn't reveal which IDs exist.
- **No task queue for the daily email.** One job, once a day, over a few rows. Celery or RQ would add Redis and a worker for no benefit, so it will be a cron-triggered CLI command. Each run is logged in `job_runs`, which also keeps it from emailing twice in one day.

## Run it locally

```bash
docker compose up --build                         # app + Postgres 16
docker compose exec app alembic upgrade head      # create the tables
docker compose exec app python -m app.cli create-user
```

Then open http://localhost:8000/docs for the interactive API docs.

## Deployment

Runs on AWS: one EC2 instance (Docker Compose: FastAPI + [Caddy](https://caddyserver.com) for automatic HTTPS) and a private RDS PostgreSQL 16 database that only the EC2 instance's security group can reach.
Secrets live in an env file on the server, never in the repo.
`scripts/deploy.sh` pulls, builds, runs migrations *before* restarting the app, and fails if `/health` doesn't respond.
Step-by-step runbook: [docs/DEPLOY.md](docs/DEPLOY.md).

## Tests

```bash
docker compose exec app pytest -v
```

Each test runs inside a transaction that's rolled back afterward, so tests hit a real Postgres database without leaving data behind.
On every push, CI runs Ruff (lint and format), applies the migrations, runs `alembic check` to catch models that drift from the migrations, and runs pytest against a Postgres service container.

## How it's built

I write the models, routes, queries and main tests myself. I use Claude Code for config, boilerplate, review, and repetitive tests once I've written the first of each kind.
The working rules live in [CLAUDE.md](CLAUDE.md): scope is locked to the MVP doc, and multi-file changes start with a plan I approve.
I read every diff before committing; the rule is never to commit code I can't explain.

## Roadmap

**v1**
- [x] FastAPI + Postgres in Docker Compose, Alembic migrations
- [x] GitHub Actions CI (Ruff + Alembic drift check + pytest)
- [x] Login with hashed passwords and JWT
- [x] Applications CRUD, with stage-change events
- [x] Contacts and events routes
- [ ] Search and a "needs follow-up" filter
- [ ] Daily follow-up email for applications with no activity in 10+ days
- [x] Deploy to AWS (EC2 + RDS)

**v1.5: AI features**
- [ ] Posting analyzer: paste a job posting, get validated structured JSON from an LLM
- [ ] MCP server so I can query the tracker from Claude

## License

MIT

# Backend FastAPI PostgreSQL Migration Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Node.js backend with a FastAPI backend backed by PostgreSQL and SQLAlchemy while preserving the existing `/api/v1` API contract.

**Architecture:** Build a new Python backend under `src/backend` with clear routing, service, ORM, and config boundaries. Keep the frontend contract stable and move persistence from SQLite-specific SQL to SQLAlchemy ORM plus PostgreSQL-compatible queries.

**Tech Stack:** Python, FastAPI, SQLAlchemy, PostgreSQL, pytest, Docker Compose

---

## Chunk 1: Backend Skeleton

### Task 1: Create Python backend structure and dependency manifests

**Files:**
- Create: `src/backend/app/__init__.py`
- Create: `src/backend/app/main.py`
- Create: `src/backend/app/core/config.py`
- Create: `src/backend/app/core/security.py`
- Create: `src/backend/app/core/exceptions.py`
- Create: `src/backend/app/db/base.py`
- Create: `src/backend/app/db/session.py`
- Create: `src/backend/app/db/init_db.py`
- Create: `src/backend/app/models/*.py`
- Create: `src/backend/app/schemas/*.py`
- Create: `src/backend/app/services/*.py`
- Create: `src/backend/app/api/*.py`
- Create: `src/backend/requirements.txt`
- Modify: `src/backend/Dockerfile`

- [ ] Step 1: Write a failing smoke test for `GET /api/v1/health`
- [ ] Step 2: Run the smoke test and confirm it fails because FastAPI app does not exist yet
- [ ] Step 3: Add the minimal FastAPI app, config loader, DB session helpers, and health route
- [ ] Step 4: Run the smoke test and confirm it passes

## Chunk 2: Persistence Layer

### Task 2: Add SQLAlchemy models and database bootstrap

**Files:**
- Create: `src/backend/app/models/admin.py`
- Create: `src/backend/app/models/plate.py`
- Create: `src/backend/app/models/record.py`
- Create: `src/backend/app/models/setting.py`
- Create: `src/backend/app/models/__init__.py`
- Modify: `src/backend/app/db/init_db.py`

- [ ] Step 1: Write failing tests for default admin and default settings bootstrap
- [ ] Step 2: Run tests and verify bootstrap behavior is missing
- [ ] Step 3: Implement ORM models, table creation, indexes, and default seed logic
- [ ] Step 4: Re-run tests and confirm bootstrap passes

## Chunk 3: Auth and Middleware Compatibility

### Task 3: Implement JWT auth, login limiter, and auth endpoints

**Files:**
- Create: `src/backend/app/api/auth.py`
- Create: `src/backend/app/services/auth_service.py`
- Create: `src/backend/app/dependencies/auth.py`
- Create: `src/backend/app/middleware/login_limiter.py`
- Create: `src/backend/tests/test_auth.py`

- [ ] Step 1: Write failing tests for login, `/me`, password change, and 401 handling
- [ ] Step 2: Run auth tests and confirm failures are expected
- [ ] Step 3: Implement auth dependencies, token generation, password hashing, and limiter rules
- [ ] Step 4: Re-run auth tests and confirm pass

## Chunk 4: Business APIs

### Task 4: Implement plates endpoints with compatibility formatting

**Files:**
- Create: `src/backend/app/api/plates.py`
- Create: `src/backend/app/services/plates_service.py`
- Create: `src/backend/app/schemas/plates.py`
- Create: `src/backend/tests/test_plates.py`

- [ ] Step 1: Write failing tests for plate CRUD and search
- [ ] Step 2: Run tests and confirm failures
- [ ] Step 3: Implement validation, duplicate checks, pagination, and response mapping
- [ ] Step 4: Re-run tests and confirm pass

### Task 5: Implement records endpoints and fee calculation

**Files:**
- Create: `src/backend/app/api/records.py`
- Create: `src/backend/app/services/records_service.py`
- Create: `src/backend/app/utils/fee.py`
- Create: `src/backend/tests/test_records.py`
- Create: `src/backend/tests/test_fee.py`

- [ ] Step 1: Write failing tests for check-in, exit, listing, export, and fee calculation
- [ ] Step 2: Run tests and confirm failures
- [ ] Step 3: Implement record lifecycle, CSV export, fee logic, and time validation
- [ ] Step 4: Re-run tests and confirm pass

### Task 6: Implement settings and stats endpoints

**Files:**
- Create: `src/backend/app/api/settings.py`
- Create: `src/backend/app/api/stats.py`
- Create: `src/backend/app/services/settings_service.py`
- Create: `src/backend/app/services/stats_service.py`
- Create: `src/backend/tests/test_settings.py`
- Create: `src/backend/tests/test_stats.py`

- [ ] Step 1: Write failing tests for settings and stats behavior
- [ ] Step 2: Run tests and confirm failures
- [ ] Step 3: Implement settings persistence and statistics queries
- [ ] Step 4: Re-run tests and confirm pass

## Chunk 5: Deployment and Verification

### Task 7: Switch compose and env config to PostgreSQL

**Files:**
- Modify: `docker-compose.yml`
- Modify: `.env.example`
- Modify: `src/backend/.env.example`
- Modify: `README.md`

- [ ] Step 1: Write down expected backend runtime env vars and compose topology
- [ ] Step 2: Update compose to include `postgres` and Python backend
- [ ] Step 3: Update env examples and backend docs for PostgreSQL DSN
- [ ] Step 4: Verify healthcheck and service dependency wiring

### Task 8: Final verification

**Files:**
- Modify: `src/backend/tests/conftest.py`
- Modify: `src/backend/tests/*`

- [ ] Step 1: Run focused test suites per module
- [ ] Step 2: Run the full backend test suite
- [ ] Step 3: Record any unmet verification due to missing dependency installation approval

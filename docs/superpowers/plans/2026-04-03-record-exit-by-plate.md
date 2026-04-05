# Record Exit By Plate Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an independent "record exit" flow driven by plate number instead of table row actions.

**Architecture:** Keep the existing records page as the single entry point. Add one backend API that resolves the active in-yard record by plate number, then reuses the existing exit calculation path. Update the frontend dialog to look up the active record by plate number before submitting the exit.

**Tech Stack:** Vue 3, Element Plus, FastAPI, SQLAlchemy, pytest, Vite

---

## Chunk 1: Backend Exit API

### Task 1: Add plate-based exit tests and implementation

**Files:**
- Modify: `src/backend/tests/test_records.py`
- Modify: `src/backend/app/schemas/records.py`
- Modify: `src/backend/app/api/records.py`
- Modify: `src/backend/app/services/records_service.py`

- [ ] Step 1: Write failing tests for successful plate-based exit and missing active record handling
- [ ] Step 2: Run `pytest src/backend/tests/test_records.py -q` and verify the new tests fail for the expected reason
- [ ] Step 3: Add `POST /api/v1/records/exit` and resolve active record by `plateNumber`
- [ ] Step 4: Re-run `pytest src/backend/tests/test_records.py -q` and verify the tests pass

## Chunk 2: Frontend Records Page

### Task 2: Replace row-level exit with toolbar-driven exit dialog

**Files:**
- Modify: `src/frontend/src/views/Records.vue`
- Modify: `src/frontend/src/api/records.js`

- [ ] Step 1: Update the records page to add a toolbar "登记出场" button and remove row-level exit actions
- [ ] Step 2: Rework the exit dialog to accept a plate number and load the active record through `check-in`
- [ ] Step 3: Submit the new exit API and refresh the list after success
- [ ] Step 4: Run `npm run build` in `src/frontend` and verify the page still builds

## Chunk 3: Verification

### Task 3: Verify changed flows

**Files:**
- Modify: `src/backend/tests/test_records.py`
- Modify: `src/frontend/src/views/Records.vue`

- [ ] Step 1: Run focused backend tests for records
- [ ] Step 2: Run the frontend build
- [ ] Step 3: Report any remaining manual verification gaps

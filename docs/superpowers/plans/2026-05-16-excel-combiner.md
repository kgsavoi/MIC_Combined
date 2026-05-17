# Excel Combiner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small Flask app that processes ECC Excel workbooks into a generated workbook containing a `Combined` sheet and optional `Errors` sheet.

**Architecture:** Keep the Excel merge rules in a standalone `processor.py` module with unit tests. Keep persistence in `storage.py`, web routes in `app.py`, and templates/static files separate so the app remains easy to deploy and maintain.

**Tech Stack:** Python, Flask, openpyxl, SQLite, pytest, Docker, Railway volume storage.

---

### Task 1: Excel Processing

**Files:**
- Create: `processor.py`
- Test: `tests/test_processor.py`

- [ ] Write tests for duplicate row collapsing, cross-sheet combining, blank missing classifications, and conflict logging.
- [ ] Run `pytest tests/test_processor.py -v` and verify tests fail because `processor.py` does not exist.
- [ ] Implement `combine_workbook(input_path, output_path)` in `processor.py`.
- [ ] Run `pytest tests/test_processor.py -v` and verify tests pass.

### Task 2: File Metadata Storage

**Files:**
- Create: `storage.py`
- Test: `tests/test_storage.py`

- [ ] Write tests for database initialization, job insertion, job completion, and job listing.
- [ ] Run `pytest tests/test_storage.py -v` and verify tests fail because `storage.py` does not exist.
- [ ] Implement SQLite metadata storage in `storage.py`.
- [ ] Run `pytest tests/test_storage.py -v` and verify tests pass.

### Task 3: Flask Web App

**Files:**
- Create: `app.py`
- Create: `templates/base.html`
- Create: `templates/login.html`
- Create: `templates/index.html`
- Create: `static/styles.css`
- Create: `tests/test_app.py`

- [ ] Write Flask tests for login, protected index, upload processing, and download routes.
- [ ] Run `pytest tests/test_app.py -v` and verify tests fail because `app.py` does not exist.
- [ ] Implement login, logout, index, upload, and download routes.
- [ ] Run `pytest tests/test_app.py -v` and verify tests pass.

### Task 4: Deployment Files

**Files:**
- Create: `requirements.txt`
- Create: `Dockerfile`
- Create: `.dockerignore`
- Create: `.gitignore`
- Create: `README.md`

- [ ] Add runtime and test dependencies.
- [ ] Add Docker image that runs Flask with Gunicorn on `$PORT`.
- [ ] Document local setup and Railway deployment.
- [ ] Run the full test suite with `pytest -v`.

### Task 5: Manual Verification

**Files:**
- Use: `ecc_parts_report_Jan_2026.xlsx`

- [ ] Run the processor against the sample workbook.
- [ ] Open or inspect the generated workbook and confirm it contains `Combined`.
- [ ] Confirm the generated workbook name ends in `_combined.xlsx`.
- [ ] Start the local app and verify login, upload, processing, history, and downloads.

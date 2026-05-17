# Excel Combiner Web App Design

## Goal

Build a small authenticated web app that accepts a monthly ECC parts Excel workbook, produces a new workbook with a `Combined` worksheet, stores both original and generated files, and lets users download past files.

## Tech Stack

- Python Flask for the web app.
- `openpyxl` for reading and writing `.xlsx` files.
- SQLite for job metadata.
- Filesystem storage for uploaded and generated files.
- Docker for Railway deployment.
- Railway persistent volume mounted at `/app/data`.

## Authentication

The app uses one shared login. Username and password come from environment variables:

- `APP_USERNAME`
- `APP_PASSWORD`
- `SECRET_KEY`

The login is intentionally simple because usage is low volume and trusted.

## Workflow

After login, the user sees:

- A file picker that accepts `.xlsx` files.
- A button to upload and run the combine process.
- A status/result message after processing.
- A history table with previous jobs.
- Download links for the original uploaded file and generated combined file.

## Workbook Processing

The input workbook must include these sheets:

- `DE_MILITARY_DUAL_USE`
- `EU_MILITARY_DUAL_USE`
- `US_MILITARY_DUAL_USE`

The generated workbook includes a new sheet named `Combined`. If classification conflicts exist, it also includes an `Errors` sheet.

The `Combined` sheet uses these headers:

- `PART_NUMBER`
- `DESCRIPTION`
- `DE_DUAL_USE`
- `DE_MILITARY`
- `EU_DUAL_USE`
- `EU_MILITARY`
- `US_DUAL_USE`
- `US_MILITARY`
- `DOWNLOAD_DATE`
- `COMMENT`

Each part number that appears on any input sheet gets one row in `Combined`. If a part is missing from one or two sheets, the classification columns for the missing sheets stay blank.

For duplicate part rows within a sheet:

- Distinct descriptions are concatenated into one description value.
- Distinct comments are concatenated into one comment value.
- Distinct download dates are concatenated into one download date value.
- Matching classification values collapse normally.
- Conflicting non-empty values in classification columns are logged to `Errors`.

Conflict columns by sheet:

- `DE_MILITARY_DUAL_USE`: `DE_DUAL_USE`, `DE_MILITARY`
- `EU_MILITARY_DUAL_USE`: `EU_DUAL_USE`, `EU_MILITARY`
- `US_MILITARY_DUAL_USE`: `US_DUAL_USE`, `US_MILITARY`

The `Errors` sheet includes:

- `SHEET`
- `PART_NUMBER`
- `COLUMN`
- `VALUES`
- `SOURCE_ROWS`

## File Naming

If the source file is `ecc_parts_report_Jan_2026.xlsx`, the generated file is `ecc_parts_report_Jan_2026_combined.xlsx`.

## Storage

SQLite stores job metadata only: original filename, stored paths, generated filename, status, error count, and timestamps.

Uploaded files are stored under `/app/data/uploads`. Generated files are stored under `/app/data/outputs`. Locally, the same paths are created relative to `./data` unless `DATA_DIR` is set.

## Deployment

The app ships with a Dockerfile. On Railway:

- Deploy the GitHub repository.
- Attach a persistent volume at `/app/data`.
- Set `APP_USERNAME`, `APP_PASSWORD`, and `SECRET_KEY`.
- The container listens on Railway's `PORT`.

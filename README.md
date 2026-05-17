# ECC Parts Combiner

Small Flask app for combining ECC parts Excel workbooks. It uploads a `.xlsx` workbook, creates a generated workbook with a `Combined` sheet, adds an `Errors` sheet when classification conflicts are found, and keeps prior uploads/results available for download.

## Local Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
APP_USERNAME=admin APP_PASSWORD=password SECRET_KEY=dev-secret .venv/bin/flask --app app run
```

The app stores local files in `./data` by default.

## Login Credentials

The app uses one shared username and password. Change them by setting environment variables:

```bash
APP_USERNAME=their-username APP_PASSWORD='their-password' SECRET_KEY='long-random-secret' .venv/bin/flask --app app run
```

For Railway, update the service variables:

- `APP_USERNAME`
- `APP_PASSWORD`
- `SECRET_KEY`

After changing Railway variables, redeploy or restart the service so the app reads the new values. Use a different `SECRET_KEY` from the local example; it should be a long random value.

## Tests

```bash
.venv/bin/pytest -v
```

## Railway Deployment

1. Push this repository to GitHub.
2. Create a Railway service from the GitHub repository.
3. Add a persistent volume mounted at `/app/data`.
4. Set these Railway environment variables:
   - `APP_USERNAME`
   - `APP_PASSWORD`
   - `SECRET_KEY`
   - `DATA_DIR=/app/data`
5. Deploy. The Dockerfile runs Gunicorn on Railway's `PORT`.

## Workbook Requirements

Input workbooks must include:

- `DE_MILITARY_DUAL_USE`
- `EU_MILITARY_DUAL_USE`
- `US_MILITARY_DUAL_USE`

The output workbook includes a new `Combined` worksheet with:

```text
PART_NUMBER, DESCRIPTION, DE_DUAL_USE, DE_MILITARY, EU_DUAL_USE, EU_MILITARY, US_DUAL_USE, US_MILITARY, DOWNLOAD_DATE, COMMENT
```

If duplicate rows for the same part conflict in a sheet's classification columns, the generated workbook also includes an `Errors` worksheet.

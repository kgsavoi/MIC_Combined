from pathlib import Path


def test_gunicorn_timeout_allows_large_workbook_processing():
    dockerfile = Path("Dockerfile").read_text()

    assert "--timeout ${GUNICORN_TIMEOUT:-180}" in dockerfile

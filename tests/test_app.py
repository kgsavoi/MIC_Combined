from io import BytesIO

from openpyxl import Workbook, load_workbook

from app import create_app, format_us_datetime


def workbook_bytes() -> BytesIO:
    wb = Workbook()
    wb.remove(wb.active)
    sheets = {
        "DE_MILITARY_DUAL_USE": [
            "PART_NUMBER",
            "DESCRIPTION",
            "DE_DUAL_USE",
            "DE_MILITARY",
            "DOWNLOAD_DATE",
            "COMMENT",
        ],
        "EU_MILITARY_DUAL_USE": [
            "PART_NUMBER",
            "DESCRIPTION",
            "EU_DUAL_USE",
            "EU_MILITARY",
            "DOWNLOAD_DATE",
            "COMMENT",
        ],
        "US_MILITARY_DUAL_USE": [
            "PART_NUMBER",
            "DESCRIPTION",
            "US_DUAL_USE",
            "US_MILITARY",
            "DOWNLOAD_DATE",
            "COMMENT",
        ],
    }
    for sheet_name, headers in sheets.items():
        ws = wb.create_sheet(sheet_name)
        ws.append(headers)
    wb["DE_MILITARY_DUAL_USE"].append(
        ["A-1", "Carton", "Non-Relevant", "Non-Relevant", "2026.02.02.", "MIC"]
    )
    wb["US_MILITARY_DUAL_USE"].append(
        ["A-1", "Carton", "EAR99", "Non-Relevant", "2026.02.02.", "MIC"]
    )
    stream = BytesIO()
    wb.save(stream)
    stream.seek(0)
    return stream


def make_app(tmp_path):
    return create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret",
            "APP_USERNAME": "user",
            "APP_PASSWORD": "pass",
            "DATA_DIR": tmp_path,
        }
    )


def login(client):
    return client.post("/login", data={"username": "user", "password": "pass"})


def test_index_requires_login(tmp_path):
    app = make_app(tmp_path)

    response = app.test_client().get("/")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_allows_access_to_index(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()

    response = login(client)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")
    index = client.get("/")
    assert index.status_code == 200
    assert b"Upload Workbook" in index.data
    assert b'id="upload-form"' in index.data
    assert b'id="processing-indicator"' in index.data
    assert b'data-processing-text="Processing..."' in index.data


def test_upload_processes_workbook_and_lists_downloads(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    login(client)

    response = client.post(
        "/upload",
        data={
            "file": (
                workbook_bytes(),
                "ecc_parts_report_Jan_2026.xlsx",
            )
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"ecc_parts_report_Jan_2026.xlsx" in response.data
    assert b"ecc_parts_report_Jan_2026_combined.xlsx" in response.data
    assert b'class="danger compact-action"' in response.data

    output_files = list((tmp_path / "outputs").glob("*_combined.xlsx"))
    assert len(output_files) == 1
    wb = load_workbook(output_files[0], data_only=True)
    assert "Combined" in wb.sheetnames

    combined_download = client.get("/download/1/output")
    assert combined_download.status_code == 200
    assert (
        "ecc_parts_report_Jan_2026_combined.xlsx"
        in combined_download.headers["Content-Disposition"]
    )

    original_download = client.get("/download/1/original")
    assert original_download.status_code == 200
    assert "ecc_parts_report_Jan_2026.xlsx" in original_download.headers["Content-Disposition"]


def test_delete_history_row_removes_job_and_files(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    login(client)
    client.post(
        "/upload",
        data={"file": (workbook_bytes(), "ecc_parts_report_Jan_2026.xlsx")},
        content_type="multipart/form-data",
    )
    assert list((tmp_path / "uploads").glob("*.xlsx"))
    assert list((tmp_path / "outputs").glob("*.xlsx"))

    response = client.post("/jobs/1/delete", follow_redirects=True)

    assert response.status_code == 200
    assert b"Deleted ecc_parts_report_Jan_2026.xlsx." in response.data
    assert b"No files have been processed yet." in response.data
    assert list((tmp_path / "uploads").glob("*.xlsx")) == []
    assert list((tmp_path / "outputs").glob("*.xlsx")) == []
    assert client.get("/download/1/original").status_code == 404


def test_created_date_is_formatted_as_american_datetime_without_seconds():
    assert format_us_datetime("2026-05-17T03:10:42+00:00") == "05/16/2026 11:10 PM"


def test_upload_rejects_non_xlsx_files(tmp_path):
    app = make_app(tmp_path)
    client = app.test_client()
    login(client)

    response = client.post(
        "/upload",
        data={"file": (BytesIO(b"not excel"), "bad.txt")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Please upload a .xlsx file." in response.data

from pathlib import Path

from openpyxl import Workbook, load_workbook

from processor import combine_workbook


SHEETS = {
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


def make_workbook(path: Path, rows_by_sheet: dict[str, list[list[str]]]) -> None:
    wb = Workbook()
    wb.remove(wb.active)
    for sheet_name, headers in SHEETS.items():
        ws = wb.create_sheet(sheet_name)
        ws.append(headers)
        for row in rows_by_sheet.get(sheet_name, []):
            ws.append(row)
    wb.save(path)


def rows_by_part(path: Path) -> dict[str, dict[str, str | None]]:
    wb = load_workbook(path, data_only=True)
    ws = wb["Combined"]
    headers = [cell.value for cell in ws[1]]
    rows = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        values = dict(zip(headers, row))
        rows[values["PART_NUMBER"]] = values
    return rows


def test_combines_parts_from_all_sheets_and_creates_combined_sheet(tmp_path):
    source = tmp_path / "input.xlsx"
    output = tmp_path / "input_combined.xlsx"
    make_workbook(
        source,
        {
            "DE_MILITARY_DUAL_USE": [
                ["A-1", "Carton", "Non-Relevant", "Non-Relevant", "2026.02.02.", "MIC"],
                ["A-1", "Carton Alt", "Non-Relevant", "Non-Relevant", "2026.02.03.", "Review"],
            ],
            "US_MILITARY_DUAL_USE": [
                ["B-2", "Roller", "EAR99", "Non-Relevant", "2026.02.04.", "US"],
                ["A-1", "Carton", "EAR99", "Non-Relevant", "2026.02.02.", "MIC"],
            ],
        },
    )

    result = combine_workbook(source, output)

    wb = load_workbook(output, data_only=True)
    assert wb.sheetnames == [
        "DE_MILITARY_DUAL_USE",
        "EU_MILITARY_DUAL_USE",
        "US_MILITARY_DUAL_USE",
        "Combined",
    ]
    assert "Combined" in wb.sheetnames
    assert "Errors" not in wb.sheetnames
    assert result.row_count == 2
    assert result.error_count == 0

    combined = rows_by_part(output)
    assert combined["A-1"]["DESCRIPTION"] == "Carton; Carton Alt"
    assert combined["A-1"]["DE_DUAL_USE"] == "Non-Relevant"
    assert combined["A-1"]["DE_MILITARY"] == "Non-Relevant"
    assert combined["A-1"]["EU_DUAL_USE"] is None
    assert combined["A-1"]["EU_MILITARY"] is None
    assert combined["A-1"]["US_DUAL_USE"] == "EAR99"
    assert combined["A-1"]["US_MILITARY"] == "Non-Relevant"
    assert combined["A-1"]["DOWNLOAD_DATE"] == "2026.02.02.; 2026.02.03."
    assert combined["A-1"]["COMMENT"] == "MIC; Review"

    assert combined["B-2"]["DE_DUAL_USE"] is None
    assert combined["B-2"]["US_DUAL_USE"] == "EAR99"


def test_logs_classification_conflicts_to_errors_sheet(tmp_path):
    source = tmp_path / "input.xlsx"
    output = tmp_path / "input_combined.xlsx"
    make_workbook(
        source,
        {
            "DE_MILITARY_DUAL_USE": [
                ["A-1", "Carton", "Non-Relevant", "Non-Relevant", "2026.02.02.", "MIC"],
                ["A-1", "Carton", "Relevant", "Non-Relevant", "2026.02.02.", "MIC"],
            ],
            "EU_MILITARY_DUAL_USE": [
                ["A-1", "Carton", "Non-Relevant", "Non-Relevant", "2026.02.02.", "MIC"],
                ["A-1", "Carton", "Non-Relevant", "Military", "2026.02.02.", "MIC"],
            ],
        },
    )

    result = combine_workbook(source, output)

    wb = load_workbook(output, data_only=True)
    assert wb.sheetnames == [
        "DE_MILITARY_DUAL_USE",
        "EU_MILITARY_DUAL_USE",
        "US_MILITARY_DUAL_USE",
        "Combined",
        "Errors",
    ]
    assert "Combined" in wb.sheetnames
    assert "Errors" in wb.sheetnames
    assert result.error_count == 2

    combined = rows_by_part(output)
    assert combined["A-1"]["DE_DUAL_USE"] is None
    assert combined["A-1"]["EU_MILITARY"] is None

    errors = list(wb["Errors"].iter_rows(values_only=True))
    assert errors[0] == ("SHEET", "PART_NUMBER", "COLUMN", "VALUES", "SOURCE_ROWS")
    assert (
        "DE_MILITARY_DUAL_USE",
        "A-1",
        "DE_DUAL_USE",
        "Non-Relevant; Relevant",
        "2; 3",
    ) in errors
    assert (
        "EU_MILITARY_DUAL_USE",
        "A-1",
        "EU_MILITARY",
        "Military; Non-Relevant",
        "2; 3",
    ) in errors


def test_output_preserves_original_sheet_data(tmp_path):
    source = tmp_path / "input.xlsx"
    output = tmp_path / "input_combined.xlsx"
    make_workbook(
        source,
        {
            "DE_MILITARY_DUAL_USE": [
                ["A-1", "Carton", "Non-Relevant", "Non-Relevant", "2026.02.02.", "MIC"],
            ],
        },
    )

    combine_workbook(source, output)

    wb = load_workbook(output, data_only=True)
    assert wb["DE_MILITARY_DUAL_USE"]["A1"].value == "PART_NUMBER"
    assert wb["DE_MILITARY_DUAL_USE"]["A2"].value == "A-1"
    assert wb["DE_MILITARY_DUAL_USE"]["B2"].value == "Carton"


def test_missing_required_sheet_raises_clear_error(tmp_path):
    source = tmp_path / "bad.xlsx"
    output = tmp_path / "bad_combined.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "DE_MILITARY_DUAL_USE"
    ws.append(SHEETS["DE_MILITARY_DUAL_USE"])
    wb.save(source)

    try:
        combine_workbook(source, output)
    except ValueError as exc:
        assert "Missing required sheets" in str(exc)
        assert "EU_MILITARY_DUAL_USE" in str(exc)
        assert "US_MILITARY_DUAL_USE" in str(exc)
    else:
        raise AssertionError("Expected ValueError for missing required sheets")

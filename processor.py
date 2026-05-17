from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook


COMBINED_HEADERS = [
    "PART_NUMBER",
    "DESCRIPTION",
    "DE_DUAL_USE",
    "DE_MILITARY",
    "EU_DUAL_USE",
    "EU_MILITARY",
    "US_DUAL_USE",
    "US_MILITARY",
    "DOWNLOAD_DATE",
    "COMMENT",
]

ERROR_HEADERS = ["SHEET", "PART_NUMBER", "COLUMN", "VALUES", "SOURCE_ROWS"]

SHEET_CONFIG = {
    "DE_MILITARY_DUAL_USE": ("DE_DUAL_USE", "DE_MILITARY"),
    "EU_MILITARY_DUAL_USE": ("EU_DUAL_USE", "EU_MILITARY"),
    "US_MILITARY_DUAL_USE": ("US_DUAL_USE", "US_MILITARY"),
}

COMMON_HEADERS = ("PART_NUMBER", "DESCRIPTION", "DOWNLOAD_DATE", "COMMENT")


@dataclass(frozen=True)
class CombineResult:
    output_path: Path
    row_count: int
    error_count: int


def combine_workbook(input_path: str | Path, output_path: str | Path) -> CombineResult:
    input_path = Path(input_path)
    output_path = Path(output_path)

    source_data = load_workbook(input_path, data_only=True)
    output_workbook = load_workbook(input_path)
    missing_sheets = [name for name in SHEET_CONFIG if name not in source_data.sheetnames]
    if missing_sheets:
        raise ValueError(f"Missing required sheets: {', '.join(missing_sheets)}")

    parts: dict[str, dict[str, list[str] | str | None]] = {}
    errors: list[list[str]] = []

    for sheet_name, classification_columns in SHEET_CONFIG.items():
        ws = source_data[sheet_name]
        header_map = _header_map(ws)
        _require_headers(sheet_name, header_map, (*COMMON_HEADERS, *classification_columns))

        grouped: dict[str, list[dict[str, Any]]] = {}
        for row_number, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            part_number = _clean(row[header_map["PART_NUMBER"]])
            if not part_number:
                continue
            grouped.setdefault(part_number, []).append(
                {
                    "row_number": row_number,
                    "description": _clean(row[header_map["DESCRIPTION"]]),
                    "download_date": _clean(row[header_map["DOWNLOAD_DATE"]]),
                    "comment": _clean(row[header_map["COMMENT"]]),
                    **{
                        column: _clean(row[header_map[column]])
                        for column in classification_columns
                    },
                }
            )

        for part_number, rows in grouped.items():
            part = parts.setdefault(
                part_number,
                {
                    "PART_NUMBER": part_number,
                    "DESCRIPTION": [],
                    "DOWNLOAD_DATE": [],
                    "COMMENT": [],
                    "DE_DUAL_USE": None,
                    "DE_MILITARY": None,
                    "EU_DUAL_USE": None,
                    "EU_MILITARY": None,
                    "US_DUAL_USE": None,
                    "US_MILITARY": None,
                },
            )

            _extend_distinct(part["DESCRIPTION"], (row["description"] for row in rows))
            _extend_distinct(part["DOWNLOAD_DATE"], (row["download_date"] for row in rows))
            _extend_distinct(part["COMMENT"], (row["comment"] for row in rows))

            for column in classification_columns:
                values = _distinct(row[column] for row in rows)
                if len(values) > 1:
                    part[column] = None
                    errors.append(
                        [
                            sheet_name,
                            part_number,
                            column,
                            "; ".join(sorted(values)),
                            "; ".join(str(row["row_number"]) for row in rows),
                        ]
                    )
                elif len(values) == 1:
                    part[column] = values[0]

    _write_output(output_path, output_workbook, parts, errors)
    return CombineResult(output_path=output_path, row_count=len(parts), error_count=len(errors))


def combined_filename(original_filename: str) -> str:
    path = Path(original_filename)
    suffix = path.suffix or ".xlsx"
    return f"{path.stem}_combined{suffix}"


def _write_output(
    output_path: Path,
    wb: Workbook,
    parts: dict[str, dict[str, list[str] | str | None]],
    errors: list[list[str]],
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    for generated_sheet in ("Combined", "Errors"):
        if generated_sheet in wb.sheetnames:
            wb.remove(wb[generated_sheet])

    combined = wb.create_sheet("Combined")
    combined.append(COMBINED_HEADERS)

    for part_number in parts:
        part = parts[part_number]
        combined.append(
            [
                part["PART_NUMBER"],
                _join(part["DESCRIPTION"]),
                part["DE_DUAL_USE"],
                part["DE_MILITARY"],
                part["EU_DUAL_USE"],
                part["EU_MILITARY"],
                part["US_DUAL_USE"],
                part["US_MILITARY"],
                _join(part["DOWNLOAD_DATE"]),
                _join(part["COMMENT"]),
            ]
        )

    if errors:
        error_sheet = wb.create_sheet("Errors")
        error_sheet.append(ERROR_HEADERS)
        for error in errors:
            error_sheet.append(error)

    wb.save(output_path)


def _header_map(ws: Any) -> dict[str, int]:
    headers = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
    return {_clean(value): index for index, value in enumerate(headers) if _clean(value)}


def _require_headers(sheet_name: str, header_map: dict[str, int], headers: tuple[str, ...]) -> None:
    missing = [header for header in headers if header not in header_map]
    if missing:
        raise ValueError(f"{sheet_name} is missing required columns: {', '.join(missing)}")


def _clean(value: object) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return text


def _distinct(values: Any) -> list[str]:
    distinct: list[str] = []
    for value in values:
        if value and value not in distinct:
            distinct.append(value)
    return distinct


def _extend_distinct(target: Any, values: Any) -> None:
    target.extend(value for value in _distinct(values) if value not in target)


def _join(value: list[str] | str | None) -> str | None:
    if isinstance(value, list):
        return "; ".join(value) if value else None
    return value

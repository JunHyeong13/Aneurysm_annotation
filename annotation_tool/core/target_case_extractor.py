from __future__ import annotations

import csv
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


BASE_DIR = Path(__file__).parent.parent
XLSX_PATH = next(BASE_DIR.glob("*.xlsx"))
OUTPUT_PATH = BASE_DIR / "target_cases_extracted.csv"
SHEET_NAME = "Sheet1"

GT_COLUMNS = [
    ("location1_1", "direction1_1"),
    ("location1_2", "direction1_2"),
    ("location1_3", "direction1_3"),
]
AI_COLUMNS = [
    ("location2_1", "direction2_1"),
    ("location2_2", "direction2_2"),
]

NS = {
    "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pkg": "http://schemas.openxmlformats.org/package/2006/relationships",
}


def format_case_id(value: object) -> str:
    return f"JBA_{int(str(value).strip()):04d}"


def normalize_direction(value: object) -> str:
    text = str(value or "").strip().lower()
    if text == "rt":
        return "R-"
    if text == "lt":
        return "L-"
    return ""


def build_vessel_list(row: dict[str, object], pairs: list[tuple[str, str]]) -> str:
    values: list[str] = []
    seen: set[str] = set()
    for location_key, direction_key in pairs:
        location = normalize_location_label(row.get(location_key, ""))
        if not location:
            continue
        value = f"{normalize_direction(row.get(direction_key, ''))}{location}"
        if value not in seen:
            seen.add(value)
            values.append(value)
    return "|".join(values)


def row_to_record(row: dict[str, object]) -> dict[str, str] | None:
    report_vessels = build_vessel_list(row, GT_COLUMNS)
    matched_locations = build_vessel_list(row, AI_COLUMNS)
    if not report_vessels and not matched_locations:
        return None
    return {
        "case_id": format_case_id(row["ID"]),
        "report_vessels": report_vessels,
        "matched_locations": matched_locations,
    }


def normalize_location_label(value: object) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    if text == "AchoA":
        return "AChoA"
    if text == "MCA (M1B)":
        return "MCA(M1B)"
    return text


def extract_records(xlsx_path: Path = XLSX_PATH, sheet_name: str = SHEET_NAME) -> list[dict[str, str]]:
    rows = read_sheet_rows(xlsx_path, sheet_name)
    return [record for row in rows if (record := row_to_record(row)) is not None]


def write_csv(records: list[dict[str, str]], output_path: Path = OUTPUT_PATH) -> None:
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case_id", "report_vessels", "matched_locations"])
        writer.writeheader()
        writer.writerows(records)


def read_sheet_rows(xlsx_path: Path, sheet_name: str) -> list[dict[str, str]]:
    with ZipFile(xlsx_path) as archive:
        shared_strings = _read_shared_strings(archive)
        sheet_path = _resolve_sheet_path(archive, sheet_name)
        root = ET.fromstring(archive.read(sheet_path))

    rows = root.findall(".//main:sheetData/main:row", NS)
    header = _parse_row(rows[0], shared_strings)
    data_rows: list[dict[str, str]] = []
    for row in rows[1:]:
        values = _parse_row(row, shared_strings)
        data_rows.append(
            {
                header[index]: values.get(index, "")
                for index in sorted(header)
                if header[index]
            }
        )
    return data_rows


def _read_shared_strings(archive: ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in archive.namelist():
        return []
    root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    values: list[str] = []
    for item in root.findall("main:si", NS):
        parts = [node.text or "" for node in item.findall(".//main:t", NS)]
        values.append("".join(parts))
    return values


def _resolve_sheet_path(archive: ZipFile, sheet_name: str) -> str:
    workbook = ET.fromstring(archive.read("xl/workbook.xml"))
    rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    target_by_id = {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in rels.findall("pkg:Relationship", NS)
    }
    for sheet in workbook.findall("main:sheets/main:sheet", NS):
        if sheet.attrib.get("name") == sheet_name:
            rel_id = sheet.attrib[f"{{{NS['rel']}}}id"]
            return f"xl/{target_by_id[rel_id].lstrip('/')}"
    raise ValueError(f"Sheet not found: {sheet_name}")


def _parse_row(row: ET.Element, shared_strings: list[str]) -> dict[int, str]:
    values: dict[int, str] = {}
    for cell in row.findall("main:c", NS):
        ref = cell.attrib.get("r", "")
        values[_column_index(ref)] = _cell_value(cell, shared_strings)
    return values


def _column_index(ref: str) -> int:
    letters = "".join(ch for ch in ref if ch.isalpha())
    value = 0
    for letter in letters:
        value = value * 26 + ord(letter.upper()) - ord("A") + 1
    return value


def _cell_value(cell: ET.Element, shared_strings: list[str]) -> str:
    cell_type = cell.attrib.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.findall(".//main:t", NS))

    value = cell.findtext("main:v", default="", namespaces=NS)
    if cell_type == "s" and value:
        return shared_strings[int(value)]
    return value.strip()


def main() -> None:
    records = extract_records()
    write_csv(records)
    print(f"Wrote {len(records)} rows to {OUTPUT_PATH}")


if __name__ == "__main__":
    main()

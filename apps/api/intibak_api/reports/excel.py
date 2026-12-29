"""Commission decision workbook. AI suggestion and commission decision stay separate columns."""

from __future__ import annotations

import re
import zipfile
from io import BytesIO
from typing import Any
from xml.sax.saxutils import escape

from intibak_api.reports.language import ADVISORY_NOTICE, assert_safe_report_text

HEADERS = (
    "Kaynak ders",
    "Hedef ders",
    "AI önerisi",
    "AI gerekçesi",
    "Komisyon kararı",
    "Komisyon gerekçesi",
    "Ham not",
    "Kullanılan tablo",
    "Dönüşmüş not",
)


_XML_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _cell(ref: str, value: str) -> str:
    # Inline strings are never evaluated as formulas.
    safe = escape(_XML_INVALID.sub("", value))
    return f'<c r="{ref}" t="inlineStr"><is><t>{safe}</t></is></c>'


def _col(index: int) -> str:
    return chr(ord("A") + index)


def render_report_xlsx(snapshot: dict[str, Any]) -> bytes:
    demo_mark = snapshot.get("demo_mark")
    rows: list[list[str]] = [[str(demo_mark)]] if demo_mark else []
    rows.append(list(HEADERS))
    sheet_name = "DEMO - Karar tablosu" if demo_mark else "Karar tablosu"
    for row in snapshot["rows"]:
        sources = ", ".join(
            f"{code} {name}"
            for code, name in zip(row["source_codes"], row["source_names"], strict=True)
        )
        rows.append(
            [
                sources,
                f"{row['target_code']} {row['target_name']}",
                str(row["ai_suggestion_label"]),
                str(row["ai_rationale"]),
                str(row["commission_decision_label"]),
                str(row["commission_rationale"] or "—"),
                str(row["raw_grade"]),
                str(row["grade_table_label"]),
                str(row["converted_grade"]),
            ]
        )
    for item in snapshot["exceptions"]:
        rows.append(
            [
                str(item["source_course_code"]),
                str(item["target_course_code"]),
                "İstisna kaydı (AI önerisi değildir)",
                str(item["kind_label"]),
                "Komisyon istisnası",
                str(item["commission_rationale"] or "—"),
                "—",
                "—",
                "—",
            ]
        )
    rows.append([f"{ADVISORY_NOTICE}."])
    sheet_rows = []
    for ridx, values in enumerate(rows, start=1):
        cells = "".join(_cell(f"{_col(cidx)}{ridx}", value) for cidx, value in enumerate(values))
        sheet_rows.append(f'<row r="{ridx}">{cells}</row>')
    sheet = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(sheet_rows)}</sheetData></worksheet>"
    )
    workbook = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{sheet_name}" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" '
        'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )
    rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>'
    )
    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/></Relationships>'
    )
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    payload = buffer.getvalue()
    assert_safe_report_text(sheet)
    return payload

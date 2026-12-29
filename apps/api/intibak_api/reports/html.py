"""Accessible HTML rendering for the decision-support report."""

from __future__ import annotations

from html import escape
from typing import Any

from intibak_api.reports.language import assert_safe_report_text

CSS = """
body { font-family: sans-serif; font-size: 10pt; color: #111; }
h1, h2 { font-size: 13pt; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 16px; font-size: 8pt; }
th, td { border: 1px solid #444; padding: 3px; vertical-align: top; text-align: left; }
caption { text-align: left; font-weight: bold; margin-bottom: 4px; }
.note { margin: 6px 0; }
.demo { font-size: 12pt; font-weight: bold; color: #a00; border: 1px solid #a00; padding: 4px; }
"""


def _e(value: object) -> str:
    return escape("" if value is None else str(value), quote=True)


def render_report_html(snapshot: dict[str, Any]) -> str:
    rows_html = []
    for row in snapshot["rows"]:
        sources = ", ".join(
            f"{code} {name}"
            for code, name in zip(row["source_codes"], row["source_names"], strict=True)
        )
        rows_html.append(
            "<tr>"
            f"<td>{_e(sources)}</td>"
            f"<td>{_e(row['target_code'])} {_e(row['target_name'])}</td>"
            f"<td>{_e(row['ai_suggestion_label'])}</td>"
            f"<td>{_e(row['ai_rationale'])}</td>"
            f"<td>{_e(row['commission_decision_label'])}</td>"
            f"<td>{_e(row['commission_rationale'] or '—')}</td>"
            f"<td>{_e(row['raw_grade'])}</td>"
            f"<td>{_e(row['grade_table_label'])}</td>"
            f"<td>{_e(row['converted_grade'])}</td>"
            "</tr>"
        )
    exception_html = "<p class='note'>Kayıtlı istisna yok.</p>"
    if snapshot["exceptions"]:
        items = "".join(
            "<li>"
            f"{_e(item['kind_label'])}: {_e(item['source_course_code'])} → "
            f"{_e(item['target_course_code'])}. Komisyon gerekçesi: "
            f"{_e(item['commission_rationale'])}"
            "</li>"
            for item in snapshot["exceptions"]
        )
        exception_html = f"<ul>{items}</ul>"
    metric_rows = "".join(
        "<tr>"
        f"<td>{_e(item['name'])}</td>"
        f"<td>{_e(item['synthetic'])}</td>"
        f"<td>{_e(item['real'])}</td>"
        "</tr>"
        for item in snapshot["metrics"]["rows"]
    )
    demo_html = (
        f'<p class="demo">{_e(snapshot["demo_mark"])}</p>' if snapshot.get("demo_mark") else ""
    )
    html = f"""<!DOCTYPE html>
<html lang="tr">
<head><meta charset="utf-8"><title>{_e(snapshot["title"])}</title></head>
<body>
  {demo_html}
  <h1>{_e(snapshot["institution"])}</h1>
  <p class="note">{_e(snapshot["title"])}</p>
  <p class="note">{_e(snapshot["ai_disclaimer"])}</p>
  <p class="note">{_e(snapshot["synthetic_note"])}</p>
  <p>Başvuru ID: {_e(snapshot["application_id"])}</p>
  <p>Başvuru türü: {_e(snapshot["application_type_label"])}</p>
  <p>Kural sürümü: {_e(snapshot["rule_version"])}</p>
  <p>Komisyon durumu: {_e(snapshot["commission_status"])}</p>
  <p class="note">{_e(snapshot["workload_note"])}</p>
  <p class="note">{_e(snapshot["official_file_note"])}</p>
  <h2>Ders eşleşme tablosu</h2>
  <table>
    <caption>AI önerisi ile komisyon kararı ayrı sütunlardadır. Öneri karar değildir.</caption>
    <thead>
      <tr>
        <th scope="col">Kaynak ders</th>
        <th scope="col">Hedef ders</th>
        <th scope="col">AI önerisi</th>
        <th scope="col">AI gerekçesi</th>
        <th scope="col">Komisyon kararı</th>
        <th scope="col">Komisyon gerekçesi</th>
        <th scope="col">Ham not</th>
        <th scope="col">Kullanılan tablo</th>
        <th scope="col">Dönüşmüş not</th>
      </tr>
    </thead>
    <tbody>
      {"".join(rows_html)}
    </tbody>
  </table>
  <h2>İstisna, birleştirme ve çoklu hedef</h2>
  {exception_html}
  <h2>{_e(snapshot["metrics"]["title"])}</h2>
  <p class="note">{_e(snapshot["metrics"]["note"])}</p>
  <table>
    <caption>Ölçülmeyen metrikler ölçülecek olarak kalır.</caption>
    <thead>
      <tr>
        <th scope="col">Metrik</th>
        <th scope="col">Sentetik durum</th>
        <th scope="col">Gerçek ölçüm</th>
      </tr>
    </thead>
    <tbody>
      {metric_rows}
    </tbody>
  </table>
  <p class="note">{_e(snapshot["metrics"]["second_pass"])}</p>
</body>
</html>
"""
    assert_safe_report_text(html)
    if "AI önerisi" not in html or "Komisyon kararı" not in html:
        raise ValueError("report must keep AI suggestion and commission decision labels")
    return html

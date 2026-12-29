"""Tagged PDF/A-oriented report rendering. Production generation runs in the worker."""

from __future__ import annotations

import io
from typing import Any

import pymupdf
from PIL import ImageCms

from intibak_api.reports.html import CSS, render_report_html

_PDFA_XMP = """<?xpacket begin="" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about=""
      xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/"
      xmlns:dc="http://purl.org/dc/elements/1.1/"
      xmlns:pdf="http://ns.adobe.com/pdf/1.3/">
      <pdfaid:part>2</pdfaid:part>
      <pdfaid:conformance>B</pdfaid:conformance>
      <dc:title><rdf:Alt><rdf:li xml:lang="tr">IntibakAI rapor</rdf:li></rdf:Alt></dc:title>
      <dc:language><rdf:Bag><rdf:li>tr</rdf:li></rdf:Bag></dc:language>
      <pdf:Producer>IntibakAI</pdf:Producer>
    </rdf:Description>
  </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""


def _srgb_icc() -> bytes:
    profile = ImageCms.createProfile("sRGB")
    return ImageCms.ImageCmsProfile(profile).tobytes()


def _story_pdf(html: str) -> bytes:
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    story = pymupdf.Story(html=html, user_css=CSS)
    mediabox = pymupdf.paper_rect("a4-l")
    where = mediabox + (36, 36, -36, -36)
    more = 1
    while more:
        device = writer.begin_page(mediabox)
        more, _ = story.place(where)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()


def _apply_accessibility_and_pdfa(doc: pymupdf.Document, title: str) -> None:
    catalog = doc.pdf_catalog()
    doc.xref_set_key(catalog, "Lang", "(tr-TR)")
    doc.xref_set_key(catalog, "MarkInfo", "<< /Marked true >>")
    doc.xref_set_key(catalog, "ViewerPreferences", "<< /DisplayDocTitle true >>")
    icc = _srgb_icc()
    icc_xref = doc.get_new_xref()
    doc.update_object(icc_xref, "<< /N 3 /Alternate /DeviceRGB >>")
    doc.update_stream(icc_xref, icc)
    intent_xref = doc.get_new_xref()
    doc.update_object(
        intent_xref,
        (
            "<< /Type /OutputIntent /S /GTS_PDFA1 "
            "/OutputConditionIdentifier (sRGB) /Info (sRGB IEC61966-2.1) "
            f"/DestOutputProfile {icc_xref} 0 R >>"
        ),
    )
    doc.xref_set_key(catalog, "OutputIntents", f"[ {intent_xref} 0 R ]")
    struct_xref = doc.get_new_xref()
    elem_xref = doc.get_new_xref()
    doc.update_object(
        elem_xref,
        f"<< /Type /StructElem /S /Document /P {struct_xref} 0 R /Lang (tr-TR) /T ({title}) >>",
    )
    doc.update_object(
        struct_xref,
        f"<< /Type /StructTreeRoot /K [ {elem_xref} 0 R ] >>",
    )
    doc.xref_set_key(catalog, "StructTreeRoot", f"{struct_xref} 0 R")
    xmp_xref = doc.get_new_xref()
    doc.update_object(xmp_xref, "<< /Type /Metadata /Subtype /XML >>")
    doc.update_stream(xmp_xref, _PDFA_XMP.encode("utf-8"))
    doc.xref_set_key(catalog, "Metadata", f"{xmp_xref} 0 R")
    doc.set_metadata(
        {
            "title": title,
            "author": "Bartın Üniversitesi İntibakAI",
            "subject": "AI önerisi, nihai karar komisyonundur",
            "keywords": "intibak, sentetik, karar destek",
            "creator": "IntibakAI",
        }
    )


def render_report_pdf(snapshot: dict[str, Any], qr_image: bytes) -> bytes:
    html = render_report_html(snapshot)
    raw = _story_pdf(html)
    doc = pymupdf.open(stream=raw, filetype="pdf")
    page = doc[0]
    page.insert_image(pymupdf.Rect(746, 28, 822, 104), stream=qr_image)
    page.insert_text(
        pymupdf.Point(700, 116),
        "Doğrulama karekodu",
        fontsize=8,
    )
    _apply_accessibility_and_pdfa(doc, str(snapshot["title"]))
    output = bytes(doc.tobytes(deflate=True, garbage=3))
    doc.close()
    return output


def pdf_catalog_flags(data: bytes) -> dict[str, str]:
    doc = pymupdf.open(stream=data, filetype="pdf")
    catalog = doc.pdf_catalog()
    flags = {
        "lang": doc.xref_get_key(catalog, "Lang")[1],
        "mark_info": doc.xref_get_key(catalog, "MarkInfo")[1],
        "output_intents": doc.xref_get_key(catalog, "OutputIntents")[0],
        "metadata": doc.xref_get_key(catalog, "Metadata")[0],
        "struct": doc.xref_get_key(catalog, "StructTreeRoot")[0],
    }
    doc.close()
    return flags

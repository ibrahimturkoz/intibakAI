from intibak_api.rag.chunking import CHUNKER_VERSION, SyllabusMeta, chunk_syllabus, count_tokens

META = SyllabusMeta("doc1", "baru", "bilgisayar", 2024, "tr", "BIL101", "Programlamaya Giriş")

SAMPLE = """Dersin Amacı
Öğrencilere temel programlama kavramlarını kazandırmak.

Öğrenme Çıktıları
- Değişken ve veri tiplerini kullanır.
- Döngü ve koşul yapılarını uygular.
- Fonksiyon yazar.

Haftalık Konular
1. Hafta: Giriş ve algoritma
2. Hafta: Değişkenler
Veri tipleri ve operatörler
Hafta 3: Döngüler

Değerlendirme
Vize %40, Final %60
"""


def test_sections_weeks_and_metadata() -> None:
    chunks = chunk_syllabus(SAMPLE, META)
    sections = [c.section for c in chunks]
    assert sections.count("week") == 3
    assert "outcome" in sections and "objective" in sections and "assessment" in sections
    week2 = next(c for c in chunks if c.week == 2)
    assert "Veri tipleri" in week2.text
    assert week2.text.startswith("BIL101 - Programlamaya Giriş | Hafta 2")
    p = week2.payload
    assert p["institution_id"] == "baru" and p["year"] == 2024 and p["lang"] == "tr"
    assert p["chunker_version"] == CHUNKER_VERSION


def test_deterministic_hash_and_indexes() -> None:
    a = chunk_syllabus(SAMPLE, META)
    b = chunk_syllabus(SAMPLE, META)
    assert [c.content_hash for c in a] == [c.content_hash for c in b]
    assert [c.index for c in a] == list(range(len(a)))


def test_long_section_respects_token_budget_with_overlap() -> None:
    paragraphs = "\n".join(f"Cümle numara {i} " + "kelime " * 30 for i in range(30))
    text = "Dersin İçeriği\n" + paragraphs
    chunks = chunk_syllabus(text, META, max_tokens=120, overlap_ratio=0.3)
    assert len(chunks) > 3
    assert all(count_tokens(c.text) <= 160 for c in chunks)


def test_empty_text_returns_no_chunks() -> None:
    assert chunk_syllabus("  \n ", META) == []

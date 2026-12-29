"""Deterministic policy. Thresholds come from the versioned YAML table."""

from __future__ import annotations

from intibak_api.agents.grade import band_from_coeff, convert_grade
from intibak_api.agents.rules import RuleTable
from intibak_api.agents.schemas import (
    CourseRecord,
    GradeConversion,
    MatcherOutput,
    ParsedCase,
    PolicyItem,
    PolicyOutput,
)


def _index(courses: list[CourseRecord]) -> dict[str, CourseRecord]:
    return {course.code: course for course in courses}


def _combined_grade(sources: list[CourseRecord], rules: RuleTable) -> GradeConversion:
    conversions = [
        convert_grade(
            course.grade_raw or course.grade_letter,
            rules,
            grade_coeff=course.grade_coeff,
            grade_hundred=course.grade_hundred,
        )
        for course in sources
    ]
    raw = "+".join(course.grade_raw or course.grade_letter or "?" for course in sources)
    hundreds = [item.converted_hundred for item in conversions]
    coeffs = [item.converted_coeff for item in conversions]
    if any(value is None for value in hundreds) or any(value is None for value in coeffs):
        return GradeConversion(
            raw=raw,
            table="none",
            converted_letter=None,
            converted_hundred=None,
            converted_coeff=None,
        )
    if len(conversions) == 1:
        return conversions[0].model_copy(update={"raw": raw})
    known_hundreds = [value for value in hundreds if value is not None]
    known_coeffs = [value for value in coeffs if value is not None]
    average = round(sum(known_hundreds) / len(known_hundreds), 2)
    if all(item.table == "source_hundred" for item in conversions):
        converted = convert_grade(raw, rules, grade_hundred=average)
        return converted
    # Keep 4-point grades on the 4-point scale: re-reading the YOK 100-scale
    # value through the university table would turn CC (2.00) into DC.
    mean_coeff = round(sum(known_coeffs) / len(known_coeffs), 2)
    band = band_from_coeff(rules.grade_table_ug, mean_coeff)
    return GradeConversion(
        raw=raw,
        table=conversions[0].table,
        converted_letter=band.letter if band else None,
        converted_hundred=average,
        converted_coeff=mean_coeff,
    )


def _missing_turkish(sources: list[CourseRecord]) -> bool:
    for course in sources:
        language = course.content.language.casefold()
        if language not in {"tr", "tur", "turkish"} and not course.content.approved_turkish:
            return True
    return False


def apply_policy(parsed: ParsedCase, matches: MatcherOutput, rules: RuleTable) -> PolicyOutput:
    sources = _index(parsed.source_courses)
    targets = _index(parsed.target_courses)
    maps = {(tuple(item.source_codes), item.target_code): item for item in parsed.requested_maps}
    source_targets: dict[str, set[str]] = {}
    for mapping in parsed.requested_maps:
        for code in mapping.source_codes:
            source_targets.setdefault(code, set()).add(mapping.target_code)

    items: list[PolicyItem] = []
    suggested_ects = 0.0
    for match in matches.matches:
        mapping = maps[(tuple(match.source_codes), match.target_code)]
        source_rows = [sources[code] for code in match.source_codes]
        target = targets[match.target_code]
        grade = _combined_grade(source_rows, rules)
        flags: list[str] = []
        reasons: list[str] = []
        rule_ids: list[str] = []
        disposition: str = "muaf_onerisi"

        if parsed.rule_5_8_context:
            disposition = "komisyona_birak"
            flags.append("needs_human")
            reasons.append("md. 5/8 yazili komisyon yorumu yok; komisyona birakilir.")
            rule_ids.append("R-APP-08")

        if _missing_turkish(source_rows):
            disposition = "komisyona_birak"
            flags.extend(["eksik_evrak", "elle_kontrol"])
            reasons.append(
                "Onayli Turkce icerik yok; eksik evrak isaretlendi, "
                "on inceleme surdu, karar komisyonda."
            )
            rule_ids.append("R-APP-11")

        if match.ambiguous:
            disposition = "komisyona_birak"
            flags.append("belirsiz_esleme")
            reasons.append("Belirsiz eslemede karar yok; komisyona birakilir.")
            rule_ids.append("R-EVAL-05")

        if len(match.source_codes) > rules.defaults.max_merged_source_courses:
            if mapping.commission_merge_rationale:
                flags.append("birlestirme_komisyon")
                reasons.append("Ikiden fazla kaynak komisyon gerekcesiyle birlestirildi.")
            else:
                disposition = "komisyona_birak"
                flags.append("birlestirme_gerekce_yok")
                reasons.append("Varsayilan en fazla iki kaynak; gerekcesiz fazla birlestirme yok.")
            rule_ids.append("R-EVAL-07")

        multi = any(len(source_targets[code]) > 1 for code in match.source_codes)
        if multi and not rules.defaults.one_source_maps_to_many_targets:
            if mapping.commission_multi_target_rationale:
                flags.append("coklu_hedef_komisyon")
                reasons.append("Bir kaynak birden fazla hedefe komisyon gerekcesiyle aday.")
            else:
                disposition = "ret_onerisi" if disposition == "muaf_onerisi" else disposition
                flags.append("coklu_hedef_red")
                reasons.append("Gerekcesiz coklu sayim reddedilir.")
            rule_ids.append("R-EVAL-08")

        ects_sum = sum(course.ects or 0 for course in source_rows)
        if target.ects is not None and (target.ects - ects_sum) > rules.defaults.max_ects_deficit:
            if disposition == "muaf_onerisi":
                disposition = "ret_onerisi"
            flags.append("akts_farki")
            reasons.append("AKTS farki yururlukteki tavanin uzerinde; oneri olarak isaretlendi.")
            rule_ids.append("R-EVAL-05")

        if (
            match.signals.combined is not None
            and match.signals.combined < rules.defaults.ambiguous_score_low
            and not match.ambiguous
        ):
            if disposition == "muaf_onerisi":
                disposition = "ret_onerisi"
            flags.append("icerik_esik_alti")
            reasons.append("Uc sinyal birlikte icerik esiginin altinda; nihai hukum degil.")
            rule_ids.append("R-EVAL-05")

        coeff = grade.converted_coeff
        if coeff is None:
            if disposition == "muaf_onerisi":
                disposition = "komisyona_birak"
            flags.append("not_belirsiz")
            reasons.append("Not okunamadi veya donusturulemedi; komisyona birakilir.")
            rule_ids.append("R-EVAL-06")
        elif coeff < rules.defaults.min_grade_coeff_ug:
            if disposition == "muaf_onerisi":
                disposition = "ret_onerisi"
            flags.append("not_yetersiz")
            reasons.append("Asgari not oneri hesabinda karsilanmadi.")
            rule_ids.append("R-EVAL-06")

        if disposition == "muaf_onerisi":
            suggested_ects += target.ects or 0

        items.append(
            PolicyItem(
                source_codes=match.source_codes,
                target_code=match.target_code,
                disposition=disposition,  # type: ignore[arg-type]
                suggested_letter=grade.converted_letter,
                flags=flags,
                reasons=reasons or ["Kural tablosundaki varsayilanlarla oneri hesaplandi."],
                rule_ids=sorted(set(rule_ids)),
                grade=grade,
                ects_sum=ects_sum,
            )
        )

    ratio = round(suggested_ects / parsed.target_program_ects, 4)
    cap_exceeded = ratio > rules.defaults.max_exempt_ects_ratio
    if cap_exceeded:
        for item in items:
            item.flags.append("akts_tavan_asimi")
            item.flags.append("istisna_adayi")
            item.reasons.append("%50 AKTS tavan asimi; komisyon/YK istisnasi kayda gecer.")
            item.rule_ids = sorted(set([*item.rule_ids, "R-EVAL-04"]))
            item.cap_ratio = ratio
            if item.disposition == "muaf_onerisi":
                item.disposition = "komisyona_birak"

    return PolicyOutput(
        items=items,
        exempt_ects_ratio=ratio,
        cap_exceeded=cap_exceeded,
        exception_candidate=cap_exceeded,
        rule_version=rules.version,
    )

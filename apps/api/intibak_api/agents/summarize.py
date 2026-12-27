"""Summary agent: recommendation only, commission decision pending."""

from __future__ import annotations

from intibak_api.agents.schemas import (
    MatcherOutput,
    ParsedCase,
    PolicyOutput,
    Recommendation,
    RecommendationItem,
)


def summarize(
    parsed: ParsedCase,
    matches: MatcherOutput,
    policy: PolicyOutput,
    *,
    model_name: str,
) -> Recommendation:
    match_index = {(tuple(item.source_codes), item.target_code): item for item in matches.matches}
    items: list[RecommendationItem] = []
    flags: list[str] = []
    for policy_item in policy.items:
        match = match_index[(tuple(policy_item.source_codes), policy_item.target_code)]
        flags.extend(policy_item.flags)
        items.append(
            RecommendationItem(
                source_codes=policy_item.source_codes,
                target_code=policy_item.target_code,
                disposition=policy_item.disposition,
                rationale=" ".join([match.rationale, *policy_item.reasons]),
                sources=match.sources,
                signals=match.signals,
                flags=policy_item.flags,
                grade=policy_item.grade,
                rule_ids=policy_item.rule_ids,
            )
        )
    if parsed.injection_flags:
        flags.append("prompt_injection_ignored")
    if parsed.closed_faculty_package:
        flags.append("kapali_paket_alinmadi")
    summary = (
        f"{parsed.application_type} basvurusu icin {len(items)} oneri uretildi. "
        "Cikti oneridir; komisyon karari bekleniyor. AI nihai karar yazmaz."
    )
    return Recommendation(
        case_id=parsed.case_id,
        application_type=parsed.application_type,
        rule_version=policy.rule_version,
        model_name=model_name,
        items=items,
        flags=sorted(set(flags)),
        summary=summary,
    )

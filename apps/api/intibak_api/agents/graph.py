"""LangGraph flow: Parser -> Matcher -> Policy -> Summary."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from intibak_api.agents.grounding import assert_grounded
from intibak_api.agents.guard import ModelGuard
from intibak_api.agents.match import match_case
from intibak_api.agents.parse import parse_case
from intibak_api.agents.policy import apply_policy
from intibak_api.agents.prompts import load_prompt, wrap_untrusted
from intibak_api.agents.rules import RuleTable, load_rule_table
from intibak_api.agents.schemas import (
    MatcherOutput,
    ParsedCase,
    PolicyOutput,
    Recommendation,
)
from intibak_api.agents.summarize import summarize
from intibak_api.agents.trace import mask_trace
from intibak_api.agents.validate import validate_with_retry
from intibak_api.config import Settings, get_settings
from intibak_api.llm.base import LLMProvider
from intibak_api.llm.factory import create_llm_provider


class AgentState(TypedDict, total=False):
    payload: dict[str, Any]
    parsed: dict[str, Any]
    matches: dict[str, Any]
    policy: dict[str, Any]
    result: dict[str, Any]
    trace: dict[str, Any]


def _parser_node(state: AgentState) -> AgentState:
    parsed = parse_case(state["payload"])
    return {"parsed": parsed.model_dump()}


def build_graph(
    settings: Settings | None = None,
    rules: RuleTable | None = None,
    llm: LLMProvider | None = None,
) -> Any:
    resolved = settings or get_settings()
    table = rules or load_rule_table(settings=resolved)
    provider = llm or create_llm_provider(resolved)
    guard = ModelGuard(resolved)
    attempts = resolved.llm_max_retries

    def matcher_node(state: AgentState) -> AgentState:
        parsed = ParsedCase.model_validate(state["parsed"])
        prompt = wrap_untrusted(load_prompt("matcher"), parsed.model_dump_json())
        if resolved.llm_provider != "mock":
            guard.complete(provider, prompt, cost=0.0)

        def produce(_attempt: int) -> MatcherOutput:
            return match_case(parsed, table)

        matched = validate_with_retry(produce, MatcherOutput, max_attempts=attempts)
        assert_grounded(parsed, matched)
        return {"matches": matched.model_dump()}

    def policy_node(state: AgentState) -> AgentState:
        parsed = ParsedCase.model_validate(state["parsed"])
        matched = MatcherOutput.model_validate(state["matches"])
        policy = apply_policy(parsed, matched, table)
        return {"policy": policy.model_dump()}

    def summary_node(state: AgentState) -> AgentState:
        parsed = ParsedCase.model_validate(state["parsed"])
        matched = MatcherOutput.model_validate(state["matches"])
        policy = PolicyOutput.model_validate(state["policy"])
        prompt = wrap_untrusted(load_prompt("summary"), policy.model_dump_json())
        if resolved.llm_provider != "mock":
            guard.complete(provider, prompt, cost=0.0)
        recommendation = summarize(
            parsed,
            matched,
            policy,
            model_name=guard.model_for("standard"),
        )
        trace = mask_trace(
            {
                "input": state["payload"],
                "output": recommendation.model_dump(),
                "prompt_version": recommendation.prompt_version,
                "rule_version": recommendation.rule_version,
                "model_name": recommendation.model_name,
            }
        )
        return {"result": recommendation.model_dump(), "trace": trace}

    graph = StateGraph(AgentState)
    graph.add_node("parser", _parser_node)
    graph.add_node("matcher", matcher_node)
    graph.add_node("policy", policy_node)
    graph.add_node("summary", summary_node)
    graph.add_edge(START, "parser")
    graph.add_edge("parser", "matcher")
    graph.add_edge("matcher", "policy")
    graph.add_edge("policy", "summary")
    graph.add_edge("summary", END)
    return graph.compile()


def recommend(
    payload: dict[str, Any],
    *,
    settings: Settings | None = None,
    rules: RuleTable | None = None,
    llm: LLMProvider | None = None,
) -> Recommendation:
    app = build_graph(settings=settings, rules=rules, llm=llm)
    state = app.invoke({"payload": payload})
    return Recommendation.model_validate(state["result"])

"""Default-flow application scope for the recommendation engine.

md. 6: course exemption, DGS and horizontal transfer. Graduate (lisansustu)
is excluded until md. 5 is clarified. AI never writes a final decision.
"""

from __future__ import annotations

from typing import Literal

ApplicationType = Literal["muafiyet", "dgs", "yatay_gecis"]

DEFAULT_APPLICATION_TYPES: frozenset[str] = frozenset({"muafiyet", "dgs", "yatay_gecis"})
UNDERGRADUATE_DEGREE_LEVELS: frozenset[str] = frozenset(
    {"associate", "bachelor", "onlisans", "lisans"}
)
GRADUATE_DEGREE_LEVELS: frozenset[str] = frozenset(
    {"master", "phd", "graduate", "yuksek_lisans", "doktora", "lisansustu"}
)


class OutOfDefaultFlowError(ValueError):
    """Raised when a case is outside the Faz 06 default recommendation flow."""


def normalize_application_type(value: str) -> str:
    return value.strip().casefold().replace("-", "_").replace(" ", "_")


def normalize_degree_level(value: str | None) -> str:
    if value is None:
        return "bachelor"
    return value.strip().casefold().replace("-", "_").replace(" ", "_")


def assert_default_flow(
    application_type: str,
    *,
    degree_level: str | None = "bachelor",
) -> ApplicationType:
    """Accept only undergraduate exemption, DGS and yatay gecis cases."""
    kind = normalize_application_type(application_type)
    level = normalize_degree_level(degree_level)

    if kind in {"lisansustu", "graduate", "yuksek_lisans", "doktora"}:
        raise OutOfDefaultFlowError(
            "lisansustu is outside the default recommendation flow until md. 5 is clarified"
        )
    if kind == "muafiyet":
        accepted: ApplicationType = "muafiyet"
    elif kind == "dgs":
        accepted = "dgs"
    elif kind == "yatay_gecis":
        accepted = "yatay_gecis"
    else:
        raise OutOfDefaultFlowError(
            f"unsupported application_type for default flow: {application_type}"
        )
    if level in GRADUATE_DEGREE_LEVELS or level not in UNDERGRADUATE_DEGREE_LEVELS:
        raise OutOfDefaultFlowError(
            f"degree_level {degree_level!r} is outside the undergraduate default flow"
        )
    return accepted


def is_default_flow(application_type: str, *, degree_level: str | None = "bachelor") -> bool:
    try:
        assert_default_flow(application_type, degree_level=degree_level)
    except OutOfDefaultFlowError:
        return False
    return True

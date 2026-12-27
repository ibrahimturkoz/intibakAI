"""Multi-agent recommendation engine. Suggestions only; commission decides."""

from intibak_api.agents.graph import recommend
from intibak_api.agents.scope import assert_default_flow

__all__ = ["assert_default_flow", "recommend"]

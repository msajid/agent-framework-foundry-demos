# Tool governance — Agent Governance Toolkit policy enforcement.
#
# Loads policy.yaml into an AGT PolicyEngine and exposes a `@governed` decorator that
# enforces the policy before a tool runs. Kept separate from main.py so the governance
# layer is reusable and the agent wiring stays focused on the agent.

import functools
import inspect
from pathlib import Path

from agentmesh.governance import PolicyDecision, PolicyEngine

POLICY_PATH = str(Path(__file__).with_name("policy.yaml"))

# One deterministic policy engine, shared by every tool. "deny_overrides" means any
# matching deny wins regardless of priority.
ENGINE = PolicyEngine(conflict_strategy="deny_overrides")
ENGINE.load_yaml_file(POLICY_PATH)


def evaluate(tool_name: str, **args) -> PolicyDecision:
    """Ask the policy engine whether this tool call is permitted."""
    return ENGINE.evaluate("*", {"action": {"type": tool_name}, "args": args})


def governed(fn):
    """Enforce the governance policy before a tool runs.

    Derives the policy "action" from the wrapped function's name and uses the call's
    arguments as policy context — no per-tool boilerplate. If the policy denies or gates
    the call, return the block message instead of running the tool; otherwise run it.

    Stack ``@tool`` *above* ``@governed`` so the framework still sees the original
    signature (preserved via ``functools.wraps`` + ``__signature__``) when building the
    tool's JSON schema.
    """
    sig = inspect.signature(fn)

    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        # Map positional + keyword args to names so the policy sees them either way.
        bound = sig.bind_partial(*args, **kwargs)
        decision = evaluate(fn.__name__, **bound.arguments)
        if decision.action in ("deny", "require_approval"):
            return (
                f"⛔ Governance blocked '{fn.__name__}' "
                f"[rule: {decision.matched_rule}]: {decision.reason}"
            )
        return await fn(*args, **kwargs)

    wrapper.__signature__ = sig  # ensure @tool reads the real parameter schema
    return wrapper

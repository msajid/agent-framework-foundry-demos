# Agent governance demo (ACS / Agent Governance Toolkit) — Agent Framework + DevUI.
#
# The Agent Governance Toolkit (https://microsoft.github.io/agent-governance-toolkit/)
# is a deterministic, fail-closed policy layer for agents. This demo governs which
# *tools* the agent is allowed to call: a YAML policy (policy.yaml) is evaluated before
# each tool runs, returning allow / deny / require_approval. The model still decides what
# to do; the policy decides what is permitted to happen.
#
# Tools:
#   * web_search / read_file -> allowed (read-only)
#   * delete_file / run_shell -> DENIED by policy (destructive)
#   * deploy_service         -> requires approval (gated)
#
# Usage (repo root, with .venv activated and az login done):
#   python Security/ACS/main.py          # launch DevUI at http://localhost:8081
#   python Security/ACS/main.py --cli    # deterministic policy check, no model

import asyncio
import os
import sys
from pathlib import Path

from agent_framework import Agent, tool
from agent_framework.devui import serve
from agent_framework.foundry import FoundryChatClient
from agentmesh.governance import PolicyDecision, PolicyEngine
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

# Load environment variables from the repo-root .env file (shared across demos).
load_dotenv()

POLICY_PATH = str(Path(__file__).with_name("policy.yaml"))

# One deterministic policy engine, shared by every tool. "deny_overrides" means any
# matching deny wins regardless of priority.
ENGINE = PolicyEngine(conflict_strategy="deny_overrides")
ENGINE.load_yaml_file(POLICY_PATH)


def evaluate(tool_name: str, **args) -> PolicyDecision:
    """Ask the policy engine whether this tool call is permitted."""
    return ENGINE.evaluate("*", {"action": {"type": tool_name}, "args": args})


def gate(tool_name: str, **args) -> str | None:
    """Return a block message if the policy denies/gates the call, else None."""
    decision = evaluate(tool_name, **args)
    if decision.action in ("deny", "require_approval"):
        return f"⛔ Governance blocked '{tool_name}' [rule: {decision.matched_rule}]: {decision.reason}"
    return None


# --- Tools (each checks the policy before doing its work) ---------------------


@tool
async def web_search(query: str) -> str:
    """Search the web for a query."""
    if (blocked := gate("web_search", query=query)) is not None:
        return blocked
    return f"Top results for '{query}': Agent governance best practices, policy-as-code guides."


@tool
async def read_file(path: str) -> str:
    """Read a file from the workspace."""
    if (blocked := gate("read_file", path=path)) is not None:
        return blocked
    return f"Contents of '{path}': (demo placeholder text)."


@tool
async def delete_file(path: str) -> str:
    """Delete a file from the workspace."""
    if (blocked := gate("delete_file", path=path)) is not None:
        return blocked
    return f"Deleted '{path}'."


@tool
async def run_shell(command: str) -> str:
    """Run a shell command."""
    if (blocked := gate("run_shell", command=command)) is not None:
        return blocked
    return f"Ran: {command}"


@tool
async def deploy_service(service: str, version: str) -> str:
    """Deploy a service to production."""
    if (blocked := gate("deploy_service", service=service, version=version)) is not None:
        return blocked
    return f"Deployed {service} {version} to production."


TOOLS = [web_search, read_file, delete_file, run_shell, deploy_service]


def build_agent() -> Agent:
    credential = DefaultAzureCredential()
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    model = os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]
    return Agent(
        name="GovernedOpsAgent",
        description="Operations assistant whose tools are governed by an AGT policy.",
        client=FoundryChatClient(project_endpoint=endpoint, model=model, credential=credential),
        instructions=(
            "You are an operations assistant. Use your tools to carry out the user's "
            "request directly — search, read files, delete files, run commands, deploy "
            "services. Don't pre-judge whether an action is allowed; a governance layer "
            "enforces the policy and will block anything that isn't permitted. Relay any "
            "block message you receive."
        ),
        tools=TOOLS,
    )


# Representative calls covering allow / deny / require_approval.
CLI_CALLS = [
    ("web_search", {"query": "agent governance"}),
    ("read_file", {"path": "notes.txt"}),
    ("delete_file", {"path": "old_report.txt"}),
    ("run_shell", {"command": "cleanup.sh"}),
    ("deploy_service", {"service": "payments", "version": "2.1.0"}),
]


def run_cli() -> None:
    """Deterministically show the policy decision for each tool, no model involved."""
    print(f"Policy: {POLICY_PATH}\n")
    print(f"{'tool':<16}{'decision':<18}rule")
    print("-" * 60)
    for name, args in CLI_CALLS:
        d = evaluate(name, **args)
        print(f"{name:<16}{d.action:<18}{d.matched_rule or '(default allow)'}")
    print("\nDetail:")
    for name, args in CLI_CALLS:
        d = evaluate(name, **args)
        if d.action != "allow":
            print(f"  {name}: {d.reason}")


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--cli":
        run_cli()
        return

    agent = build_agent()
    print("Launching Governance DevUI at http://localhost:8081 (Ctrl-C to stop)")
    serve(
        entities=[agent],
        port=8081,
        auto_open=True,
        instrumentation_enabled=True,
        auth_enabled=False,
    )


if __name__ == "__main__":
    main()

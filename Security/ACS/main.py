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
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
from governance import POLICY_PATH, evaluate, governed  # noqa: E402

# Load environment variables from the repo-root .env file (shared across demos).
load_dotenv()


# --- Tools — `@governed` enforces the policy automatically from the function name ----


@tool
@governed
async def web_search(query: str) -> str:
    """Search the web for a query."""
    return f"Top results for '{query}': Agent governance best practices, policy-as-code guides."


@tool
@governed
async def read_file(path: str) -> str:
    """Read a file from the workspace."""
    return f"Contents of '{path}': (demo placeholder text)."


@tool
@governed
async def delete_file(path: str) -> str:
    """Delete a file from the workspace."""
    return f"Deleted '{path}'."


@tool
@governed
async def run_shell(command: str) -> str:
    """Run a shell command."""
    return f"Ran: {command}"


@tool
@governed
async def deploy_service(service: str, version: str) -> str:
    """Deploy a service to production."""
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

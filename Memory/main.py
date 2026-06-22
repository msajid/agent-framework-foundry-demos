# Foundry managed memory demo — Microsoft Agent Framework + DevUI.
#
# Wires Azure AI Foundry's *managed* memory store into an agent via
# ``FoundryMemoryProvider`` (a ContextProvider) and serves it in DevUI. Before each run
# the provider searches the memory store and injects relevant memories into context;
# after each run it stores the conversation back. Memory lives in Foundry (scoped by
# FOUNDRY_MEMORY_SCOPE), not in DevUI's chat history.
#
# Try it: tell the agent some facts in one conversation, then start a NEW conversation
# in DevUI and ask it to recall them — the answer comes from Foundry managed memory.
#
# Usage (repo root, with .venv activated and az login done):
#   python Memory/main.py     # launch DevUI at http://localhost:8080

import os

from agent_framework import Agent
from agent_framework.devui import serve
from agent_framework.foundry import FoundryChatClient, FoundryMemoryProvider
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential
from dotenv import load_dotenv

# Load environment variables from the repo-root .env file (shared across demos).
load_dotenv()


def _require(var: str) -> str:
    if not (value := os.environ.get(var)):
        raise SystemExit(f"Missing required environment variable: {var} (set it in .env)")
    return value


def build_agent() -> Agent:
    endpoint = _require("FOUNDRY_PROJECT_ENDPOINT")
    store = os.environ.get("FOUNDRY_MEMORY_STORE_NAME", "my-memory-store")
    scope = os.environ.get("FOUNDRY_MEMORY_SCOPE", "demo-user")
    print(f"Memory store '{store}', scope '{scope}'")

    # Foundry managed-memory provider. Constructed (not entered) here; its async
    # AIProjectClient initializes lazily inside DevUI's event loop — same pattern as the
    # Toolbox demo's httpx client. `scope` is the per-user namespace that isolates
    # memories and ties conversations together across DevUI sessions.
    memory = FoundryMemoryProvider(
        project_endpoint=endpoint,
        credential=AsyncDefaultAzureCredential(),
        memory_store_name=store,
        scope=scope,
        update_delay=0,  # process memory updates immediately (vs the 5-minute default)
        allow_preview=True,
    )

    client = FoundryChatClient(
        project_endpoint=endpoint,
        model=_require("AZURE_AI_MODEL_DEPLOYMENT_NAME"),
        credential=DefaultAzureCredential(),
    )

    return Agent(
        name="FoundryMemoryAgent",
        description="Remembers facts about you using Foundry managed memory.",
        client=client,
        instructions=(
            "You are a helpful personal assistant. Use any provided memories about the "
            "user to personalize your answers. If you don't know something, say so."
        ),
        context_providers=[memory],
    )


def main() -> None:
    agent = build_agent()
    print("Launching DevUI at http://localhost:8080 (Ctrl-C to stop)")
    serve(
        entities=[agent],
        port=8080,
        auto_open=True,
        # OpenTelemetry tracing -> memory search/update operations show as spans.
        instrumentation_enabled=True,
        # Local single-user demo: skip the API auth token so the browser UI just works.
        auth_enabled=False,
    )


if __name__ == "__main__":
    main()

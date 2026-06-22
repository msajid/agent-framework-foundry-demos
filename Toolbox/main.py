# Foundry Toolbox demo — Microsoft Agent Framework.
#
# Adapted from the Foundry hosted-agents sample:
#   https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/
#   hosted-agents/agent-framework/responses/04-foundry-toolbox/main.py
#
# The original sample hosts an OpenAI Responses server via
# ``agent_framework_foundry_hosting.ResponsesHostServer`` for Foundry's hosted-agents
# runtime. This version keeps the same toolbox + agent wiring but runs the agent in
# **DevUI** (https://github.com/microsoft/agent-framework/blob/main/python/packages/devui)
# so you can watch the toolbox tools get invoked in the browser. A small console mode
# is kept for quick one-off questions.
#
# Usage:
#   python Toolbox/main.py            # launch DevUI at http://localhost:8080
#   python Toolbox/main.py --cli "What can you search for?"   # one-shot console
#   python Toolbox/main.py --cli      # interactive console REPL

import asyncio
import os
import sys
from collections.abc import Callable

import httpx
from agent_framework import Agent, MCPStreamableHTTPTool
from agent_framework.foundry import FoundryChatClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv

# Load environment variables from the repo-root .env file (shared across demos).
load_dotenv()


def resolve_toolbox_endpoint() -> str:
    """Resolve the toolbox MCP endpoint URL.

    Prefers the explicit ``TOOLBOX_ENDPOINT`` env var; falls back to constructing the
    URL from ``FOUNDRY_PROJECT_ENDPOINT`` and ``TOOLBOX_NAME`` (the variables injected
    by the Foundry hosting scaffolding after ``azd provision``).
    """
    if (endpoint := os.environ.get("TOOLBOX_ENDPOINT")) is not None:
        if not endpoint:
            raise ValueError("TOOLBOX_ENDPOINT is set but empty")
        return endpoint
    project_endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
    toolbox_name = os.environ["TOOLBOX_NAME"]
    return f"{project_endpoint}/toolboxes/{toolbox_name}/mcp?api-version=v1"


def derive_toolbox_name(toolbox_endpoint: str) -> str:
    """Derive a local tool name. Use ``TOOLBOX_NAME`` if set, otherwise parse it from
    the endpoint so the tool's local name and the upstream toolbox always agree.

    Handles both URL shapes:
      .../toolboxes/<name>/mcp?...
      .../toolboxes/<name>/versions/<n>/mcp?...
    """
    if name := os.environ.get("TOOLBOX_NAME"):
        return name
    parts = toolbox_endpoint.split("?", 1)[0].rstrip("/").split("/")
    if "toolboxes" in parts:
        return parts[parts.index("toolboxes") + 1]
    # Last resort: segment before "/mcp".
    return toolbox_endpoint.rsplit("/mcp", 1)[0].rsplit("/", 1)[-1]


class ToolboxAuth(httpx.Auth):
    """Injects a fresh bearer token on every request."""

    def __init__(self, token_provider: Callable[[], str]):
        self._get_token = token_provider

    def auth_flow(self, request: httpx.Request):
        request.headers["Authorization"] = f"Bearer {self._get_token()}"
        yield request


def build_agent() -> Agent:
    """Build the Foundry Toolbox agent.

    Every object here (credential, httpx client, MCP tool, chat client) is constructed
    without a running event loop, so the same agent works for both DevUI (which owns the
    loop) and the console mode below. The agent keeps references to the tool and http
    client, so they stay alive for the process lifetime.
    """
    credential = DefaultAzureCredential()

    # Bearer token for the toolbox MCP endpoint (Foundry data-plane scope).
    token_provider = get_bearer_token_provider(credential, "https://ai.azure.com/.default")

    toolbox_endpoint = resolve_toolbox_endpoint()
    toolbox_name = derive_toolbox_name(toolbox_endpoint)
    print(f"Toolbox '{toolbox_name}' -> {toolbox_endpoint}")

    # Not wrapped in `async with`: the client lives for the whole process. httpx binds
    # to the active event loop at request time, so it is safe to construct it here.
    http_client = httpx.AsyncClient(
        auth=ToolboxAuth(token_provider),
        headers={"Foundry-Features": "Toolboxes=V1Preview"},
        timeout=120.0,
    )

    toolbox = MCPStreamableHTTPTool(
        name=toolbox_name,
        url=toolbox_endpoint,
        http_client=http_client,
        load_prompts=False,
    )

    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=credential,
    )

    return Agent(
        name="FoundryToolboxAgent",
        description="Answers questions using a Foundry Toolbox exposed over MCP.",
        client=client,
        instructions="You are a friendly assistant. Use the toolbox to look things up. Keep your answers brief.",
        tools=toolbox,
        # The service does not need to store conversation history for this demo.
        default_options={"store": False},
    )


def run_devui() -> None:
    """Launch the agent in DevUI so toolbox invocations are visible in the browser."""
    from agent_framework.devui import serve

    agent = build_agent()
    print("Launching DevUI at http://localhost:8080 (Ctrl-C to stop)")
    serve(
        entities=[agent],
        port=8080,
        auto_open=True,
        # OpenTelemetry tracing -> spans for each toolbox MCP call show in the UI.
        instrumentation_enabled=True,
        # Local single-user demo: skip the API auth token so the browser UI just works.
        auth_enabled=False,
    )


async def run_cli(args: list[str]) -> None:
    """Console mode: one-shot if a question is given, otherwise an interactive REPL."""
    agent = build_agent()

    async def ask(query: str) -> None:
        print(f"\n\033[1m> {query}\033[0m")
        async for update in agent.run(query, stream=True):
            if update.text:
                print(update.text, end="", flush=True)
        print()

    if args:
        await ask(" ".join(args))
        return

    print("Interactive Foundry Toolbox agent. Press Enter on an empty line to quit.")
    while True:
        try:
            query = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not query:
            break
        await ask(query)


def main() -> None:
    argv = sys.argv[1:]
    if argv and argv[0] == "--cli":
        asyncio.run(run_cli(argv[1:]))
    else:
        run_devui()


if __name__ == "__main__":
    main()

# Toolbox Demo — Foundry Toolbox with Agent Framework

Demonstrates using a **Foundry Toolbox** (exposed as an MCP server) together with the
Microsoft Agent Framework. The agent connects to the toolbox over authenticated
Streamable-HTTP MCP and can call its tools to answer questions.

Adapted from the official Foundry hosted-agents sample
([04-foundry-toolbox](https://github.com/microsoft-foundry/foundry-samples/blob/main/samples/python/hosted-agents/agent-framework/responses/04-foundry-toolbox/main.py)).
That sample hosts an OpenAI Responses server via `ResponsesHostServer` (for Foundry's
hosted-agents runtime); this version keeps the same toolbox + agent wiring but runs the
agent **locally** so you can interact with it from a terminal.

## Configuration

Set these in the repo-root `.env` (see `.env.example`):

| Variable | Purpose |
| --- | --- |
| `TOOLBOX_ENDPOINT` | Full MCP URL of the Foundry Toolbox |
| `FOUNDRY_PROJECT_ENDPOINT` | Foundry project endpoint for the chat client |
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | Model deployment to drive the agent (e.g. `gpt-4o`) |
| `TOOLBOX_NAME` | *(optional)* overrides the tool name; otherwise parsed from the URL |

Auth uses `DefaultAzureCredential`, so run `az login` first (a bearer token for the
`https://ai.azure.com/.default` scope is attached to every MCP request).

## Run

From the repository root, with the shared `.venv` activated:

```powershell
.\.venv\Scripts\Activate.ps1

# Default: launch DevUI and open the browser at http://localhost:8080
python Toolbox\main.py

# Console one-shot question:
python Toolbox\main.py --cli "What can you search for?"

# Console interactive REPL (blank line / Ctrl-C to quit):
python Toolbox\main.py --cli
```

### DevUI

`python Toolbox\main.py` starts [DevUI](https://github.com/microsoft/agent-framework/blob/main/python/packages/devui)
(`agent-framework-devui`) and registers the agent in-memory. In the browser you can chat
with the agent and **watch each toolbox tool call** (e.g. `tool_search`) appear in the
event stream as the agent uses the toolbox. OpenTelemetry tracing is enabled
(`instrumentation_enabled=True`) so each MCP call also shows as a span. API auth is
turned off (`auth_enabled=False`) for frictionless local use — re-enable it if you expose
the server beyond localhost.

## How it works

1. `MCPStreamableHTTPTool` points at the toolbox MCP endpoint, with an `httpx.Auth`
   that injects a fresh Foundry bearer token on every request plus the
   `Foundry-Features: Toolboxes=V1Preview` header.
2. `FoundryChatClient` connects the agent to your Foundry project + model.
3. `Agent(... tools=toolbox)` lets the model call the toolbox's tools.
4. `serve(entities=[agent], ...)` hosts the agent in DevUI so invocations are visible.

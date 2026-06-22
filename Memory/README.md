# Memory Demo — Foundry Managed Memory (DevUI)

Demonstrates **Azure AI Foundry managed memory** with the Microsoft Agent Framework's
[`FoundryMemoryProvider`](https://github.com/microsoft/agent-framework/tree/main/python/packages/foundry)
(a `ContextProvider`), served in [DevUI](https://github.com/microsoft/agent-framework/blob/main/python/packages/devui).

The provider hooks into every agent run:

- **before run** → searches the Foundry memory store and injects relevant memories into the model's context
- **after run** → stores the conversation back into the memory store

Memory lives in **Foundry** (scoped by `FOUNDRY_MEMORY_SCOPE`), not in DevUI's chat
history — so you can tell the agent facts in one conversation and recall them from a
brand-new one.

## Configuration

Set these in the repo-root `.env` (see `.env.example`):

| Variable | Purpose |
| --- | --- |
| `FOUNDRY_PROJECT_ENDPOINT` | Foundry project endpoint |
| `AZURE_AI_MODEL_DEPLOYMENT_NAME` | Model deployment driving the agent (e.g. `gpt-5.4`) |
| `FOUNDRY_MEMORY_STORE_NAME` | Name of a memory store deployed in your Foundry project |
| `FOUNDRY_MEMORY_SCOPE` | Per-user namespace that isolates memories |

Auth uses `DefaultAzureCredential`, so run `az login` first.

## Run

From the repository root, with the shared `.venv` activated:

```powershell
.\.venv\Scripts\Activate.ps1
python Memory\main.py     # launches DevUI and opens http://localhost:8080
```

## Try it in DevUI

1. In the first conversation, tell the agent about yourself:
   *"My name is Alex, I'm a product manager, and I love trail running in the Cascades."*
2. Start a **new conversation** (so there's no shared chat history).
3. Ask: *"What do you remember about me?"* — the agent recalls your facts from the
   Foundry memory store.

Tracing is on (`instrumentation_enabled=True`), so the memory **search** and **update**
operations show up as spans in DevUI's trace panel. API auth is disabled
(`auth_enabled=False`) for frictionless local use.

> Memory processing is **server-side and async**. `update_delay=0` asks Foundry to
> process updates immediately rather than the default 5-minute debounce, but allow a few
> seconds after a conversation before the new memories are searchable in a fresh one.

## How it works

```python
memory = FoundryMemoryProvider(
    project_endpoint=...,
    credential=AsyncDefaultAzureCredential(),
    memory_store_name="my-memory-store",
    scope="user-127",
    update_delay=0,
    allow_preview=True,
)
agent = Agent(client=FoundryChatClient(...), context_providers=[memory])
serve(entities=[agent], auto_open=True)
```

`scope` is the isolation key: different scopes never see each other's memories.

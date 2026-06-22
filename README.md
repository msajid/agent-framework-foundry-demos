# Agent Framework × Azure AI Foundry — Demos

A small collection of self-contained demos built with the
[Microsoft Agent Framework](https://github.com/microsoft/agent-framework), showcasing
Azure AI Foundry capabilities. Each demo is independent, uses a shared virtual
environment and `.env`, and (where it makes sense) can be explored interactively in
[DevUI](https://github.com/microsoft/agent-framework/tree/main/python/packages/devui).

## Demos

| Folder | Demonstrates | Default port |
| --- | --- | --- |
| [`Toolbox/`](Toolbox/) | Using a **Foundry Toolbox** (MCP) with the Agent Framework | DevUI 8081 |
| [`Memory/`](Memory/) | Foundry **managed memory** (`FoundryMemoryProvider`) | DevUI 8080 |
| [`Security/`](Security/) | **Agent Governance Toolkit** — policy-as-code tool governance | DevUI 8081 |
| [`harness/`](harness/) | **Opportunity Intelligence** — a multi-feature agent on the harness (`create_harness_agent`) with planning + Foundry memory | console / DevUI 8082 |

## Prerequisites

- Python 3.10+ (3.10–3.13 recommended for best wheel availability)
- An Azure AI Foundry project with a deployed chat model
- [Azure CLI](https://learn.microsoft.com/cli/azure/) — run `az login` for local auth
- For the Memory and Toolbox demos: a deployed memory store / toolbox in your Foundry project

## Setup

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1        # PowerShell
# source .venv/bin/activate         # bash/macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure your environment
copy .env.example .env              # then edit .env with your own values
az login
```

Authentication uses `DefaultAzureCredential`, so a local `az login` is enough — no keys
are stored in code.

## Configuration

All endpoints and resource names come from environment variables (see
[`.env.example`](.env.example) for the full list). `.env` is **git-ignored** — keep your
real endpoints, project, and resource names there, never in committed files.

## Repository layout

```
.
├── requirements.txt     # shared dependencies for all demos
├── .env.example         # template for endpoints/resource names (copy to .env)
├── Toolbox/             # Foundry Toolbox (MCP) demo
├── Memory/              # Foundry managed memory demo
├── Security/            # Agent governance (policy-as-code) demo
└── harness/             # Opportunity Intelligence harness demo
```

Each demo folder has its own `README.md` with run and testing instructions.

## License

MIT — see [LICENSE](LICENSE). Portions of the harness console
(`harness/console/`) are vendored from the Microsoft Agent Framework samples
(MIT-licensed); see [harness/README.md](harness/README.md).

## Reference

- Agent Framework: https://github.com/microsoft/agent-framework
- Python packages: https://github.com/microsoft/agent-framework/tree/main/python/packages
- Agent Governance Toolkit: https://microsoft.github.io/agent-governance-toolkit/

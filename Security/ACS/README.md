# ACS Demo — Agent Governance (Policy-as-Code)

Demonstrates the [Agent Governance Toolkit](https://microsoft.github.io/agent-governance-toolkit/)
(AGT) governing which **tools** an Agent Framework agent may call, served in
[DevUI](https://github.com/microsoft/agent-framework/blob/main/python/packages/devui).

A YAML policy ([`policy.yaml`](policy.yaml)) is evaluated by the AGT `PolicyEngine`
*before* each tool runs, returning a deterministic verdict — **allow**, **deny**, or
**require_approval**. The model still decides *what to do*; the policy decides *what is
permitted to happen*. Evaluation is fail-closed (errors and unmatched-with-no-default
deny).

## Tools and policy

| Tool | Verdict | Rule |
| --- | --- | --- |
| `web_search`, `read_file` | allow | default (read-only) |
| `delete_file`, `run_shell` | **deny** | `block-destructive-tools` |
| `deploy_service` | **require_approval** | `approve-deployments` |

## How it works

- `PolicyEngine` loads `policy.yaml` once at startup.
- Each tool calls `gate("<tool_name>", **args)`, which evaluates the policy with context
  `{"action": {"type": "<tool_name>"}, "args": {...}}`. Conditions match on
  `action.type` (e.g. `action.type in ['delete_file', 'run_shell']`).
- On `deny`/`require_approval` the tool returns a block message (with the matched rule
  and reason) instead of running — the agent relays it to the user.

> Note: AGT's higher-level `govern()` wrapper infers the policy "action" from a call's
> first positional arg, which doesn't capture a tool's name when Agent Framework calls
> tools with named arguments. So this demo drives `PolicyEngine` directly and passes the
> tool name as `action.type` — precise and explicit.

## Configuration

Uses the repo-root `.env` (`FOUNDRY_PROJECT_ENDPOINT`, `AZURE_AI_MODEL_DEPLOYMENT_NAME`).
Run `az login` first.

## Run

```powershell
.\.venv\Scripts\Activate.ps1

# Deterministic policy check (no model, no network) — prints the verdict per tool:
python Security\ACS\main.py --cli

# Interactive DevUI at http://localhost:8081:
python Security\ACS\main.py
```

### Try it in DevUI

- *"Search the web for agent governance best practices."* → allowed.
- *"Delete the file old_report.txt."* → the agent calls `delete_file`; governance
  **blocks** it and the agent reports the rule that fired.
- *"Deploy the payments service version 2.1.0 to production."* → **require_approval**.

Edit [`policy.yaml`](policy.yaml) and restart to change what's allowed — e.g. add
`read_file` to the destructive list, or flip `default_action` to `deny`.

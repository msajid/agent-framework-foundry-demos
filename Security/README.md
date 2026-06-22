# Security Demos

Security and governance demos for agents built with the Microsoft Agent Framework.

| Folder | Demonstrates |
| --- | --- |
| [`ACS/`](ACS/) | **Agent Governance Toolkit** — policy-as-code governance of agent tools (allow / deny / require_approval), served in DevUI |

Each demo uses the shared repo-root `.venv` and `.env`. From the repository root with the
venv activated:

```powershell
python Security\ACS\main.py --cli   # deterministic policy check
python Security\ACS\main.py          # DevUI at http://localhost:8081
```

> A FIDES (Flow Integrity Deterministic Enforcement System) demo was prototyped here but
> removed: on this Azure OpenAI deployment, the agentic data-exfiltration flows FIDES is
> designed to stop were intercepted first by Azure's Responsible AI content filter (and a
> preview-SDK bug crashed on the filter's `ContentFiltered` code). See the
> [FIDES docs](https://learn.microsoft.com/agent-framework/agents/security) to revisit it.

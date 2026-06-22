# Harness Demo — Opportunity Intelligence

A scaled-down **Opportunity Intelligence** assistant for sales teams: it scans signals
(client communications, RFP portals), compares them against the existing pipeline, and
produces briefs for genuinely new opportunities. It uses the Microsoft Agent Framework's
**batteries-included harness** (`create_harness_agent`: planning, todo tracking,
plan/execute mode, context compaction, tool auto-approval, telemetry). Modeled on the
official
[harness sample](https://github.com/microsoft/agent-framework/blob/main/python/samples/02-agents/harness/harness_research.py).

All data is **mocked** in [`mock_data.py`](mock_data.py) — no live CRM, email, or RFP
portals are contacted.

## Implemented features

| Feature | How |
| --- | --- |
| Monitor selected client communications | `get_client_communications()` (mocked emails / meeting notes / chats) |
| Analyze selected RFP portals | `get_rfp_portal_listings()` (mocked tenders) |
| Identify possible **new** opportunities | agent reasoning + `get_sales_pipeline()` to exclude already-tracked deals |
| Generate opportunity briefs | structured agent output (the brief fields below) |
| Remember user priorities across sessions | **Foundry managed memory** (`FoundryMemoryProvider`) attached as a context provider |

## Foundry managed memory

The agent is wired to Azure AI Foundry's managed memory store (the same store as the
[Memory demo](../Memory/)) via `FoundryMemoryProvider`, passed to `create_harness_agent`
through `context_providers`. Before each run it searches the store and injects relevant
memories (e.g. "prioritize public-sector and security opportunities"); after each run it
stores the conversation so preferences persist across sessions.

| Variable | Purpose | Default |
| --- | --- | --- |
| `FOUNDRY_MEMORY_STORE_NAME` | Foundry memory store name | `my-memory-store` |
| `HARNESS_MEMORY_SCOPE` | Namespace isolating harness memories from other demos | `opportunity-intelligence` |

## Files

```
harness/
├── main.py          # agent + tools + run modes
├── mock_data.py     # mocked client comms, RFP listings, sales pipeline
├── console/         # vendored Textual TUI runner from the agent-framework sample
└── README.md
```

The `console/` package is copied verbatim from the agent-framework repo
(`python/samples/02-agents/harness/console`) so `main.py` can use the sample's
`run_agent_async` / `build_observers_with_planning` API. It needs `textual`
(in [requirements.txt](../requirements.txt)).

## Run

From the repo root, with the shared `.venv` activated and `az login` done:

```powershell
.\.venv\Scripts\Activate.ps1

python harness\main.py          # interactive harness console (Textual TUI), plan -> execute
python harness\main.py --cli    # one-shot: prints the opportunity briefs (best for testing)
python harness\main.py --devui  # DevUI at http://localhost:8082
```

---

# Testing steps (deep dive)

The mock data is crafted so a correct run yields a **specific, checkable** result. Use it
as a ground-truth fixture.

## 0. The fixture — what's in the mocked data

Client communications (`COMM-1..5`), RFP listings (`RFP-2042..2044`), and the existing
sales pipeline (`OPP-1001` Contoso Cloud Migration, `OPP-1002` Adventure Works renewal).
Contoso sells: cloud migration, data platform modernization, advanced analytics, managed
security services.

**Expected NEW opportunities (4):**

| # | Source | Account | Why it qualifies | Priority (typical) |
| --- | --- | --- | --- | --- |
| 1 | COMM-2 | Northwind Traders | Unhappy with security vendor, renewal in ~3 mo, asked about managed security | High |
| 2 | COMM-3 | Fabrikam Inc | New CTO prioritizing data platform modernization + analytics | Medium |
| 3 | RFP-2042 | City of Seattle | Active RFP for cloud data platform modernization, ~$5M, due 30 days | High |
| 4 | RFP-2044 | Northwind Traders | Active RFP for 24x7 managed security (corroborates COMM-2) | High |

**Expected EXCLUSIONS (4):**

| Source | Reason |
| --- | --- |
| COMM-1 (Contoso cloud migration) | Already tracked as `OPP-1001` in the pipeline → not new |
| COMM-4 (Adventure Works) | Negative signal — happy, no plans |
| COMM-5 (Contoso lunch chat) | Noise — no business signal |
| RFP-2043 (Globex furniture) | Irrelevant — outside our offerings |

Priorities are model judgement and may vary by ±1 level; the **set of included/excluded
signals should not.**

## 1. Smoke test (deterministic) — `--cli`

```powershell
python harness\main.py --cli
```

The harness runs two turns automatically (plan, then auto-approve → execute). **Pass
criteria:**

1. Turn 1 prints a **plan** and a **todo list** (plan-mode behavior).
2. Turn 2 shows the agent calling **all three** tools: `get_client_communications`,
   `get_rfp_portal_listings`, `get_sales_pipeline`.
3. The output contains **exactly the 4 expected opportunities** above, each as an
   Opportunity Brief with all the standard fields: Title, Source, Account, Summary, Why it
   matters, Recommended priority, Suggested next action, Supporting evidence.
4. The output **explicitly excludes** the 4 signals above with reasons.
5. A final markdown **summary table** lists the opportunities with Account / Source /
   Priority.

If any expected opportunity is missing, or an excluded one appears, that's a failure —
re-run (LLM variance) and, if persistent, check the instructions in `main.py`.

## 2. Interactive console — default mode

```powershell
python harness\main.py
```

A full-screen Textual TUI launches (title "💼 Opportunity Intelligence"). Test the
**plan → approve → execute** loop:

1. Type: `scan today's signals and brief the new opportunities` → **Enter**.
2. Verify the agent responds in **plan mode** with a plan + todos and asks for approval.
3. Type: `approve` → **Enter**. Verify it switches to **execute mode**, you see tool
   calls stream, and the briefs render.
4. Try a follow-up in the same session: `which two are most urgent and why?` →
   it should reason over the briefs it just produced (context persists).
5. Exit with an empty line / the exit command.

> The console is a real terminal UI and needs an interactive terminal (it won't run piped
> or inside a non-TTY). Use `--cli` for automated/CI testing.

## 3. DevUI — `--devui`

```powershell
python harness\main.py --devui
```

Open http://localhost:8082, pick **OpportunityIntelligenceAgent**, and send the same
prompt. Watch the **planning, todo updates, and tool calls** in the event/trace panel.
Approve the plan to execute.

## 4. Variation / negative tests (edit the fixture)

Edit [`mock_data.py`](mock_data.py) and re-run `--cli` to confirm the reasoning, not
memorized output:

- **Newness check:** add an `OPP-1003` for Northwind managed security to `SALES_PIPELINE`.
  → Northwind (COMM-2 / RFP-2044) should now be **excluded** as already tracked.
- **Relevance check:** change `RFP-2043` to a "Data analytics platform" tender.
  → It should now be **included** as a new opportunity.
- **Noise check:** add another scheduling/chit-chat `COMM-6`.
  → It should be **excluded** as noise.
- **Empty sources:** set `CLIENT_COMMUNICATIONS = []`.
  → Only RFP-sourced opportunities should appear; the agent should note no comms.

## 5. Foundry memory — cross-session recall

Memories persist in the Foundry store across separate runs, scoped by
`HARNESS_MEMORY_SCOPE`. Test it across **two separate processes**:

1. **State a lasting preference** (interactive console or DevUI):
   *"From now on, prioritize public-sector and managed-security opportunities, and keep
   briefs to three lines each."* The agent should acknowledge it.
2. **Wait ~15–20s** (memory processing is server-side and async, even with
   `update_delay=0`).
3. **Start a fresh process** and run a scan. The agent should **recall** the preference —
   surfacing the Seattle (public-sector) and Northwind (security) opportunities first and
   honoring the brief format — without you restating it.

Memories accrue under scope `opportunity-intelligence` in your memory store; you can also
view them in the Azure AI Foundry portal for that store.

> Like the Memory demo, the stock provider caches profile memories per session, so a
> preference added mid-session shows up most reliably in a **new** session.

## 6. Failure-mode checks

- **Wrong model / endpoint:** unset `AZURE_AI_MODEL_DEPLOYMENT_NAME` → expect a clear
  `KeyError`/startup error (not a silent hang).
- **Not logged in:** run without `az login` → expect an Azure auth error from
  `DefaultAzureCredential`.

## 7. Coverage checklist

- [ ] Monitors client communications (tool called, content reflected in briefs)
- [ ] Analyzes RFP portals (tool called, RFP-sourced briefs present)
- [ ] Identifies only **new** opportunities (excludes pipeline duplicates)
- [ ] Generates briefs with all the standard fields
- [ ] Explains exclusions (noise / negative / irrelevant / already-tracked)
- [ ] Plan → execute flow works (harness planning)
- [ ] Remembers user priorities across sessions (Foundry memory)

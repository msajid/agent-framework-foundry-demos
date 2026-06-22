# Opportunity Intelligence harness demo — Microsoft Agent Framework.
#
# A scaled-down build of the "Opportunity Intelligence" solution from the Business
# Requirements Document, using the Agent Framework's batteries-included harness
# (create_harness_agent: planning, todo tracking, plan/execute mode, context compaction,
# tool auto-approval, telemetry). Modeled on the official harness sample:
#   https://github.com/microsoft/agent-framework/blob/main/python/samples/02-agents/harness/harness_research.py
#
# Implemented features (all data is mocked — see mock_data.py):
#   1. Monitor selected client communications      -> get_client_communications()
#   2. Analyze selected RFP portals                -> get_rfp_portal_listings()
#   3. Identify possible NEW opportunities         -> agent reasoning + get_sales_pipeline()
#   4. Generate opportunity briefs                 -> structured agent output
#
# Usage (repo root, with .venv activated and az login done):
#   python harness/main.py          # interactive harness console (plan -> execute)
#   python harness/main.py --cli    # one-shot run that prints opportunity briefs
#   python harness/main.py --devui  # DevUI at http://localhost:8082

import asyncio
import json
import os
import sys
from pathlib import Path

from agent_framework import create_harness_agent, tool
from agent_framework.devui import serve
from agent_framework.foundry import FoundryChatClient, FoundryMemoryProvider
from azure.identity import DefaultAzureCredential
from azure.identity.aio import DefaultAzureCredential as AsyncDefaultAzureCredential
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).parent))
from console import build_observers_with_planning, run_agent_async  # noqa: E402
from mock_data import (  # noqa: E402
    CLIENT_COMMUNICATIONS,
    COMPANY_OFFERINGS,
    RFP_PORTAL_LISTINGS,
    SALES_PIPELINE,
)

# Load environment variables from the repo-root .env file (shared across demos).
load_dotenv()


# --- Mocked data-source tools ------------------------------------------------


@tool
async def get_client_communications() -> str:
    """Return recent client communications (emails, meeting notes, chat messages)."""
    return json.dumps(CLIENT_COMMUNICATIONS, indent=2)


@tool
async def get_rfp_portal_listings() -> str:
    """Return new postings from the monitored RFP / tender portals."""
    return json.dumps(RFP_PORTAL_LISTINGS, indent=2)


@tool
async def get_sales_pipeline() -> str:
    """Return opportunities already tracked in the CRM / sales pipeline.

    Use this to tell whether a detected signal is genuinely NEW or already known."""
    return json.dumps(SALES_PIPELINE, indent=2)


TOOLS = [get_client_communications, get_rfp_portal_listings, get_sales_pipeline]


AGENT_INSTRUCTIONS = f"""
You are the Opportunity Intelligence agent for Contoso Consulting, built on the
Microsoft Agent Framework. Contoso Consulting sells: {", ".join(COMPANY_OFFERINGS)}.

Each run, work through this plan:
1. Call get_client_communications to review recent client emails, meeting notes, and chats.
2. Call get_rfp_portal_listings to review new RFP / tender postings.
3. Call get_sales_pipeline to see which opportunities are already being tracked.
4. Identify GENUINELY NEW opportunities — signals that are BOTH:
     (a) relevant to our offerings, AND
     (b) not already represented in the existing pipeline.
   Ignore noise (e.g. scheduling chit-chat) and negative signals (clients who are happy
   or explicitly have no plans). Briefly note what you excluded and why.
5. For EACH new opportunity, produce an Opportunity Brief with these fields:
     - Title
     - Source (the communication id or RFP id it came from)
     - Account / Client
     - Summary (2-3 sentences)
     - Why it matters
     - Recommended priority (High / Medium / Low) with a one-line confidence rationale
     - Suggested next best action
     - Supporting evidence (quote the underlying signal)

Finish with a short markdown table summarizing: Opportunity | Account | Source | Priority.
Only use data returned by the tools — do not invent accounts, budgets, or contacts.

If you have memories about the user's standing priorities (e.g. focus accounts, preferred
opportunity types, or how they like briefs ordered), use them to tailor which
opportunities you surface first and how you prioritize them. When the user states a new
lasting preference, acknowledge it so it can be remembered for next time.
""".strip()


def build_agent():
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    client = FoundryChatClient(
        project_endpoint=endpoint,
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )

    # Foundry managed memory: the same Azure AI Foundry memory store used by the Memory
    # demo, attached to the harness as a context provider. Before each run it injects
    # relevant memories (e.g. the user's account priorities); after each run it stores the
    # conversation. Scoped separately from the Memory demo so the two don't mix. The async
    # AIProjectClient initializes lazily inside the running event loop.
    memory = FoundryMemoryProvider(
        project_endpoint=endpoint,
        credential=AsyncDefaultAzureCredential(),
        memory_store_name=os.environ.get("FOUNDRY_MEMORY_STORE_NAME", "my-memory-store"),
        scope=os.environ.get("HARNESS_MEMORY_SCOPE", "opportunity-intelligence"),
        update_delay=0,  # process memory updates immediately (vs the 5-minute default)
        allow_preview=True,
    )

    return create_harness_agent(
        client=client,
        name="OpportunityIntelligenceAgent",
        description="Detects new sales opportunities from mocked client comms and RFP portals.",
        agent_instructions=AGENT_INSTRUCTIONS,
        tools=TOOLS,
        context_providers=[memory],
        max_context_window_tokens=128_000,
        max_output_tokens=16_384,
        # This demo uses mocked sources, not live web search.
        disable_web_search=True,
    )


DEFAULT_TASK = (
    "Scan today's signals across client communications and RFP portals, then produce "
    "opportunity briefs for the genuinely new opportunities."
)


async def _stream(agent, session, message: str) -> None:
    print(f"\n>>> {message}\n" + "-" * 74)
    async for update in agent.run(message, session=session, stream=True):
        if update.text:
            print(update.text, end="", flush=True)
    print()


async def run_cli() -> None:
    agent = build_agent()
    session = agent.create_session()
    print("=" * 74)
    # The harness starts in plan mode: turn 1 produces a plan, turn 2 approves it so the
    # agent switches to execute mode and actually runs the scan + writes the briefs.
    await _stream(agent, session, DEFAULT_TASK)
    await _stream(
        agent,
        session,
        "Approved. Switch to execute mode and complete the scan now, then output the "
        "opportunity briefs and the summary table.",
    )


async def run_console() -> None:
    agent = build_agent()
    # Run the harness console with the Opportunity Intelligence agent.
    await run_agent_async(
        agent,
        session=agent.create_session(),
        observers=build_observers_with_planning(agent),
        initial_mode="plan",
        title="💼 Opportunity Intelligence",
        placeholder="Describe the scan to run (e.g. 'scan today's signals and brief new opportunities')...",
        max_context_window_tokens=128_000,
        max_output_tokens=16_384,
    )


def run_devui() -> None:
    agent = build_agent()
    print("Launching Opportunity Intelligence DevUI at http://localhost:8082 (Ctrl-C to stop)")
    serve(
        entities=[agent],
        port=8082,
        auto_open=True,
        instrumentation_enabled=True,
        auth_enabled=False,
    )


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--cli":
        asyncio.run(run_cli())
    elif mode == "--devui":
        run_devui()
    else:
        asyncio.run(run_console())


if __name__ == "__main__":
    main()

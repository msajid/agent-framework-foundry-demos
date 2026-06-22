# Mocked data sources for the Opportunity Intelligence harness demo.
# Everything here is fake, hand-crafted to exercise the agent's reasoning:
#   * some signals are genuine NEW opportunities (relevant + not in pipeline)
#   * some are already in the pipeline (should NOT be raised as new)
#   * some are noise or negative (should be ignored)

# What Contoso Consulting sells — used to judge whether a signal is relevant.
COMPANY_OFFERINGS = [
    "Cloud migration",
    "Data platform modernization",
    "Advanced analytics",
    "Managed security services",
]

# Recent client communications: emails, meeting notes, chat messages.
CLIENT_COMMUNICATIONS = [
    {
        "id": "COMM-1",
        "type": "email",
        "account": "Contoso Ltd",
        "from": "cio@contoso.com",
        "subject": "Cloud migration partner",
        "body": (
            "We've approved budget (~$2M) for a cloud migration next quarter and are "
            "looking for an implementation partner. Can your team share an approach?"
        ),
    },
    {
        "id": "COMM-2",
        "type": "meeting_note",
        "account": "Northwind Traders",
        "from": "Account review with VP Engineering",
        "subject": "Quarterly check-in",
        "body": (
            "Northwind is unhappy with their current security vendor and their contract "
            "is up for renewal in ~3 months. They asked whether we offer managed security."
        ),
    },
    {
        "id": "COMM-3",
        "type": "chat",
        "account": "Fabrikam Inc",
        "from": "Teams message from account manager",
        "subject": "Leadership change",
        "body": (
            "Heads up: Fabrikam just hired a new CTO who is prioritizing data platform "
            "modernization and analytics for FY26."
        ),
    },
    {
        "id": "COMM-4",
        "type": "email",
        "account": "Adventure Works",
        "from": "ops@adventure-works.com",
        "subject": "All good",
        "body": "Thanks — we're happy with the current managed services and have no changes planned.",
    },
    {
        "id": "COMM-5",
        "type": "chat",
        "account": "Contoso Ltd",
        "from": "Teams message",
        "subject": "Lunch",
        "body": "Are we still on for lunch on Friday? 🙂",
    },
]

# New postings scraped from (mocked) RFP / tender portals.
RFP_PORTAL_LISTINGS = [
    {
        "id": "RFP-2042",
        "buyer": "City of Seattle",
        "title": "Cloud Data Platform Modernization",
        "summary": "Seeking a partner to modernize the city's data platform and analytics. Budget ~$5M.",
        "due_in_days": 30,
    },
    {
        "id": "RFP-2043",
        "buyer": "Globex Corp",
        "title": "Office Furniture Procurement",
        "summary": "Supply and install office furniture across three buildings.",
        "due_in_days": 21,
    },
    {
        "id": "RFP-2044",
        "buyer": "Northwind Traders",
        "title": "Managed Security Services",
        "summary": "24x7 managed detection and response for corporate and retail networks.",
        "due_in_days": 45,
    },
]

# Opportunities already tracked in the CRM / sales pipeline.
SALES_PIPELINE = [
    {
        "opportunity_id": "OPP-1001",
        "account": "Contoso Ltd",
        "name": "Contoso Cloud Migration",
        "stage": "Proposal",
        "owner": "Dana Lee",
    },
    {
        "opportunity_id": "OPP-1002",
        "account": "Adventure Works",
        "name": "Adventure Works Managed Services Renewal",
        "stage": "Closed Won",
        "owner": "Sam Patel",
    },
]

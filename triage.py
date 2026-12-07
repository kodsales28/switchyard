"""Scoring, routing and reply drafting for inbound demo requests.

Plain rules on purpose: every score comes with the reasons behind it,
so a seller can see why a request landed where it did.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, asdict

# Railway support has said Business Class (SLOs, dedicated support) starts at
# about $5,000/mo in spend. Used here as the "talk to a human now" line.
BUSINESS_CLASS_SPEND = 5000

ENTERPRISE_ASKS = {
    "sso": "SSO",
    "saml": "SSO",
    "scim": "SCIM provisioning",
    "soc 2": "SOC 2",
    "soc2": "SOC 2",
    "hipaa": "HIPAA",
    "baa": "HIPAA BAA",
    "sla": "SLA",
    "audit log": "audit logs",
    "rbac": "role-based access",
    "byoc": "bring your own cloud",
    "bring your own cloud": "bring your own cloud",
    "dedicated": "dedicated VMs",
}

# The question behind the question: what an ask usually means.
UNDERLYING = {
    "SSO": "They're likely heading into a security review and want access tied to their identity provider.",
    "SCIM provisioning": "Someone in IT has to own onboarding and offboarding, so the buyer just got bigger.",
    "SOC 2": "Their own customer is asking for it, which usually means an enterprise deal is on the line for them.",
    "HIPAA": "They touch health data, so procurement and legal will be in the deal.",
    "HIPAA BAA": "They touch health data, so procurement and legal will be in the deal.",
    "SLA": "Downtime now costs them money or a customer. Ask what happened last time.",
    "audit logs": "Compliance or a customer audit is coming.",
    "role-based access": "The team is growing past a few engineers and needs guardrails.",
    "bring your own cloud": "They have cloud commits or data residency rules. Ask which one.",
    "dedicated VMs": "Noisy neighbors or isolation requirements. Ask about the workload.",
}

MIGRATION_SOURCES = ["aws", "gcp", "google cloud", "azure", "heroku", "render", "fly", "vercel", "digitalocean", "kubernetes", "k8s"]

WORKLOADS = [
    ("AI agents", ["agent", "llm", "rag", "embedding", "inference", "ai ", "mcp", "openai", "anthropic", "claude"]),
    ("Data", ["postgres", "database", "analytics", "etl", "warehouse", "storage", "backups", "volume"]),
    ("Background jobs", ["worker", "queue", "cron", "job", "video", "render farm", "processing", "batch", "scrap"]),
    ("Caching and realtime", ["redis", "cache", "in-memory", "vector", "realtime", "websocket"]),
    ("Web and API", ["api", "web app", "frontend", "next.js", "nextjs", "django", "rails", "fastapi", "express"]),
]

SENIOR_ROLES = ["cto", "founder", "co-founder", "ceo", "vp eng", "vp of eng", "head of eng", "head of infra", "head of platform", "director"]


@dataclass
class Request:
    name: str
    email: str
    company: str
    role: str
    team_size: int
    current_host: str
    monthly_spend: int  # what they spend on hosting today, USD per month
    timeline: str  # e.g. "this month", "this quarter", "exploring"
    message: str
    id: int = 0


@dataclass
class Triage:
    score: int
    route: str
    route_key: str
    next_step: str
    workload: str
    reasons: list[dict] = field(default_factory=list)
    asks: list[str] = field(default_factory=list)
    behind_the_question: list[str] = field(default_factory=list)
    draft_subject: str = ""
    draft_body: str = ""
    drafted_by: str = "template"


def _text(r: Request) -> str:
    return f" {r.message} {r.current_host} ".lower()


def _workload(r: Request) -> str:
    t = _text(r)
    # AI / agent work wins ties: it's the cohort growing fastest and the one to spot first.
    if any(w in t for w in WORKLOADS[0][1]) or "claude code" in t:
        return WORKLOADS[0][0]
    best, hits = "Web and API", 0
    for label, words in WORKLOADS[1:]:
        n = sum(1 for w in words if w in t)
        if n > hits:
            best, hits = label, n
    return best


def _asks(r: Request) -> list[str]:
    t = _text(r)
    found = []
    for key, label in ENTERPRISE_ASKS.items():
        if re.search(rf"\b{re.escape(key)}s?\b", t) and label not in found:
            found.append(label)
    if "HIPAA BAA" in found and "HIPAA" in found:
        found.remove("HIPAA")
    return found


def score(r: Request) -> Triage:
    pts, reasons = 0, []

    def add(n: int, text: str) -> None:
        nonlocal pts
        pts += n
        reasons.append({"pts": n, "text": text})

    if r.monthly_spend >= BUSINESS_CLASS_SPEND:
        add(30, f"Spends ${r.monthly_spend:,}/mo on hosting, past the Business Class line")
    elif r.monthly_spend >= 1000:
        add(20, f"Spends ${r.monthly_spend:,}/mo on hosting")
    elif r.monthly_spend >= 200:
        add(10, f"Spends ${r.monthly_spend:,}/mo, early but real")

    if r.team_size >= 50:
        add(15, f"{r.team_size}-person team")
    elif r.team_size >= 10:
        add(10, f"{r.team_size}-person team")

    host = r.current_host.lower()
    if any(s in host for s in MIGRATION_SOURCES):
        add(10, f"Migration candidate from {r.current_host}")

    tl = r.timeline.lower()
    if any(k in tl for k in ["this week", "this month", "asap", "now", "urgent"]):
        add(15, f"Timeline: {r.timeline}")
    elif "quarter" in tl:
        add(8, f"Timeline: {r.timeline}")

    if any(k in r.role.lower() for k in SENIOR_ROLES):
        add(10, f"Decision maker ({r.role})")

    asks = _asks(r)
    if asks:
        add(15, "Asking for " + ", ".join(asks))

    workload = _workload(r)
    if workload == "AI agents":
        add(5, "AI or agent workload")

    pts = min(pts, 100)

    if (asks and r.monthly_spend >= BUSINESS_CLASS_SPEND) or r.monthly_spend >= 2 * BUSINESS_CLASS_SPEND:
        route, key, nxt = "Enterprise", "enterprise", "Loop in Rahul this week"
    elif pts >= 45:
        route, key, nxt = "Demo", "demo", "Book a 20-minute walkthrough on their stack"
    else:
        route, key, nxt = "Self-serve", "selfserve", "Send a template, check back in 2 weeks"

    t = Triage(
        score=pts,
        route=route,
        route_key=key,
        next_step=nxt,
        workload=workload,
        reasons=reasons,
        asks=asks,
        behind_the_question=[UNDERLYING[a] for a in asks if a in UNDERLYING],
    )
    t.draft_subject, t.draft_body = _template_reply(r, t)
    return t


def _first(name: str) -> str:
    return name.split()[0] if name else "there"


def _template_reply(r: Request, t: Triage) -> tuple[str, str]:
    first = _first(r.name)
    if t.route_key == "enterprise":
        a = t.asks or ["the enterprise pieces"]
        asks = a[0] if len(a) == 1 else ", ".join(a[:-1]) + " and " + a[-1]
        return (
            f"Railway for {r.company}",
            f"Hi {first},\n\n"
            f"Thanks for reaching out. {asks} are covered on our Enterprise plan, "
            f"and at your spend it's worth doing this properly rather than over email.\n\n"
            f"Before we talk, what's driving it right now? Is there a customer or a review asking for it?\n\n"
            f"Here are a few times that work this week: [times]\n\nKyle",
        )
    if t.route_key == "demo":
        return (
            f"{r.company} on Railway",
            f"Hi {first},\n\n"
            f"Thanks for the note. From what you described ({t.workload.lower()} on {r.current_host}), "
            f"this is a good fit for Railway, and a 20-minute walkthrough on your actual setup will tell us fast.\n\n"
            f"Could you send the repo or a rough service list ahead of time? Then we can spend the call on your stack, not a generic demo.\n\n"
            f"Times that work: [times]\n\nKyle",
        )
    return (
        f"Getting {r.company} started on Railway",
        f"Hi {first},\n\n"
        f"Thanks for reaching out. The fastest way to see if Railway fits is to deploy something real. "
        f"This template is close to what you described: [template link].\n\n"
        f"If you hit a wall, reply here and I'll jump in. I'll also check back in a couple of weeks to see how it went.\n\nKyle",
    )


def to_dict(r: Request, t: Triage) -> dict:
    return {"request": asdict(r), "triage": asdict(t)}

"""Call prep on three levels: the person, their persona, and the company.

Template version. When ANTHROPIC_API_KEY is set, agent.py writes a richer one.
"""

from __future__ import annotations

PERSONAS = {
    "founder": dict(
        label="Founder",
        cares=["Shipping speed with a tiny team", "Burn and runway", "Not hiring a DevOps engineer yet"],
        ask=["What breaks first if usage 10x's next quarter?", "Who on the team touches infrastructure today?"],
    ),
    "cto": dict(
        label="CTO",
        cares=["Reliability and on-call load", "Cost per environment", "What the team spends time on that isn't product"],
        ask=["What's the last incident that cost you sleep?", "How long does it take a new engineer to ship to production?"],
    ),
    "vp": dict(
        label="VP or Head of Engineering",
        cares=["Team velocity", "Security reviews and compliance asks from customers", "Predictable spend"],
        ask=["Which customer request is forcing this now?", "Who else signs off on a cloud change?"],
    ),
    "platform": dict(
        label="Platform or infrastructure lead",
        cares=["Less YAML and fewer upgrades", "Preview environments", "Keeping control while giving teams self-serve"],
        ask=["What would you stop maintaining first?", "How do teams get a new service running today?"],
    ),
    "engineer": dict(
        label="Engineer",
        cares=["Getting it working fast", "Clear docs", "Not filing tickets to ship"],
        ask=["Who decides on hosting at your company?", "What would you need to show your lead?"],
    ),
}


def persona_key(role: str) -> str:
    r = role.lower()
    if any(k in r for k in ["founder", "ceo"]):
        return "founder"
    if "cto" in r:
        return "cto"
    if any(k in r for k in ["platform", "infra", "devops", "sre"]):
        return "platform"
    if any(k in r for k in ["vp", "head of", "director"]):
        return "vp"
    return "engineer"


OBJECTIONS = {
    "hyperscaler": ("We already have credits or commits with our cloud.",
                    "Ask what they actually run, then compare the bill. Railway says moves off AWS and GCP often cut cost meaningfully."),
    "paas": ("We're fine where we are, just a bit pricey.",
             "Find the specific wall: cold starts, worker limits, or no private networking. Offer to deploy one service as a test."),
    "other": ("We're not sure we're ready to move.",
              "Suggest one non-critical service as a trial so nothing has to move at once."),
}


def build(req, tri, look) -> dict:
    p = PERSONAS[persona_key(req.role)]
    host = req.current_host.lower()
    fam = "hyperscaler" if any(x in host for x in ["aws", "gcp", "google", "azure", "kubernetes", "k8s"]) else (
        "paas" if any(x in host for x in ["heroku", "render", "fly", "vercel", "digitalocean", "supabase"]) else "other")
    obj, handle = OBJECTIONS[fam]
    stage = ("Solo or very early" if req.team_size < 5 else "Early team" if req.team_size < 15
             else "Scaling" if req.team_size < 50 else "Established")
    return dict(
        person=dict(
            summary=f"{req.name}, {req.role or 'role unknown'} at {req.company}.",
            priorities=p["cares"][:2],
            open_with=f"Start from what they wrote: \"{req.message[:110]}{'…' if len(req.message) > 110 else ''}\"",
        ),
        persona=dict(label=p["label"], cares=p["cares"], ask=p["ask"]),
        company=dict(
            snapshot=f"{stage}, {req.team_size} people, {tri.workload} on {req.current_host or 'unknown hosting'}, about ${req.monthly_spend:,}/mo.",
            angle=(f"Looks like {look['customer']} did a year ago ({look['similarity']}% match). {look['story']}" if look else ""),
            behind=tri.behind_the_question,
            objection=obj,
            handle=handle,
        ),
        drafted_by="template",
    )

"""Lookalike matching: which of today's top customers did this request look like a year ago?

Same idea Rahul described on Tank Talks (take top customers, look at them
12 months back, find new signups that resemble them), run on fictional data.
"""

from __future__ import annotations

# Fictional top customers, described as they looked 12 months ago, plus where they are now.
TOP_CUSTOMERS = [
    dict(name="Northbeam Labs", then_team=6, then_spend=400, then_host="Heroku", workload="AI agents",
         asks=[], now_spend=38000, story="Agent startup that moved off Heroku after its seed, now runs 140 services."),
    dict(name="Ferro Finance", then_team=30, then_spend=6500, then_host="AWS", workload="Data",
         asks=["SSO", "SOC 2"], now_spend=52000, story="Fintech that came for cost savings and stayed for preview environments."),
    dict(name="Loomwork", then_team=12, then_spend=1800, then_host="Render", workload="Background jobs",
         asks=[], now_spend=21000, story="Background job platform that outgrew Render's workers."),
    dict(name="Helix Care", then_team=70, then_spend=12000, then_host="Azure", workload="Web and API",
         asks=["HIPAA BAA", "SLA"], now_spend=64000, story="Health platform that signed Enterprise for the BAA."),
    dict(name="Patchwise", then_team=40, then_spend=3900, then_host="Kubernetes on AWS", workload="Web and API",
         asks=[], now_spend=27000, story="Platform team that retired its Kubernetes cluster in a quarter."),
    dict(name="Quill & Ink", then_team=2, then_spend=150, then_host="Vercel", workload="AI agents",
         asks=[], now_spend=9000, story="Two founders shipping with coding agents, grew 60x in a year."),
]


def _band(n: int, edges: list[int]) -> int:
    return sum(1 for e in edges if n >= e)


def _host_family(h: str) -> str:
    h = h.lower()
    if any(x in h for x in ["aws", "gcp", "google", "azure", "kubernetes", "k8s"]):
        return "hyperscaler"
    if any(x in h for x in ["heroku", "render", "fly", "vercel", "digitalocean", "supabase"]):
        return "paas"
    return "other"


def match(team: int, spend: int, host: str, workload: str, asks: list[str]) -> dict:
    """Return the closest top customer, a 0-100 similarity, and the traits they share."""
    best = None
    for c in TOP_CUSTOMERS:
        pts, shared = 0, []
        if c["workload"] == workload:
            pts += 35
            shared.append(f"Same workload: {workload}")
        tb_a, tb_b = _band(team, [5, 15, 40]), _band(c["then_team"], [5, 15, 40])
        if tb_a == tb_b:
            pts += 20
            shared.append("Similar team size")
        elif abs(tb_a - tb_b) == 1:
            pts += 10
        sb_a, sb_b = _band(spend, [250, 1000, 3000, 8000]), _band(c["then_spend"], [250, 1000, 3000, 8000])
        if sb_a == sb_b:
            pts += 25
            shared.append("Similar spend")
        elif abs(sb_a - sb_b) == 1:
            pts += 12
        if _host_family(host) == _host_family(c["then_host"]):
            pts += 10
            shared.append({"hyperscaler": "Came from a hyperscaler", "paas": "Came from another PaaS", "other": "Similar hosting"}[_host_family(host)])
        common = set(asks) & set(c["asks"])
        if common:
            pts += 10
            shared.append("Asked for " + ", ".join(sorted(common)))
        pts = min(pts, 95)  # a rules-based match is never a perfect one
        if best is None or pts > best["similarity"]:
            best = dict(customer=c["name"], similarity=pts, shared=shared, story=c["story"],
                        then_spend=c["then_spend"], now_spend=c["now_spend"])
    return best

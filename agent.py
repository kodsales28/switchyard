"""Claude writes the reply and the call prep when ANTHROPIC_API_KEY is set.

One call per arrival, made the first time someone opens it, then cached.
Without a key, the template versions from triage.py and prep.py stay in place.
"""

from __future__ import annotations

import json
import os

import httpx

MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")


def enabled() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


PROMPT = """You are helping the first Startups account executive at Railway, a developer cloud \
(deploy apps, databases and agents from a repo without managing servers). Railway sells honestly: \
say what it does, say what it doesn't, then stop talking. No hype.

An inbound demo request came in. Using only the facts below, write call prep and a first reply.
Do not invent facts about the company beyond what is given. Where you infer, say "likely".

Request:
- Person: {name}, {role}
- Company: {company}, {team_size} people
- Hosting today: {current_host}, about ${monthly_spend}/mo
- Timeline: {timeline}
- Message: {message}

Triage already done:
- Track: {route} (next step: {next_step})
- Workload: {workload}
- Enterprise asks: {asks}
- Closest lookalike among top customers a year ago: {look}

Return only JSON with exactly these keys:
{{
 "reply_subject": "short subject",
 "reply_body": "under 110 words, plain and human, one clear next step, sign off as 'Kyle'",
 "person": {{"summary": "one sentence", "priorities": ["2-3 items"], "open_with": "how to open the call, one sentence"}},
 "persona": {{"label": "persona name", "cares": ["3 items"], "ask": ["2-3 discovery questions"]}},
 "company": {{"snapshot": "one sentence", "angle": "why Railway fits, one or two sentences",
             "behind": ["the question behind their question, 1-2 items"],
             "objection": "most likely objection", "handle": "how to handle it honestly"}}
}}"""


def run(req, tri, look) -> dict | None:
    if not enabled():
        return None
    prompt = PROMPT.format(
        name=req.name, role=req.role or "unknown", company=req.company, team_size=req.team_size,
        current_host=req.current_host or "unknown", monthly_spend=req.monthly_spend, timeline=req.timeline or "unknown",
        message=req.message, route=tri.route, next_step=tri.next_step, workload=tri.workload,
        asks=", ".join(tri.asks) or "none",
        look=f"{look['customer']} ({look['similarity']}% match: {', '.join(look['shared']) or 'loose match'}). {look['story']}" if look else "none",
    )
    resp = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": 1200, "messages": [{"role": "user", "content": prompt}]},
        timeout=45,
    )
    resp.raise_for_status()
    text = "".join(b.get("text", "") for b in resp.json().get("content", []))
    start, end = text.find("{"), text.rfind("}")
    data = json.loads(text[start:end + 1])
    data["drafted_by"] = "claude"
    return data

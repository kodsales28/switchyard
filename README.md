# Switchyard

A small app that scores every inbound demo request, routes it, tags the workload, and drafts the first reply, so a seller only spends time where a human changes the outcome.

Concept by Kyle O'Donnell for the Railway AE, Startups role. Not a Railway product. Every company and person in `sample_data.py` is made up.

## What it does

For each request it shows:

- **Score (0-100)** with the reasons behind it: hosting spend, team size, migration source, timeline, seniority, enterprise asks, and AI/agent workloads.
- **Route**
  - *Enterprise* (loop in Rahul) when they ask for SSO, SOC 2, a BAA or an SLA and spend past the Business Class line (about $5K/mo), or spend more than $10K/mo.
  - *Demo* for a score of 45 or more.
  - *Self-serve* otherwise, with a template link and a check-in two weeks later.
- **Workload tag:** Agents / AI, Data-heavy, Compute-heavy, Memory-heavy, or Web / API.
- **Question behind the question:** what an ask like SSO or an SLA usually means, so the first call goes to the real issue.
- **Lookalike:** the closest of six fictional top customers as they looked a year ago, with a match percentage and what they share.
- **Call prep:** the person, their persona and the company, including the likely objection and how to handle it.
- **Draft reply:** a plain template. If `ANTHROPIC_API_KEY` is set, Claude writes the reply and the call prep the first time a request is opened, then caches them. This is optional and the app works without it.

Pages: `/` is the arrivals board. Click a row for the detail, or use **New arrival** to score a request live. `GET`/`POST /api/arrivals` and `POST /api/triage` return JSON. `/health` is the health check.

The design rules are in `BRAND.md`.

## Run it locally

```
pip install -r requirements.txt
python main.py
```

Then open http://localhost:8000

## Deploy on Railway (browser only)

1. Create a new GitHub repo and upload these files.
2. In Railway, go to **New Project → Deploy from GitHub repo** and pick the repo.
3. Railway detects Python and starts it with `python main.py`. The app reads `$PORT`.
4. Under **Settings → Networking**, generate a public domain.
5. Optional: add `ANTHROPIC_API_KEY` under **Variables** for Claude-written drafts.

## Tuning

All rules live in `triage.py`, including the thresholds, keywords and reply templates.

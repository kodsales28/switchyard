# Switchyard brand guide

Switchyard is a concept tool styled to sit next to Railway's own internal products. It uses colors from Railway's site so it feels at home next to their tools. It never uses Railway's logo or wordmark, and it never presents itself as an official Railway product.

## Name

Railway names its tools after the railroad: Central Station (support and community), Railway Station (the ops hub that runs the blog, docs and forum), Railpack (the builder), Railway Metal (their own hardware) and Business Class (the support tier).

**Switchyard** follows that pattern. A switchyard is where cars are sorted and sent onto the right track, which is exactly what this tool does with inbound requests.

Vocabulary used in the UI:

| Concept | Word in the UI |
|---|---|
| Route | Enterprise, Demo, Self-serve |
| A new request | Arrival |
| The queue | Arrivals |

Keep the metaphor to the name. No train puns in the copy, and no dot separators.

## Color

Dark mode, built from colors on railway.com.

| Token | Hex | Use |
|---|---|---|
| Canvas | `#131d2b` | Page background, the main panel |
| Surface | `#1a2132` | Sidebar, card header bands, modal |
| Border | white at 10% | Hairlines, 1px only |
| Text | `#eef0f5` | Primary text |
| Text secondary | `#a9b0bf` | Contact lines, supporting text |
| Text muted | `#727b8e` | Column labels, times |
| Accent | `#641fe6` | Primary button, selected row, score bars |
| Accent light | `#8b5cf6`, `#a98bff` | Active tab underline, +points, where thin purple needs contrast |
| Enterprise tag | `#564083` with `#e7ddff` | Enterprise route |
| Demo tag | `#173b2a` with `#8be3ac` | Demo route |
| Self-serve tag | `#262f42` with `#c3c9d6` | Self-serve route |

Rules:
- Purple carries action and the top route. Green only marks Demo.
- No gradients. Borders do the separation work, not shadows.

## Type

| Role | Font | Size and weight |
|---|---|---|
| UI and body | Inter | 14px, 400 to 600 |
| Column labels | IBM Plex Mono | 11px, 500, uppercase |

Numbers use tabular figures so columns line up.

## Shape and spacing

- 4px grid. Common steps are 4, 8, 12, 16, 24 and 28px.
- Radius is 8px for inputs and buttons, 10px for cards, and fully round for tags.
- Every table row is 60px. Names and titles stay on one line.
- Spend is always written as `$14,000/mo`.

## Voice

Plain, short and honest, the way Railway writes its changelog. Say what the tool does and what it doesn't do.

- Yes: "Scored on spend, team size, timeline and what they asked for."
- No: "AI-powered lead intelligence to supercharge your pipeline."

## Guardrails

- No Railway logo, wordmark or train glyph.
- Every screen carries the footer: "Concept by Kyle O'Donnell for the Railway AE, Startups role. Not a Railway product. Sample data is fictional."
- Sample companies and people are made up and use `.example` email domains.

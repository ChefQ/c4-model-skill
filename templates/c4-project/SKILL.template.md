---
name: c4-project
description: <PROJECT NAME> project layer for the global c4-model skill — where this project's C4 architecture diagrams live, the canonical names of its people, systems and containers, where the truth lives in its code, and project-specific diagram rules. Use together with c4-model whenever drawing or explaining <PROJECT NAME>'s architecture, writing a spec or implementation plan, or after a change to its containers, data stores, external services, deployment, or auth/payment flows.
---

<!--
TEMPLATE — copied from the global c4-model skill (templates/c4-project/SKILL.template.md)
to <repo>/.claude/skills/c4-project/SKILL.md.
Fill every <…> from the actual repo, delete sections that truly don't apply, and remove
this comment. Never invent facts to fill a slot: write "unknown — see Open questions".
-->

# C4 project layer: <PROJECT NAME>

This layer **adds to** the global `c4-model` skill (C4 rules, spec format, renderer,
walkthrough template). Read the global SKILL.md first, then this. This file holds only what is
specific to <PROJECT NAME>. If something here contradicts a C4 rule from the global skill,
flag it to the owner instead of following it silently.

Renderer: `python3 ~/.claude/skills/c4-model/scripts/c4_render.py <spec>.c4.json`
Preview: `python3 ~/.claude/skills/c4-model/scripts/c4_preview.py <file>.drawio.svg -o <tmp>.png`

## 1. The project in one paragraph

<What the system does, for whom, and its stage (prototype / private beta / live with real
users / takes payments). This decides how much rigour the diagrams need.>

**Who reads these diagrams:** <e.g. the owner, who is technical but doesn't read all the
code; teammates; investors…>. Pitch the walkthroughs at that reader.

## 2. Where diagrams live

- **Living architecture** (how production is today): `<docs/architecture/c4/>`, index +
  walkthroughs in `<docs/architecture/c4/README.md>`.
- **Plan-specific** (a change, shown with new/changed/removed): `<a diagrams/ folder next
  to the plan>`, named `<PlanName>-<view>.c4.json`.
- **Living set** (keep current): <Context · Container · Deployment (prod) · key flows: …>

| Diagram | File stem | Status |
| --- | --- | --- |
| System Context | `<project>-context` | <done / to do> |
| Container | `<project>-containers` | <…> |
| Deployment — Live | `<project>-deployment-live` | <…> |
| Deployment — Development | `<project>-deployment-dev` | <…> |

## 2b. Deployment environments

One Deployment diagram per environment (C4 book Ch. 8). Record each environment once here so
every diagram and plan uses the same facts.

| Environment | Where it runs (outermost node → inner) | Stand-ins for real services | How it's started / deployed | Evidence |
| --- | --- | --- | --- | --- |
| Live | <e.g. Google Cloud europe-west1 → Cloud Run → …> | none | <deploy command / CI> | `<path>` |
| Development (local) | <e.g. developer laptop → Docker / emulators → …> | <e.g. Firebase emulators, local Postgres, mock email> and why | <command> | `<path>` |
| <Staging / preview> | <…> | <…> | <…> | `<path>` |

## 3. Model registry — one name per thing, in every diagram

C4 is one model with many views. Reuse these ids and names exactly; add new rows when
something new appears (and say where the evidence is).

| id | Name | Type | Technology | Status | Evidence (path) |
| --- | --- | --- | --- | --- | --- |
| `<id>` | <Name> | person / system / container / … | <tech> | live / planned | `<path>` |

## 4. Where the truth lives in this repo

Ground every box and arrow in these before drawing:
- Deploy / hosting config: `<firebase.json, Dockerfile, terraform/, k8s/, vercel.json…>`
- Entry points of each running app: `<…>`
- Data stores and schemas: `<…>`
- Outside services and their clients/SDKs: `<…>`
- Existing architecture / plan docs: `<…>`
- Status sources (what's actually live vs. planned): `<release notes, deploy docs, README sections…>`

## 5. Project rules for diagrams

- <e.g. Anything touching money, sign-in, personal data or secrets gets a Dynamic diagram
  with its failure paths (retries, duplicate webhooks, fakes).>
- <e.g. Honesty rule: nothing invented; unverified = say so; designed-not-built = planned.>
- <Project naming, colour or grouping conventions, if any.>

## 6. Project glossary

Reuse in every spec's `glossary` so terms are explained the same way everywhere.

| Term | Meaning (plain English) |
| --- | --- |
| <ACRONYM> | <…> |

## 7. Open questions

Facts the diagrams depend on that aren't settled yet. Ask the owner; update when answered.

- <…>

## 8. Refinement log

- <YYYY-MM-DD> — Project layer created from the global template.

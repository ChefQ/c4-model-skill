---
name: c4-model
description: Draw and explain software architecture with the C4 model (System Context, Container, Component, Dynamic and Deployment diagrams) as editable draw.io diagrams (.drawio.svg) embedded in Markdown, each with a plain-English "how to read this" walkthrough. Use whenever writing or updating a spec, implementation plan, design doc or architecture doc; when the owner asks how something works, what talks to what, where data or money flows, or asks for a diagram/visual/architecture picture; and after any change that adds or alters a container, data store, external service, deployment target, or an auth/payment flow. On first use in a project, creates that project's c4-project layer from the template. Also use when the owner sends notes or screenshots from the C4 book (record them in references/book-notes.md).
---

# C4 model diagrams (global skill)

## Why this skill exists

The owner builds large systems with AI agents writing most of the code. They need to
**understand** each system, especially before it goes public or takes real money, not just
trust that it works. Code is for the agent; these diagrams are for the owner. Every diagram
therefore comes with words that teach: what it shows, how to read it, where it lives in the
code, and what can go wrong.

The C4 model (c4model.com, Simon Brown) gives the shared grammar: four levels of zoom —
**Context → Containers → Components → Code** — plus **Dynamic** (a flow, step by step) and
**Deployment** (where things physically run). Read `references/c4-reference.md` before your
first diagram in a session; it has the definitions, the notation rules and the 21-point review
checklist. `references/book-notes.md` holds the owner's notes from the C4 book and **outranks**
everything else in this skill.

## Two layers

| Layer | Where | Holds |
| --- | --- | --- |
| **Global** (this skill) | `~/.claude/skills/c4-model/` | C4 rules, spec format, renderer, walkthrough template, book notes, the project template. Same for every project. |
| **Project** | `<repo>/.claude/skills/c4-project/SKILL.md` | One project's specifics: where its diagrams live, its model registry (canonical ids and names), where the truth lives in its code, its own rules, glossary and open questions. Refined over time. |

Precedence: book notes > project layer (for project conventions) > this file's defaults. A
project layer may add or tighten rules; if it contradicts a C4 rule, flag it to the owner.

## Step 0 — find or create the project layer

1. Look for `<repo root>/.claude/skills/c4-project/SKILL.md`. If present, read it now and
   follow it alongside this file.
2. If absent, **create it** before drawing anything:
   - Copy `templates/c4-project/SKILL.template.md` (in this skill folder) to
     `<repo root>/.claude/skills/c4-project/SKILL.md`. That path is shared by every agent
     the owner uses (Claude Code, Codex, Antigravity…), so one layer serves them all.
   - Survey the repo (deploy config, entry points, data stores, outside-service clients,
     existing docs) and fill every section. Unknowns go in **Open questions**, never invented.
   - Seed the model registry with what you're about to draw; set the living-set table.
   - Put the project name in the frontmatter `description`, and add a refinement-log line.
   - Tell the owner in one or two lines that the layer was created and what's in Open questions.
3. Keep refining it: whenever you learn a project fact that the next diagram will need (a
   new container, a naming decision, an answered question), update the layer in the same change.

## Output format: `.drawio.svg`

One file that is both an image and an editable diagram:
- Embeds in Markdown with `![Title](x.drawio.svg)` → renders in VS Code preview, Markdown
  Preview Enhanced and GitHub.
- Opens as an editable draw.io diagram (VS Code "Draw.io Integration" extension, or draw.io
  desktop) with draw.io's C4 "Edit Data" fields (c4Name, c4Type, c4Technology, c4Description).

Source of truth is the `.c4.json` spec beside it (diffable, reviewable). The renderer is pure
Python stdlib; draw.io itself is not needed. Worked examples, all of one fictional Bookshop so
you can see the zoom levels line up: `examples/example-context.c4.json` (System Context),
`examples/example-containers.c4.json` (Container, in the style of the C4 book's Figures 4-1 to
4-6) and `examples/example-deployment-live.c4.json` (a live Deployment diagram in the style of
Figure 8-9).

## Which diagrams to make

| Situation | Make |
| --- | --- |
| Implementation plan / spec | A **Container** diagram of the affected system with `status` `new`/`changed`/`removed` marking the delta. A **Dynamic** diagram for each important runtime flow the plan adds or changes. A **Deployment** diagram for each environment whose hosting/infra changes. A **Component** diagram only for a container the plan substantially (re)builds. A **Context** diagram only if a new kind of user or external system appears. |
| Anything touching **money, auth, personal data, or secrets** | Always a **Dynamic** diagram of the flow, including the failure/verification steps (webhook verification, idempotency, retries). |
| Owner asks "how does X work?" | Smallest diagram that answers it: usually Dynamic for "what happens when…", Container for "what are the pieces". |
| Reality changed (new service, data store, provider, region) | Update the project's **living set** in the same change. |
| New project, nothing drawn yet | Context first, then Container. Stop there unless asked. |
| Going live, an incident, or "where does X run?" | The **Live Deployment** diagram first: it's the one people need in an emergency. Then one per other environment that matters (Development/local, Staging). |

Don't draw Code-level diagrams by hand; don't draw a level nobody asked about. A focused
diagram that's understood beats a complete one that isn't.

## Workflow

Paths below are relative to this skill folder (`~/.claude/skills/c4-model/`).

1. **Ground every box in the repo**, using the project layer's "where the truth lives" list.
   Never invent a box, protocol or provider. Designed-but-not-running → `planned`. Unsure →
   say so in the walkthrough (and add it to the layer's Open questions) rather than guess.
2. **Reuse the model.** Read the project's existing `.c4.json` specs and the layer's model
   registry. The same thing keeps the **same `id` and `name`** in every diagram. New things get
   a new registry row.
3. **Write the spec** (`references/spec-format.md`). Title = "<Type> diagram for <scope>".
   Every element: name, type, description; containers/components: technology. Every arrow: a
   specific label that reads source → label → target, plus protocol between containers. Every
   non-obvious acronym in `glossary` (reuse the project glossary).
4. **Render and lint:**
   ```bash
   python3 ~/.claude/skills/c4-model/scripts/c4_render.py path/to/x.c4.json
   ```
   Errors block rendering (missing title/description/technology, vague labels, bad ids). Fix
   warnings too unless there's a stated reason.
5. **Look at it before anyone else does:**
   ```bash
   python3 ~/.claude/skills/c4-model/scripts/c4_preview.py path/to/x.drawio.svg -o <temp dir>/x.png
   ```
   Then view the PNG (Claude Code: `Read` it; other agents: open/view the image). Check:
   overlapping labels/lines, arrows crossing boxes, cramped text, anything you couldn't trace
   with a finger. Fix with `pos`, `w`, `route`, `mid`, `label_at`, `label_dx/dy`; re-render;
   look again. Never hand over a diagram you haven't seen.
6. **Run the review checklist** (c4-reference.md §4). The renderer covers most items; confirm
   by eye that labels match arrow direction (#16) and element sizes carry no hidden meaning (#14).
7. **Embed it with the walkthrough** (template below) in the plan / doc.

## Container diagrams: the rules that matter most (book Ch. 4; detail in c4-reference.md §2b)

- **What, not where.** Technology = what it's built with ("Python 3.12, Flask", "PostgreSQL
  database schema", "Firestore", "S3 bucket"). Hosting (Cloud Run, Cloud Functions, Neon,
  Firebase Hosting, Docker, regions, CDNs, firewalls, API gateways) goes on the Deployment
  diagram. The renderer warns about these words.
- **Draw the system boundary** around the containers, and **repeat the Context diagram's people
  and outside systems** so the two diagrams line up.
- **Container or outside system?** If we decide what's stored inside it (a bucket, a database
  schema), it's a container even when a cloud provider runs it. If we only call its API (email,
  SMS, payments, AI models), it's an outside software system.
- **Descriptions:** apps say what they're responsible for; data stores say what they hold.
- **Arrows between containers carry the protocol** (JSON/HTTPS, SQL/TLS, Firestore SDK).
- **A browser app is loaded from somewhere:** "Static content [Directory]" (folder shape)
  —Delivers→ the app, and the person "Loads … from" it.
- **Use it as a design review.** For each arrow ask "can this actually work?" A browser app
  pointing straight at a data store must say how access is authenticated and authorised (e.g.
  security rules). If it can't, put a backend in between. The renderer asks this.
- Server-side apps use `shape: "server"` (the book's ">_" mark).

## Deployment diagrams: the rules that matter most (book Ch. 8; detail in c4-reference.md §2a)

- **One environment per diagram** (`"environment"` is required). Live and Development get
  separate diagrams. The title names the environment.
- **Keep the Container diagram environment-neutral.** Docker, Kubernetes, regions and load
  balancers go on Deployment diagrams. The renderer warns when they leak onto a Container diagram.
- **Nodes are *where*, containers are *what*.** A Docker container, a JVM, a cloud region, a
  managed service (Cloud Run, Cloud SQL) and a browser are all deployment nodes. A container
  keeps its name and technology from the Container diagram in every environment; the node shows
  what it runs on there, including stand-ins (an emulator, MinIO, a mock email service).
- **Infrastructure nodes** (DNS records, load balancers, firewalls, network bridges) are things
  the environment *uses*: `type: "infra"`, drawn as ellipses, and they may have arrows.
- **Outside systems appear as instances** where this environment's copy lives (the provider's
  sandbox, a mock, the live service).
- **Show** instance counts (`instances`), organisational groups (`boundary: "group"`), private
  links (`private: true`), and each environment's real protocol (HTTP locally, HTTPS live).
- **Walkthrough extras:** why each stand-in was chosen (cost, internet access, data leaks), and
  what was left out (image registry, availability zones, subnets).

## Dynamic and Code diagrams: the rules that matter most (book Ch. 7 + 6; detail in c4-reference.md §2d, §2c)

- **One feature per Dynamic diagram, and only the elements that feature uses.** The renderer
  flags boxes with no arrows.
- **One level per diagram, as small as possible.** Don't show components of one container
  calling components of another, and never another system's components: draw that container or
  system as one box. The renderer warns.
- **Not too many steps.** Over 15, split the flow (renderer warns; the threshold is ours). Show
  branches as `3a`/`3b` with the condition in the label ("If the payment failed: …").
- Our numbered boxes-and-arrows style is the book's **collaboration diagram**, the author's own
  preference. A sequence diagram shows the same information.
- **Code diagrams: almost never.** They're for engineers only, the IDE generates them on demand,
  and the book draws one only for the most complicated component or to show a pattern others
  must copy. One component per diagram, showing only what tells the story. Not for the owner;
  the renderer warns on `kind: "code"`.
- **Titles name the zoom path:** "Component diagram for <System> — <Container>", "Code
  diagram for <System> — <Container> — <Component>".

## The walkthrough (required under every diagram)

```markdown
### <Diagram title>

![<Diagram title>](diagrams/<name>.drawio.svg)

<sub>Source: [`<name>.c4.json`](diagrams/<name>.c4.json) · open the .drawio.svg in VS Code to edit · As of YYYY-MM-DD</sub>

**What this shows.** One or two plain sentences: the question this diagram answers.

**How to read it.** 3–7 bullets that walk the arrows in a sensible order, in everyday words.
For Dynamic diagrams, use the numbered steps table the renderer prints, then add a sentence
per step that isn't obvious.

**Why each box exists** (Container diagrams; one line per container, the decision behind it,
as the book does: "a backend, because the browser must not reach the core system directly").

**Where it lives in the code.**
| Box | Code / config |
| --- | --- |

**What can go wrong / what to watch** (required for money, auth, personal data; optional
otherwise): the failure modes the design handles, and how.

**Not shown.** What was deliberately left out and which diagram has it.
```

Write for the owner: technical enough to be precise, plain enough to read without the code.
Define terms the first time; prefer "the API checks the password" over "gate middleware
validates the credential".

## Hand edits in draw.io

The owner may tweak a `.drawio.svg` in draw.io. Re-rendering from the spec **overwrites**
that. Before re-rendering a diagram you didn't just generate, check `git diff`/`git log` on the
`.drawio.svg`; if it was hand-edited, port the change into the spec (positions, wording) or ask.

## Learning loop (the owner is reading the C4 book)

When the owner sends notes, photos or screenshots from the book:
1. Read them carefully; record each point in `references/book-notes.md` with its source.
2. Decide what it changes: a rule here, a definition in c4-reference.md, the spec format, the
   project template, or the renderer (`scripts/c4_render.py`: a new element type, legend
   wording, a new lint).
3. Make the change **in this global skill** (not in a project layer, unless the note is
   project-specific), add a changelog line in book-notes.md, and offer to re-render affected
   diagrams in the current project.
4. Tell the owner what changed because of their note.
5. Screenshots belong in this skill's `book/<ChapterN>/` folder (move them there if the owner
   dropped them elsewhere). `book/` is git-ignored and never committed: this folder is a
   PUBLIC git repo and the pages are copyrighted. When the owner asks, commit and push the
   rule changes only (book-notes, SKILL.md, references, renderer, examples).

This folder is the single shared copy: Codex and other agents link to it rather than copy
it (see `SETUP-OTHER-AGENTS.md`), so an improvement here reaches all of them.

## Known limits (v1)

- Layout is manual on a grid (`pos`); the renderer routes elbow arrows and staggers fans but
  doesn't avoid every crossing — the preview step catches the rest.
- Our SVG approximates draw.io's look; when opened in draw.io, its own C4 shapes re-render
  slightly differently (same content).
- No Code-level (class/ER) diagrams; use a Mermaid `classDiagram`/`erDiagram` in Markdown if
  ever truly needed (book Ch. 6: rarely, one component, only what tells the story).
- Dynamic diagrams are collaboration-style (numbered arrows), the style the book's author
  prefers; there's no sequence-diagram layout.

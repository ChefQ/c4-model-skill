# Notes from the C4 book (owner-supplied)

The owner is reading the C4 model book and sends notes, photos and screenshots. This file is
where they land, so the skill improves as the reading progresses.

**Rules**
- The owner's screenshots live in this repo's `book/` folder, one subfolder per chapter
  (`book/Chapter8/`, `book/Chapter6-7/`, …). New chapters go there too, whichever project the
  owner is working in. `book/` is git-ignored and must NEVER be committed: the repo is public
  and the pages are copyrighted. It exists only on the owner's machine.
- Record each note with its source (chapter / section / page, or "screenshot sent
  YYYY-MM-DD"). Paraphrase; keep any verbatim quote short (a phrase, not a passage), and
  never reproduce a whole figure: this file is public.
- **Book notes outrank** `c4-reference.md` (website-derived) and the defaults in `SKILL.md`.
  When a note changes how diagrams should be made, ALSO update the rule where it is applied
  (SKILL.md, c4-reference.md, spec-format.md, or `c4_render.py` itself) and add a changelog line.
- If a note conflicts with an existing rule, write the conflict down here and say which
  wins; don't silently overwrite.

## Notes

### Chapter 6 — Code Diagram (whole chapter, pp. 100–106, Figures 6-1 and 6-2; screenshots in `book/Chapter6-7/`, sent 2026-12-29)

**What the book says (paraphrase)**
- *Intent:* the structure of the code in **one component**. How is it split into code-level
  building blocks? Which are publicly exported (its contract) and which are internal? How
  large and complicated is it?
- *Scope:* a single component. Whole-application UML class diagrams "rarely" work: thousands of
  boxes, useful to nobody. The key is to **limit their scope**.
- *Content:* the language's building blocks (classes/interfaces in packages/namespaces). For
  OOP languages use a UML class diagram; otherwise invent your own way. Caution: show only as
  much as tells the story, not every property and method, especially when reverse-engineering.
- *Why:* "very few reasons". The code answers the intent questions and the author rarely draws
  these. Useful to summarise large/complicated components or to show **how a pattern works**.
- *Audience:* engineers building/maintaining the software; "far too much for other audiences".
- *Recommended?* Not for existing software: the detail is in the code and IDEs generate
  diagrams **on demand**. Only for the most important or complicated components. C4 defines the
  level for **traceability** from system down to code (Ch. 11).
- *Example (Fig 6-1, hand-drawn UML):* "Code view: Internet Banking System—Backend—Core Banking
  System adapter". A package frame; a public interface CoreBankingSystemAdapter; a
  package-protected CoreBankingSystemAdapterImpl that "Initializes and pools" 1..20
  CoreBankingSystemConnection objects; Request/Response interfaces with a
  BankAccountsRequest/BankAccountsResponse pair. Simplified (no auth or error handling) but
  enough to guide engineers adding further calls with the same request/response pattern.
- *Fig 6-2:* an IntelliJ IDEA export of the same package: available on demand, but it shows too
  much by default, so configure it to hide irrelevant properties and methods.

**What we changed because of it**
1. `c4_render.py`: `kind: "code"` now warns (engineers only, rarely worth hand-drawing, no UML
   class shapes here; use Mermaid `classDiagram` or an IDE export, one component, story-only).
2. `c4-reference.md` §2c added; §2 table row rewritten. Title rule: name the zoom path
   (System — Container — Component).
3. `SKILL.md`: "Dynamic and Code diagrams" rules; known-limits wording.

### Chapter 7 — Dynamic Diagram (FIRST HALF ONLY: pp. 108–111, Figures 7-1 and 7-2; same folder, sent 2026-12-29)

**What the book says (paraphrase)**
- Most diagrams describe static structure, but software runs. Dynamic diagrams show what
  happens at runtime for **individual features**.
- *Intent:* a feature uses only a **subset** of the static elements; show only those.
- *Scope:* varies with the story, from software systems collaborating on a business capability
  down to code elements inside a component. **Constrain it as far as possible.** Resist showing
  components in one container interacting with components in another, particularly across
  software systems (rationale in Ch. 11).
- *Content:* **instances** of elements interacting. Use UML **sequence** diagrams
  (participants left to right, timeline top to bottom; guard conditions, loops and lifeline
  events allowed if they add value) or UML **collaboration/communication** diagrams (free-form
  boxes and arrows, numbered lines). Same information; the author prefers collaboration
  ("visually simpler and easier to draw, especially on a whiteboard"). Either works "provided
  you're not trying to show too many collaborations".
- *Why useful:* static diagrams summarise elements across levels but don't show how one feature
  works in isolation.
- **Not yet received:** the rest of the chapter after p. 111 (Audience, Recommended?, Example,
  Summary). Apply those when the owner sends them.

**What we changed because of it**
1. `c4_render.py`: a dynamic diagram over 15 steps warns (the 15 is ours, the book gives no
   number); components from more than one container, or external components, warn.
2. `c4-reference.md` §2d added (marked partial). `SKILL.md` rules list. `spec-format.md`: branch
   numbering `3a`/`3b` with a condition in the label.

**Book vs our rules:** none conflict. Our collaboration-style renderer is the author's preferred
style, so no sequence-diagram layout was added.

### Chapter 4 — Container Diagram (whole chapter, Figures 4-1 to 4-7; screenshots in `book/Chapter4/`, sent 2026-12-14)

**What the book says (paraphrase)**
- *Intent:* five questions. How is the system split into apps and data stores? What does each
  do? What are the main technology choices? How do they communicate? **As an engineer, where
  do I write code to add a feature?**
- Say "very little (ideally nothing)" about deployment: cloud environments, servers,
  Kubernetes, Docker, load balancers, firewalls, API gateways, failover. These vary by
  environment, so they belong on Deployment diagrams (Ch. 8), one per environment.
- *Scope:* one software system. *Content:* people, software systems, containers, and the
  boundary of the system zoomed into. Repeat the Context diagram's people and systems "to
  provide continuity": the same story told in more detail.
- Container info: name, technology, description. Description = responsibilities (apps) or the
  entities, tables, files and objects stored (data stores). In up-front design, write what you
  know: a shortlist ("MySQL or PostgreSQL") or the general kind ("relational database schema").
- Draw a box for the system boundary. Arrows are one-way, with a description and the primary
  protocol (JSON/HTTP, SOAP/HTTP, gRPC). Line style may show sync (solid) vs async (dashed).
- *Why:* shows what gets built, deployed and operated; makes technology explicit; shows
  communication; **lets you review a design before building it.** Writing technology on the
  boxes forces "is this implementable?" The workshop story: a "UI reads from database" design
  looks fine until it says React and MySQL. Then you ask how a browser app reaches MySQL, and
  who authenticates that connection.
- *Audience:* architects and engineers; also ops/support (bridges the Dev–Ops gap, with the
  Deployment diagrams), QA (performance testing), compliance teams and architecture review
  boards (risk reviews, threat modelling), and non-technical product owners (which containers
  will a feature change?). Recommended for all teams.
- *Worked example (Internet Banking System), built up step by step with a reason for each
  container:*
  - "UI" [JavaScript and Angular] single-page app.
  - "Static content" [Container: Directory] (HTML, CSS, JS) with "Loads the UI from" and
    "Delivers". It's labelled a directory rather than nginx or a CDN, so each environment can
    serve it differently.
  - "Backend" [Java and Spring Boot] with a JSON/HTTP API, because the browser mustn't reach
    the Core Banking System over the public internet. Java was chosen because the bank already
    uses it.
  - "Database" [MySQL database schema] for credentials, because changing the off-the-shelf
    core system is costly.
  - "Statement store" [Amazon Web Services S3 bucket] to cache PDF statements, because of slow
    lookups for older transactions.
- **S3 is a container but Simple Email Service is a software system:** SES is a service we just
  use through a stable API. The S3 bucket is "an integral part" of the system, because we
  control the objects, their organisation and format, "despite being hosted elsewhere".
- Key (Fig 4-7): boundary (dashed), S3 bucket shape, directory (folder), relational schema
  (cylinder), server-side app (">_" mark), single-page app (browser window), person, software
  system, relationship (dashed arrow). Title: "Container view: Internet Banking System".

**What we changed because of it**
1. `c4_render.py`:
   - new `server` shape (box with the ">_" mark; also in the draw.io file and the key);
   - the hosting-words warning now also catches firewalls, API gateways, failover, CDN, nginx,
     Cloud Functions, Firebase Hosting, App Engine, Heroku, Vercel and Netlify;
   - new warning for a container diagram with no system boundary;
   - new warning when a browser app points straight at a database, bucket or queue without
     saying how access is secured (words like rules, auth, token, signed, IAM, policy or
     credential in the arrow's label or technology satisfy it).
2. `c4-reference.md`: new §2b (Container diagrams in depth). §1's managed-services line
   replaced by the book's "who controls what's inside" test. §2 audience row widened. §4 gets
   extra Container questions.
3. `SKILL.md`: "Container diagrams: the rules that matter most". Walkthrough template gains
   **"Why each box exists"**, modelled on the book giving a reason for every container.
4. `spec-format.md`: the `server` shape, data-store descriptions, "product name OK when it is
   the technology", and the secured-access convention for browser → data store arrows.
5. New example `examples/example-containers` (Bookshop, in the style of Figs 4-1 to 4-6). The
   context example gained the Warehouse System so all three Bookshop examples agree.

**Book vs our rules:** the book draws every relationship dashed in print. We keep solid for
synchronous and dashed for asynchronous calls, as the book itself suggests. Its title style is
"Container view: X"; ours is "Container diagram for X". Both name the type and scope, so
there's no conflict.

### Chapter 8 — Deployment Diagram (whole chapter, Figures 8-1 to 8-10; screenshots in `book/Chapter8/`, sent 2026-12-14)

**What the book says (paraphrase)**
- *Intent:* show how **instances** of software systems and containers are deployed onto the
  infrastructure of **one deployment environment** (development, test, staging, live). Loosely
  based on the UML deployment diagram.
- *Scope:* normally one software system per diagram; relax only when several systems you own
  share the same infrastructure.
- *Elements:* container instances, software system instances, **deployment nodes** (where an
  instance runs: physical, virtualised/IaaS, Docker, a server environment such as a DB or
  app server; nestable) and **infrastructure nodes** (things the environment *uses*: DNS,
  routers, load balancers, firewalls).
- *Why:* container diagrams pick up deployment detail (Docker, Kubernetes pods, AWS/Azure/
  Google Cloud) that's true only of live. Environments differ (the backend runs in a local JVM
  in dev and in Docker on AWS in live), so it's confusing to show both on one diagram:
  **one deployment diagram per environment**.
- *Audience:* as for container diagrams (architects, engineers, ops/support). *Recommended:*
  yes, for all teams; the **live** one especially, because it's needed fast during incidents.
- *Development example, built in 7 steps (Figs 8-1 to 8-7):* WAN ⊃ developer laptop ⊃ JVM ⊃
  Backend; then Web browser ⊃ UI (plain HTTP on localhost avoids local TLS certificates); then
  Docker ⊃ nginx ⊃ Static content —Delivers→ UI; then Docker ⊃ MySQL 8.4 ⊃ Database schema;
  then Docker ⊃ **MinIO** ⊃ "Statement store [Container: AWS S3 bucket]" (chosen over a real
  bucket because of cost, the need for internet access, and the risk of leaking data); then
  Docker ⊃ "Mock Simple Email Service" ⊃ "Amazon SES [Software system]" (a mock built by another
  team that logs emails instead of sending them); then "Big bank data center" ⊃ server
  corebanking-dev ⊃ "Core Banking System [Software system]", an opaque dependency: "all I need
  to know… is that I can point my backend… to corebanking-dev".
- *Key (Fig 8-8, 8-10):* distinct container shapes (S3 bucket, directory folder, relational
  schema cylinder, server-side app ">_", single-page app browser window), deployment node,
  **group** (dotted box), **infrastructure node** (ellipse), software system, relationship,
  and a **solid arrow for "via private network connection"**.
- *Live example (Fig 8-9):* Customer's computer ⊃ Web browser ⊃ UI; Cloudflare group ⊃ DNS
  service ⊃ CNAME infrastructure nodes (ib.bigbank.com —Is an alias for→ the static-content S3
  bucket node; ib-api… —Is an alias for→ the load balancer, which —Forwards API requests to→
  the backend); AWS group ⊃ eu-west-1 region ⊃ S3 bucket node, load balancer, Fargate ⊃ Docker
  **x1..10** ⊃ JVM ⊃ Backend, RDS ⊃ MySQL ⊃ Database, S3 ⊃ Statement store, Amazon SES
  instance; the AWS Direct Connect "network bridge" infrastructure node; Big Bank group ⊃ data
  center ⊃ corebanking-live. Protocols move from HTTP (dev) to HTTPS (live). Deliberately left
  out: the Docker image registry (ECR) and availability zones ("nothing preventing you from
  adding these… subnets, network zones").

**What we changed because of it**
1. Deployment diagrams now **require `environment`**; the title should name it. Applied in
   `c4_render.py` (lint), SKILL.md, spec-format.md.
2. **Container diagrams stay environment-neutral:** the renderer warns when Docker, Kubernetes,
   pods, EC2, Fargate, Cloud Run, VMs, regions, availability zones, load balancers or subnets
   appear on one.
3. **Infrastructure nodes are ellipses** and may have arrows; **deployment nodes may be arrow
   ends** on deployment diagrams (e.g. "Is an alias for" a bucket node).
4. New: `instances` on nodes (renders **x1..10**), `private: true` arrows (thick dark line,
   in the key), a `bucket` shape for object storage (distinct from `folder` = directory),
   `via` waypoints to route an arrow around the outside (the "Delivers" arrow).
5. Guidance (c4-reference.md §2a): the four elements; Docker = node; the "Delivers" pattern;
   **stand-ins keep the container's identity and change only the node** (MinIO for S3,
   emulators); outside systems as per-environment instances (mock / dev / live); groups for
   organisations; per-environment protocols; say what's left out; build step by step.
6. Project template gained **§2b Deployment environments** (where each environment runs, its
   stand-ins and why); the first project's layer filled it in from its repo.
7. New worked example: `examples/example-deployment-live.c4.json` (Bookshop, Fig 8-9 style).

**Notation difference, kept on purpose:** the book draws ordinary relationships **dotted** and
the private-network one **solid**. Ours: ordinary = thin solid, asynchronous = dashed, private
network = thick dark solid. C4 leaves notation free as long as the key explains it.

**Book vs our rules:** the book's figures drop element descriptions "to work around the
constraints of print media". We keep requiring descriptions: the C4 notation rules still ask
for them, and our diagrams aren't printed.

<!-- Template:
### <topic> — <chapter/page>
- What the book says (paraphrase):
- What we change because of it:
- Applied in: SKILL.md §… / c4_render.py … / not yet
-->

## Changelog (skill revisions)

- 2026-11-27 — v1. Skill created from c4model.com (abstractions, diagram types, notation,
  review checklist, FAQ) + draw.io's C4 shape library conventions. JSON spec →
  `.drawio.svg` renderer with built-in checklist lint, auto key + glossary, status
  overlays (new/changed/removed/planned) for implementation plans. First diagram:
  a project's System Context diagram.
- 2026-11-29 — Split into a **global** skill (`~/.claude/skills/c4-model/`: rules, renderer,
  book notes, template) and **per-project layers** (`<repo>/.claude/skills/c4-project/SKILL.md`),
  created from `templates/c4-project/SKILL.template.md` by Step 0 on first use. Added a neutral
  worked example (`examples/example-context`) and `SETUP-OTHER-AGENTS.md` for Codex/Antigravity.
- 2026-12-14 — Chapter 8 (Deployment Diagram) applied; see the Ch. 8 note above for the full
  list. Renderer: required `environment`, Container-diagram deployment-term warning, infra
  ellipses, node arrow ends, `instances`, `private`, `bucket`, `via`. Docs: c4-reference §2a,
  SKILL.md deployment rules, spec-format, template §2b. New example
  `examples/example-deployment-live`. Reaches Codex (`~/.codex/skills/c4-model`) and
  Antigravity (`~/.gemini/config/skills/c4-model`) automatically: both are symlinks to this folder.
- 2026-12-14 — Chapter 4 (Container Diagram) applied; see the Ch. 4 note above. Renderer:
  `server` (">_") shape, wider hosting-words list, missing-boundary and unsecured
  browser → data store warnings. Docs: c4-reference §2b, SKILL.md container rules +
  "Why each box exists", spec-format. New example `examples/example-containers`.
- 2026-12-29 — Chapter 6 (Code) and the first half of Chapter 7 (Dynamic) applied; see notes
  above. Renderer: code-diagram warning, dynamic >15 steps warning, cross-container components
  warning. Docs: c4-reference §2c/§2d, SKILL.md Dynamic/Code rules, spec-format.
- 2026-12-30 — The skill became its own git repo, published at github.com/ChefQ/c4-model-skill
  (README, .gitignore, `~` paths in the setup prompt, no project names in these notes). Book
  screenshots moved from a project folder into `book/`, which is git-ignored (local only).

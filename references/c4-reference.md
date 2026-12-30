# C4 model reference (distilled from c4model.com and the C4 book)

Sources: https://c4model.com (Simon Brown), read 2026-11-27; the C4 book ("The C4 Model: Visualizing Software Architecture"), chapters the owner has shared (Ch. 4, 6, 7 (first half) and 8 so far). Paraphrased; short quotes only.
Where the owner's notes from the C4 book (`book-notes.md`) disagree with this file, **the book
notes win** — record the conflict there.

## 1. The abstractions (the "C4" = Context, Containers, Components, Code)

A **software system** is made of one or more **containers**; each container holds
**components**; components are implemented by **code**. **People** use software systems.
C4 is "abstraction-first": agree what the boxes *mean* before arguing about how they look.

| Abstraction | What it is | Not this |
| --- | --- | --- |
| **Person** | A human user: an actor, role, persona or named individual. | — |
| **Software system** | The highest level: something that delivers value to its users. Usually one team owns and can see inside it, often one repo, often deployed together. Includes the system you are describing *and* the systems it depends on / that depend on it. | Not a product domain, bounded context, business capability or team. |
| **Container** | An **application or a data store**: something that must be *running* for the system to work. A runtime boundary around executing code or stored data. Examples: server-side web app, single-page app running in the browser, mobile/desktop app, batch job or script, serverless function, database (schema), blob store/bucket, file system. | **Not Docker.** Not a JAR/DLL/module/package (those organise code *inside* a container). |
| **Component** | A grouping of related functionality behind a well-defined interface, inside one container. All components of a container run in the same process; **components are not separately deployable** — the container is the unit of deployment. | Not necessarily a folder, package or namespace. |
| **Code** | Classes, interfaces, functions, objects, database tables that implement a component. | — |

Clarifications worth remembering:
- **Container or outside system? Ask who controls what's inside** (book Ch. 4). The book's
  Internet Banking System uses two AWS services and models them differently. The S3 bucket is a
  **container** because the team decides what objects go in it, how they're organised and their
  format, so it's an integral part of the system "despite being hosted elsewhere". Simple Email
  Service is a **software system** because the team only calls its API and doesn't need to know
  how it works. The same test puts a hosted Postgres schema (Neon), a Firestore database or a
  Storage bucket you fill on the container diagram, and email/SMS/payment/AI APIs outside it.
- A server that renders mostly static HTML is one container; if it ships a substantial
  JavaScript/Flutter single-page app, the browser app and the server are **two** containers.
  On a Deployment diagram they're joined by a "Delivers" relationship (§2a).
- **A Docker container is a deployment node**, never a C4 container (§2a).
- **Message queues/topics:** model each queue or topic as its own container (it is a data
  store), *or* show the hop with a "via" in the relationship label. **Do not** draw "the
  message bus" as one container — that's explicitly called incorrect.
- **Microservices:** owned by one team → each service is a group of containers (API +
  its database) inside one software system. Owned by separate teams → promote each service to
  its own software system (Conway's law).
- "Database" is ambiguous (server? schema? the data?). Say which you mean.
- Infrastructure (Firebase, Google Cloud, a CDN) is **where things run** → belongs on a
  **Deployment** diagram, not on a Context diagram as an "external system" — unless the
  system really calls it as a service (e.g. an email/SMS API).

## 2. The diagrams

| Diagram | Scope | Shows | Audience | Recommended? |
| --- | --- | --- | --- | --- |
| **System Landscape** | An organisation / all our systems | People + software systems | Everyone | Yes, for orgs with many systems |
| **System Context** | One software system | The system in the middle; the people and other systems it talks to. **No technology detail.** | Everyone, incl. non-technical | **Yes** |
| **Container** | One software system | Its containers, their technology, how they talk; plus the people/systems they connect to | Architects and engineers; also ops/support, testers, compliance/review boards, and product owners checking what a feature changes (see §2b) | **Yes, all teams** |
| **Component** | One container | Its components; plus the containers/people/systems they connect to | Architects, developers | Only if it adds value |
| **Code** | One component | Its code-level building blocks (classes and interfaces in packages; for non-OOP languages, your own way); UML class diagram for OOP | Engineers only ("far too much for other audiences") | Rarely: only the most important/complicated components, or to show a pattern (§2c) |
| **Dynamic** | One feature / use case / flow | Instances of elements interacting at runtime, numbered in order, at **one** level (systems, containers, components or code) | Anyone | Sparingly: for important or complicated flows (§2d) |
| **Deployment** | One software system × **one** environment (dev, test, staging, live) | Container instances and software system instances inside nested deployment nodes; infrastructure nodes (DNS, load balancer, firewall) | Same as Container: architects, engineers, ops/support | **Yes, all teams**, Live/production above all (see §2a) |

- You **don't need all levels**. Context + Container diagrams are enough for most teams.
- A Container diagram says little about deployment (replication, failover, load balancers):
  that's the Deployment diagram's job, one per environment.
- Dynamic diagrams can be drawn as numbered boxes-and-arrows (collaboration style) or as a
  sequence diagram — same information.
- C4 covers **static structure**. Workflows, state machines and data models are supplemented
  with other notations (sequence/state/ER diagrams).

## 2a. Deployment diagrams in depth (C4 book, Chapter 8; outranks the website)

**Intent.** Show how *instances* of the software systems and containers from the static model
are deployed onto the infrastructure of **one deployment environment** (development, test,
staging, live). Loosely based on the UML deployment diagram.

**Scope.** Normally **one software system** per diagram. Relax this only when several systems
you're responsible for share the same infrastructure. Never mix environments: a backend that
runs in a local Java runtime on a laptop in development and in Docker on AWS in live gets **two
diagrams**. Title: "Deployment diagram for <System> — <Environment>" (the book writes
"Deployment view: <System>—<Environment>").

**Why bother.** Container diagrams tend to collect deployment detail (Docker, Kubernetes pods,
AWS/Azure/Google Cloud). That detail usually describes only the live environment, so it
misleads about every other one. Keep the **Container diagram environment-neutral** and move
deployment detail here.

**Audience and priority.** The same as for Container diagrams: architects, engineers,
operations and support. Recommended for every team. The **Live/production** diagram matters
most, because people need it fast during an incident.

**The four elements**

| Element | What it is | Examples |
| --- | --- | --- |
| **Deployment node** | Where an instance runs: infrastructure you deploy software **into**. Nest them to show a hierarchy. | Physical server or device; a VM or IaaS server; a Docker container; a server environment (database server, Java EE/IIS server, a JVM, nginx); a cloud region; a managed service (Cloud Run, Fargate, RDS); a developer laptop; the bank's WAN; a web browser |
| **Infrastructure node** | Something the environment **uses** but you don't deploy into. Drawn as an ellipse; can be the source or target of arrows. | DNS records (CNAMEs), load balancers, routers, firewalls, a private network bridge (AWS Direct Connect) |
| **Container instance** | An instance of a container from the Container diagram, inside the node it runs on. Same name, same technology. | "Backend [Container: Java and Spring Boot]" inside "Java virtual machine" |
| **Software system instance** | An instance of a system you depend on, inside the node where *this environment's* copy runs. Treat it as an opaque box: you only need to know where to point. | "Core Banking System" on server corebanking-dev; "Amazon SES" inside a mock-SES Docker node |

**Patterns from the chapter**
- **Build it step by step.** Start from the outermost nodes (network → laptop), add one
  container at a time, then the outside systems, then the key.
- **Docker is a node.** "Database server container [Deployment node: Docker container]" ⊃
  "Database server [Deployment node: MySQL 8.4]" ⊃ "Database [Container: MySQL schema]".
- **Browser apps:** "Static content [Container: Directory]" in the web-server node
  **—Delivers→** "UI" in the "Web browser" node. In live, the static content can sit in an S3
  bucket node behind a CDN.
- **Stand-ins in non-live environments.** The **container keeps its identity**; the node shows
  the substitute. Example: "Statement store [Container: Amazon S3 bucket]" runs on
  "[Deployment node: MinIO]" in development. Choosing the stand-in is a real decision with
  trade-offs (cost, internet access, leaking data), so put the reason in the walkthrough.
- **Outside systems per environment:** a mock (a mock SES that logs emails instead of sending
  them) or the provider's own dev instance (corebanking-dev). Show them as software system
  instances in their node.
- **DNS and routing are visible:** "ib.bigbank.com [Infrastructure node: DNS CNAME]" **—Is an
  alias for→** the static-content S3 bucket node; "ib-api…" → load balancer → **Forwards API
  requests to** the backend.
- **Scaling:** an instance count on a node, e.g. **x1..10** on the backend's Docker node.
- **Groups** (dotted boxes) mark organisational boundaries: Cloudflare, AWS, the bank.
- **Special connections get their own line style,** explained in the key. The book's example is a
  solid arrow for traffic "via private network connection" (AWS Direct Connect).
- **Protocols differ per environment** (HTTP on localhost in dev, which avoids local TLS
  certificates; HTTPS in live). Write each environment's real protocol; don't copy the
  container diagram.
- **State what you left out** (the Docker image registry, availability zones, subnets, network
  zones). You may add those details when they matter.
- **Give each kind of container its own shape** and put them in the key: bucket (S3), folder
  (directory), cylinder (relational schema), terminal ">_" (server-side app), browser window
  (single-page app); plus deployment node, group, infrastructure node, software system,
  relationship, private-connection arrow.
- Too busy? Split by feature, functional area or use case — each diagram one part of the
  same story at the same level of abstraction.

## 2b. Container diagrams in depth (C4 book, Chapter 4; outranks the website)

**Intent.** Answer five questions: how is the system split into applications and data stores?
What is each one responsible for? What are the main technology choices (languages, products)?
How do they talk to each other? **As an engineer, where do I write code to add a feature?**

**No deployment detail.** A Container diagram should say "very little (ideally nothing)" about
cloud environments, servers, Kubernetes, Docker, load balancers, firewalls, API gateways or
failover. These differ between development, test and live, so they go on one Deployment
diagram per environment (§2a). The renderer flags these words on Container diagrams.

**Scope and content.** One software system. Four kinds of element: people, software systems,
containers, and the **boundary** of the system being zoomed into. Draw the boundary (a dashed box
around the containers); the renderer warns if it is missing. **Repeat the people and outside
systems from the System Context diagram** so the two diagrams tell the same story at two
levels of detail.

**What each container says**
- *Name*, *technology* (what it's built with), and a *description*.
- Description of an **application** = its responsibilities. Description of a **data store** =
  what it holds (entities, tables, files, objects), e.g. "User account information, access
  logs, etc.", "Bank account statements rendered as PDF files".
- In up-front design you may not know the exact product yet. Write what you know: a shortlist
  ("MySQL or PostgreSQL") or the general kind ("relational database schema"). When documenting
  a system that exists, be exact. The book writes "MySQL database schema" and "Amazon Web
  Services S3 bucket": a product name is fine when it **is** the technology (S3, Firestore,
  PostgreSQL). It isn't fine when it's only where the thing is hosted (Cloud Run, Cloud
  Functions, Neon, Firebase Hosting).

**Relationships.** One-way arrows with a description ("Makes API requests to", "Reads from
and writes to") and the primary protocol ("JSON/HTTP", "XML/HTTPS", "MySQL protocol", "AWS S3
API/HTTP", "gRPC"). Container-to-container arrows usually cross a process or network boundary,
so the protocol is worth stating. The book suggests solid lines for synchronous and dashed for
asynchronous calls, which is our default.

**Why it's useful.** It shows what must be built, deployed and run. It makes the technology
choices visible, shows how the containers communicate, and lets people **review a design
before building it**. Writing the technology on each box forces the "is this buildable?"
question. The book's example is a workshop group that draws "UI reads from database". Once the
group writes "React" and "MySQL" on the boxes, the obvious next questions are: how does a React
app in a browser reach MySQL, and who authenticates that connection? The renderer asks the same
question whenever a browser app points straight at a data store.

**Audience.** Architects and engineers first. The book also names:
- **operations and support staff**, who learn what they run (best when paired with the
  Deployment diagrams);
- **testers**, especially for performance testing;
- **compliance teams and architecture review boards**, as the basis for risk reviews and
  **threat modelling**;
- **non-technical product owners**, who ask which containers a feature will change as a sanity
  check. Our `status` overlays (new/changed/removed) exist for this.

**Patterns from the chapter (Figures 4-1 to 4-7)**
- **Build it up one decision at a time:** the context elements around an empty boundary, then
  one container per step, each with the reason it exists. Ours: the walkthrough's "Why each box
  exists" list.
- **A browser app is loaded from somewhere.** Draw the files as "Static content [Container:
  Directory]" (folder shape) with "Loads the UI from" from the person and "Delivers" to the
  single-page app. Don't call it "nginx" or "CDN": a directory lets each environment serve it a
  different way (§2a).
- **A backend exists for a reason.** The single-page app can't call the Core Banking System
  directly because that would expose it to the public internet. So a backend sits between them,
  secured with firewalls, routers and network zones in live. Say why a hop exists.
- **Shapes by container kind, all in the key:** dashed boundary; bucket (object storage);
  folder (directory); cylinder (relational database schema); **>_ mark** (server-side
  application, our `shape: "server"`); browser window (single-page app); person; software
  system; relationship.
- **Title** names type and scope. The book writes "Container view: Internet Banking System";
  we write "Container diagram for Internet Banking System".

**Recommended?** Yes, for all engineering teams.

## 2c. Code diagrams (C4 book, Chapter 6)

**Intent.** The structure of the code inside **one component**: how it breaks down into
code-level building blocks, which of them are public (the component's contract) and which are
internal, and how big and complicated it is.

**Scope: one component, never a whole application.** A UML class diagram of a whole app with
thousands of classes "is not particularly useful to anybody". Limiting the scope is what makes
class diagrams work.

**Content.** The building blocks your language has. In Java/C# that's classes and interfaces
in packages/namespaces, and a UML class diagram works well. For other languages, "invent your
own way" (for Python: modules, classes and functions). **Include only what tells the story**:
not every property and method. This matters most when reverse-engineering from existing code.

**Why, and how often.** The author rarely draws them: the code itself answers these questions,
and IDEs generate class diagrams **on demand**. They're worth drawing only for (a) summarising
a large, complicated component, or (b) showing **a pattern other engineers should follow**. The
book's example (Fig 6-1) is a Core Banking System adapter: a public interface, a
package-protected implementation that "Initializes and pools" 1..20 connections, and a
request/response class pair per call type, so engineers know how to add the next call.
C4 defines this level mainly for **traceability** from system to code (the book covers this in
Ch. 11).

**Generated vs hand-drawn.** An IDE export (Fig 6-2) shows too much by default; configure it to
hide the properties and methods that don't explain the feature.

**Title** names the full zoom path: "Code view: Internet Banking System—Backend—Core Banking
System adapter". Ours: "Code diagram for <System> — <Container> — <Component>". Component
diagrams likewise: "Component diagram for <System> — <Container>".

**For this skill:** code diagrams are not for the owner. Our renderer has no UML class shapes and
warns on `kind: "code"`. If an engineer audience needs one, use a Mermaid `classDiagram` in the
Markdown or an IDE export, scoped to one component.

## 2d. Dynamic diagrams (C4 book, Chapter 7; first half read so far)

**Intent.** Static diagrams show every element and relationship, but one feature uses only a
**subset** of them at runtime. A dynamic diagram shows how one feature works by showing **only
the elements used to deliver it**. The renderer flags elements with no arrows.

**Scope** depends on the story: from software systems collaborating for a business capability
down to code elements inside one component. **Constrain it as far as possible.** Resist showing
components of one container interacting with components of another container, especially when
those containers belong to different software systems (the book covers why in Ch. 11). Show the
other container or system as a single box instead. The renderer warns about this.

**Content.** *Instances* of elements interacting at runtime, drawn in either of two
interchangeable styles:
- **Sequence diagram:** participants left to right, time top to bottom, horizontal arrows in
  order. UML extras (guard conditions, loops, creation/destruction) are fine "if you find they
  add value".
- **Collaboration (communication) diagram:** free-form boxes and arrows with numbered lines.
  The author prefers this one, "visually simpler and easier to draw". It's what our renderer
  draws (`order` on each arrow).

Either works "provided you're not trying to show too many collaborations". Our renderer warns
above 15 steps (our number, not the book's). In collaboration style, show branches with step
numbers like `3a`/`3b` and a condition in the label ("If the payment succeeded: …").

**Why useful.** The static diagrams summarise the elements at each level but don't let you see
how one feature works on its own. Dynamic diagrams do.

*Not yet read:* the rest of Ch. 7 (audience, recommendation, worked example, summary).

## 3. Notation rules

C4 is notation-independent; the test is "can this diagram stand on its own and be mostly
understood without someone narrating it?"

**Diagram**
- A **title** naming type and scope: "Container diagram for Internet Banking System".
- A **key/legend** explaining every shape, colour, border style, line style and arrowhead.
- Every acronym/abbreviation understandable by every reader, or explained in the key.

**Elements** — always four pieces of text: **name**, **type** (`[Person]`,
`[Software System]`, `[Container: tech]`, `[Component: tech]`), **technology** (required for
containers and components), and a **short description** of its responsibility.

**Relationships**
- Every line is **one-directional** and **labelled**.
- The label states intent and must read correctly in the arrow's direction
  (source → label → target): "Reads judgment text from", not "data".
- **Avoid vague single words** like "Uses".
- Container-to-container arrows state the **technology/protocol** (HTTPS/JSON, SQL/TLS, gRPC).
- Arrow direction may show dependency *or* data flow — pick one per diagram and keep labels
  consistent with it. Default here: **dependency / who initiates** ("calls", "reads from").

**Colour and shape** are not mandated. Keep them consistent within and across diagrams, and
readable in black-and-white and for colour-blind readers (never rely on colour alone — our
status styles also change border width/dash).

## 4. Review checklist (answer each Yes before handing a diagram over)

General: 1. Has a title? 2. Diagram type clear? 3. Scope clear? 4. Has a key/legend?

Elements: 5. Every element named? 6. Type (level of abstraction) of every element clear?
7. What every element does clear? 8. Technology of every element clear (where applicable)?
9. All acronyms understood? 10. All colours explained? 11. All shapes explained? 12. All
icons explained? 13. All border styles explained? 14. All element sizes meaningful/explained?

Relationships: 15. Every arrow labelled with its intent? 16. Label matches the direction?
17. Technology of every relationship clear (where applicable)? 18. Acronyms understood?
19. Colours explained? 20. Arrowheads explained? 21. Line styles explained?

`c4_render.py` enforces 1, 4, 5, 6, 7, 8 (containers/components), 15, part of 9/18 (acronym
scan against the glossary), and auto-generates the key for 10–13, 19–21. It also warns on these
book rules: hosting words on a Container diagram, a Container diagram without its system
boundary, a browser app pointing straight at a data store without saying how access is secured,
a deployment diagram without one named environment, a code diagram (Ch. 6), a dynamic
diagram over 15 steps, and a dynamic diagram showing components from more than one container
(Ch. 7).

Container diagrams, extra questions (book Ch. 4): Are the Context diagram's people and systems
repeated? Does each data store's description say what it holds? Could someone answer "where do
I write code to add feature X?" from it? Is each odd-looking hop explained (why a backend sits
between the app and that system)? **14 and 16 need a
human/Claude read** — e.g. a hub box widened only to fit arrows; say so if it matters.

## 5. Keeping diagrams current

Rate of change differs by level: Context ≈ very slow, Container ≈ slow, Component ≈
frequent, Code ≈ constant (so don't hand-draw code diagrams). Diagrams that rot are worse than
none — keep the living set small (Context, Container, Deployment, a few key Dynamic flows) and
update it in the same change that alters reality.

## 6. Tooling notes

The site's guidance for choosing a tool: who authors it, who reads it, diagram vs model,
drag-and-drop vs diagrams-as-code, lives in git next to the code, diffable in pull requests,
open format. Modelling tools (e.g. Structurizr) keep **one model, many views** so a renamed
element changes everywhere; drawing tools (draw.io) don't. Our compromise: JSON specs in git
(diffable) → `.drawio.svg` (viewable in Markdown, editable in draw.io), with the discipline
that **the same element keeps the same id and name in every spec**.

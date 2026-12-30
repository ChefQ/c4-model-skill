# `.c4.json` spec format (input to `scripts/c4_render.py`)

One spec = one diagram. JSON (Python stdlib, no YAML dependency). Worked examples
(in this skill folder), all of one fictional Bookshop: `examples/example-context.c4.json`,
`examples/example-containers.c4.json` (book-style container diagram, Ch. 4) and
`examples/example-deployment-live.c4.json` (book-style live deployment diagram, Ch. 8). Each project's real specs live where its project layer says.

```jsonc
{
  "kind": "container",                 // landscape | context | container | component | dynamic | deployment
  "title": "Container diagram for Bookshop",               // REQUIRED: type + scope (component: "… for <System> — <Container>")
  "subtitle": "What changes in the wallet plan. As of 2026-11-27.",  // optional, 1–2 sentences
  "environment": "Live",              // REQUIRED for kind=deployment (one diagram per environment)
  "glossary": { "OTP": "One-time password: …" },        // every non-obvious acronym used anywhere
  "elements": [ … ],
  "relationships": [ … ]
}
```

## Elements

| Field | Applies to | Meaning |
| --- | --- | --- |
| `id` | all | Stable kebab/snake id. **Reuse the same id+name for the same thing in every diagram.** |
| `type` | all | `person`, `system`, `container`, `component`, `infra` (infrastructure node: drawn as an ellipse; DNS record, load balancer, firewall, network bridge), `boundary`, `node` (deployment node) |
| `name` | all | Short name shown in bold. |
| `description` | all except boundary/node | One or two sentences. Apps: what it's responsible for. Data stores: **what it holds** ("Books, customers and orders", "PDF receipts for every order"). |
| `technology` | container, component (required); node, infra (recommended) | Container: what it's built with (`Dart, Flutter web`, `Python 3.12, Flask`, `PostgreSQL database schema`, `Firestore`, `Cloud Storage bucket`). A product name is fine when it *is* the technology; not when it's only the host. Keep hosting out of Container diagrams (it's the node's technology on a Deployment diagram: `Google Cloud Run`, `Neon Postgres 16`); the renderer warns. Not decided yet? Write the shortlist or the kind ("MySQL or PostgreSQL", "relational database schema"). |
| `pos` | all except boundary/node | `[row, col]` on a grid (1 col ≈ 330 px, 1 row ≈ 270 px). Fractions allowed (`[1.35, 2.5]`). This is the element's **centre**. |
| `external` | person, system, container, component | `true` = not ours (grey). |
| `shape` | container mostly | `box` (default), `server` (the book's ">_" mark: a server-side app, API, backend or job), `database` (cylinder), `queue` (horizontal cylinder), `browser` (window chrome = runs in the user's browser), `folder` (a directory of files, e.g. built static content), `bucket` (an object-storage bucket: S3, Cloud Storage, Firebase Storage), `hexagon` (microservice API) |
| `status` | all | `live` (default), `new`, `changed`, `removed`, `planned` — see below |
| `w`, `h` | optional | Override size in px (e.g. widen a hub box so many arrows fit). Height auto-grows with text. |
| `contains` | boundary, node | List of ids inside it (may include nested boundaries/nodes). The box auto-sizes around them. |
| `boundary` | boundary | `system` (default), `container`, `enterprise`, `group` — the `[type]` line on the boundary label. On Deployment diagrams use `group` for organisational boundaries (Cloudflare, Google Cloud, our own premises). |
| `instances` | node | Instance count or scaling range shown bottom-right, e.g. `"1..10"` → **x1..10**. |

### Status — how a plan shows what it changes

| status | Look | Use in |
| --- | --- | --- |
| `live` | normal | Things that exist and run in production today |
| `new` | thick green border | Implementation plans: added by this change |
| `changed` | thick amber border | Implementation plans: modified by this change |
| `removed` | red dashed, faded | Implementation plans: deleted by this change |
| `planned` | dashed, faded | Living docs: decided/designed but not built or not live |

Relationships take `status` too. The key only lists statuses actually used.

## Relationships

| Field | Meaning |
| --- | --- |
| `from`, `to` | Element ids. Never a boundary. A deployment `node` may be an end **only on deployment diagrams** (e.g. a DNS record "Is an alias for" a bucket node). Arrow points from → to. |
| `label` | **Required, specific, reads source → label → target**: "Reads judgment text from". Single words / "Uses" are rejected. |
| `technology` | Protocol/tech, e.g. `HTTPS/JSON`, `SQL over TLS`, `MCP over HTTPS`. Warned if missing between containers/components. When a `browser` container points straight at a data store (`database`/`bucket`/`queue`), say how access is secured here, e.g. `Firestore SDK, security rules` or `signed URLs over HTTPS`; otherwise the renderer warns (book Ch. 4). |
| `order` | **Dynamic diagrams: required.** Step number (`1`, `2`, `3a`…). Rendered as "1. label"; the renderer also prints a Markdown steps table. Branches: `3a`/`3b` with the condition in the label ("If the payment failed: refunds the hold in"). Over 15 steps → warning: split the flow (book Ch. 7). |
| `async` | `true` → dashed line (fire-and-forget, queued, webhook). |
| `private` | `true` → thick dark line: traffic via a private network connection (VPN, AWS Direct Connect, VPC peering). |
| `status` | as above |

### Layout knobs (use after looking at the preview)

| Field | Effect |
| --- | --- |
| `route` | `"vertical"` (leave/enter top-bottom) or `"horizontal"` (left-right). Default picks by the gap between boxes. |
| `mid` | 0–1: where an elbow arrow turns (default 0.5, auto-staggered for fans). |
| `label_at` | `"source"`, `"target"`, `"middle"`: which segment of an elbow carries the label (default: the less crowded end). |
| `label_dx`, `label_dy` | Nudge the label in px. |
| `via` | List of `[row, col]` grid points the arrow must pass through, e.g. `[[3, -0.6], [0, -0.6]]` to run up the outside of the diagram (the book's "Delivers" arrow). The label goes on the longest segment. |

## Layout recipe

- **Context:** people on row 0; the system (widened, `"w": 480–560`) at row ~1.35; external
  systems on row ~2.75. Things that call *in* go above, things it calls go below, peers to the side.
- **Container:** people row 0; containers inside a `boundary` (the system) in rows 1–2; data
  stores (cylinders) on the lowest row of the boundary; external systems outside the boundary
  on the far row/column.
- **Dynamic:** lay the participants left→right in the order they first act; numbers do the rest.
- **Deployment** (see `examples/example-deployment-live.c4.json`): set `environment`. Users'
  devices on row 0 (Device ⊃ Web browser ⊃ the browser app); DNS/CDN `infra` ellipses in a
  provider `group` next; then the cloud `group` ⊃ region `node` ⊃ one `node` per hosting service
  ⊃ the container instance; outside systems in their own `group` and `node` to the side.
  Containers keep their ids, names and technology from the Container diagram; the **node**
  says where and how it runs (`Google Cloud Run`, `Docker container`, `MinIO`). Use `via` to run
  the "Delivers" arrow around the outside.
- Keep a diagram to roughly **≤ 15 elements**. Busier → split by feature/flow.
- An arrow between two boxes in the same row/column renders straight; offset ones bend once.

#!/usr/bin/env python3
"""Render a C4 diagram spec (*.c4.json) into an editable, Markdown-embeddable *.drawio.svg.

The output is ONE file that is both:
  * a plain SVG image  -> shows inline in VS Code's Markdown preview, Markdown Preview
    Enhanced and GitHub via  ![Title](path/to/x.drawio.svg)
  * a draw.io diagram  -> the full mxGraph model is embedded in the <svg content="...">
    attribute, so the "Draw.io Integration" VS Code extension (hediet.vscode-drawio) or
    draw.io desktop opens it as an editable diagram using draw.io's own C4 shapes and
    "Edit Data" fields (c4Name / c4Type / c4Technology / c4Description).

The spec is the source of truth. Re-rendering overwrites hand edits made in draw.io.

Pure standard library (Python 3.9+). No draw.io install needed.

Usage:
  python3 c4_render.py SPEC.c4.json [SPEC2.c4.json ...]   # writes SPEC.drawio.svg next to each
  python3 c4_render.py SPEC.c4.json -o out.drawio.svg      # single spec, explicit output
  python3 c4_render.py SPEC.c4.json --check                # lint only (C4 review checklist)

Exit status: 0 = rendered (warnings may be printed), 1 = spec errors (nothing written).
See ../references/spec-format.md for the spec format.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

# --------------------------------------------------------------------------------------
# Visual constants
# --------------------------------------------------------------------------------------
FONT = "Helvetica, Arial, sans-serif"
COL_W, ROW_H = 330, 270          # grid pitch: pos [row, col] -> centre (col*COL_W, row*ROW_H)
PAD = 12                         # inner text padding
BOUNDARY_PAD = 28
BOUNDARY_LABEL_H = 46
MARGIN = 30

# Colours chosen for WCAG-AA contrast with their text colour (white unless stated).
PALETTE = {
    "person":        {"fill": "#0B3D6E", "stroke": "#072A4D", "text": "#FFFFFF", "sub": "#DCE8F5"},
    "person_ext":    {"fill": "#5E5868", "stroke": "#45404D", "text": "#FFFFFF", "sub": "#ECE8F0"},
    "system":        {"fill": "#1560A8", "stroke": "#0D4580", "text": "#FFFFFF", "sub": "#E3EEF9"},
    "system_ext":    {"fill": "#6B6577", "stroke": "#4F4A59", "text": "#FFFFFF", "sub": "#F0EDF3"},
    "container":     {"fill": "#1F74AD", "stroke": "#155785", "text": "#FFFFFF", "sub": "#E6F1FA"},
    "container_ext": {"fill": "#6B6577", "stroke": "#4F4A59", "text": "#FFFFFF", "sub": "#F0EDF3"},
    "component":     {"fill": "#A9D4F2", "stroke": "#4F93C4", "text": "#0B2540", "sub": "#163A5C"},
    "component_ext": {"fill": "#D9D5DE", "stroke": "#8C8496", "text": "#26222B", "sub": "#3C3742"},
    "infra":         {"fill": "#FFFFFF", "stroke": "#7A7A7A", "text": "#1F1F1F", "sub": "#3D3D3D"},
}
BOUNDARY_COLOURS = {"stroke": "#555555", "text": "#222222", "sub": "#444444"}
NODE_COLOURS = {"stroke": "#6E6E6E", "text": "#222222", "sub": "#444444", "fill": "#FAFAF7"}
EDGE_COLOUR = "#5A5A5A"
EDGE_TEXT = "#2B2B2B"
PRIVATE_COLOUR = "#1F1F1F"   # thick solid arrow: via a private network connection

# Status overlays — how an implementation plan shows what it changes.
STATUS = {
    "live":    None,
    "new":     {"stroke": "#1B7F3B", "width": 4, "dash": None, "opacity": 1.0,
                "legend": "New: added by this change"},
    "changed": {"stroke": "#C98A00", "width": 4, "dash": None, "opacity": 1.0,
                "legend": "Changed: modified by this change"},
    "removed": {"stroke": "#B3261E", "width": 3, "dash": "8 5", "opacity": 0.45,
                "legend": "Removed: deleted by this change"},
    "planned": {"stroke": None, "width": 2, "dash": "7 5", "opacity": 0.6,
                "legend": "Planned: not built / not live yet"},
}

KINDS = {"landscape", "context", "container", "component", "dynamic", "deployment", "code"}
ELEMENT_TYPES = {"person", "system", "container", "component", "boundary", "node", "infra"}
SHAPES = {"box", "server", "database", "browser", "queue", "hexagon", "folder", "bucket"}
# Deployment vocabulary that belongs on Deployment diagrams, not Container diagrams (book Ch. 4 + 8).
DEPLOY_TERMS = re.compile(r"\b(docker|kubernetes|k8s|pods?|ec2|fargate|cloud run|virtual machines?|vms?|"
                          r"availability zones?|regions?|load balancers?|subnets?|firewalls?|api gateways?|"
                          r"failover|cdns?|content delivery networks?|nginx|cloud functions?|firebase hosting|"
                          r"app engine|heroku|vercel|netlify)\b", re.I)
# Book Ch. 4: a browser app talking straight to a data store must say how access is secured.
SECURED_WORDS = re.compile(r"rules|auth|token|signed|iam|polic|credential|permission", re.I)
DATA_SHAPES = {"database", "bucket", "queue"}
# Book Ch. 7 gives no number; 15 is our threshold for "too many collaborations".
DYNAMIC_MAX_STEPS = 15
GENERIC_LABELS = {"uses", "use", "calls", "call", "talks to", "connects to", "depends on",
                  "sends", "reads", "writes", "data", "request", "requests", "link"}
# Acronyms nobody needs explained. Anything else ALL-CAPS must go in the spec glossary.
COMMON_ACRONYMS = {"API", "HTTP", "HTTPS", "URL", "JSON", "SQL", "UI", "ID", "PDF", "SMS",
                   "AI", "CSV", "HTML", "CSS", "OK", "PNG", "SVG", "UK", "US", "USA", "FAQ", "TLS"}


# --------------------------------------------------------------------------------------
# Text helpers (approximate Helvetica metrics; good enough for wrapping)
# --------------------------------------------------------------------------------------
def char_w(size: float, bold: bool) -> float:
    return size * (0.58 if bold else 0.53)


def wrap(text: str, width_px: float, size: float, bold: bool = False) -> list[str]:
    max_chars = max(8, int(width_px / char_w(size, bold)))
    out: list[str] = []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split():
            cand = f"{line} {word}".strip()
            if len(cand) <= max_chars or not line:
                line = cand
            else:
                out.append(line)
                line = word
        out.append(line)
    return out or [""]


def text_w(text: str, size: float, bold: bool = False) -> float:
    return len(text) * char_w(size, bold)


# --------------------------------------------------------------------------------------
# Spec validation — the C4 review checklist, automated where a machine can check it
# --------------------------------------------------------------------------------------
class SpecError(Exception):
    pass


def acronyms_in(text: str) -> set[str]:
    return {m for m in re.findall(r"\b[A-Z][A-Z0-9]{1,6}s?\b", text or "")
            if not m.isdigit()}


def validate(spec: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warns: list[str] = []
    kind = spec.get("kind")
    if not spec.get("title"):
        errors.append("spec.title is required (C4: every diagram needs a title naming type and scope).")
    if kind not in KINDS:
        errors.append(f"spec.kind must be one of {sorted(KINDS)}; got {kind!r}.")
    els = spec.get("elements") or []
    rels = spec.get("relationships") or []
    if not els:
        errors.append("spec.elements is empty.")
    ids: dict[str, dict] = {}
    for i, el in enumerate(els):
        eid = el.get("id")
        where = f"elements[{i}] ({eid or el.get('name') or '?'})"
        if not eid:
            errors.append(f"{where}: missing id.")
            continue
        if eid in ids:
            errors.append(f"{where}: duplicate id {eid!r}.")
        ids[eid] = el
        t = el.get("type")
        if t not in ELEMENT_TYPES:
            errors.append(f"{where}: type must be one of {sorted(ELEMENT_TYPES)}.")
            continue
        if not el.get("name"):
            errors.append(f"{where}: missing name.")
        if t in {"boundary", "node"}:
            if not el.get("contains"):
                errors.append(f"{where}: a {t} needs a non-empty 'contains' list.")
            if t == "node" and not el.get("technology"):
                warns.append(f"{where}: deployment node has no technology (e.g. 'Google Cloud Run').")
        else:
            if not el.get("description"):
                errors.append(f"{where}: missing description (C4: every element needs a short description of what it does).")
            if t in {"container", "component"} and not el.get("technology"):
                errors.append(f"{where}: {t}s must state their technology.")
            pos = el.get("pos")
            if not (isinstance(pos, list) and len(pos) == 2 and all(isinstance(v, (int, float)) for v in pos)):
                errors.append(f"{where}: pos must be [row, col] numbers.")
        if el.get("shape") and el["shape"] not in SHAPES:
            errors.append(f"{where}: shape must be one of {sorted(SHAPES)}.")
        st = el.get("status", "live")
        if st not in STATUS:
            errors.append(f"{where}: status must be one of {sorted(STATUS)}.")
    # Containment references
    for el in els:
        for cid in el.get("contains") or []:
            if cid not in ids:
                errors.append(f"{el.get('id')}: contains unknown id {cid!r}.")
    # Kind-specific sanity
    types_present = {e.get("type") for e in els}
    if kind == "context" and types_present & {"container", "component"}:
        warns.append("context diagram contains containers/components; a System Context diagram shows only people and software systems.")
    if kind == "container" and "component" in types_present:
        warns.append("container diagram contains components; zoom into one container with a component diagram instead.")
    if kind == "code":
        warns.append("code diagrams are for engineers only and rarely worth drawing by hand; the IDE can generate "
                     "one on demand. Draw one only to explain the most important/complicated component or a pattern "
                     "others must follow, and only what tells that story. This renderer has no UML class shapes: "
                     "prefer a Mermaid classDiagram or an IDE export (book Ch. 6).")
    if kind == "dynamic":
        if len(rels) > DYNAMIC_MAX_STEPS:
            warns.append(f"dynamic diagram has {len(rels)} steps; too many collaborations get hard to follow. "
                         "Split the feature into smaller flows (book Ch. 7).")
        comp_parents = {b.get("id") for b in els if b.get("type") == "boundary" and b.get("boundary") == "container"
                        and any(ids.get(c, {}).get("type") == "component" for c in b.get("contains") or [])}
        if len(comp_parents) > 1 or any(e.get("type") == "component" and e.get("external") for e in els):
            warns.append("dynamic diagram shows components from more than one container (or another system's "
                         "components); the book advises against it. Show the other container or system as one box, "
                         "or draw the flow at container level (book Ch. 7).")
    if kind == "deployment" and "node" not in types_present:
        warns.append("deployment diagram has no deployment nodes.")
    if kind == "deployment":
        env = str(spec.get("environment") or "").strip()
        if not env:
            errors.append("deployment diagrams need spec.environment (e.g. 'Live', 'Development'): "
                          "draw one deployment diagram per environment.")
        elif env.lower() not in str(spec.get("title", "")).lower():
            warns.append(f"deployment title should name the environment, e.g. 'Deployment diagram for X — {env}'.")
    if kind == "container" and not any(e.get("type") == "boundary" and e.get("boundary", "system") != "group"
                                       for e in els):
        warns.append("container diagram has no software-system boundary; draw a dashed boundary around the "
                     "containers so readers see which system they belong to (book Ch. 4).")
    if kind == "container":
        for el in els:
            text = " ".join(str(el.get(f, "")) for f in ("name", "technology", "description"))
            hits = sorted({h.lower() for h in DEPLOY_TERMS.findall(text)})
            if hits:
                warns.append(f"{el.get('id')}: deployment detail on a container diagram ({', '.join(hits)}); "
                             "keep the container diagram environment-neutral and put this on a deployment diagram.")
    # Relationships
    touched: set[str] = set()
    for i, r in enumerate(rels):
        where = f"relationships[{i}] ({r.get('from')} -> {r.get('to')})"
        for end in ("from", "to"):
            if r.get(end) not in ids:
                errors.append(f"{where}: unknown {end} id {r.get(end)!r}.")
            elif ids[r[end]].get("type") == "boundary" or (ids[r[end]].get("type") == "node" and kind != "deployment"):
                errors.append(f"{where}: draw relationships between elements, not boundaries "
                              "(a deployment node may be an arrow end only on a deployment diagram).")
        touched.update([r.get("from"), r.get("to")])
        label = (r.get("label") or "").strip()
        if not label:
            errors.append(f"{where}: every arrow needs a label describing its intent.")
        elif label.lower() in GENERIC_LABELS or len(label.split()) == 1:
            errors.append(f"{where}: label {label!r} is too vague; say what flows or why (e.g. 'Reads judgment text from').")
        if r.get("from") in ids and r.get("to") in ids:
            a, b = ids[r["from"]].get("type"), ids[r["to"]].get("type")
            if a in {"container", "component"} and b in {"container", "component"} and not r.get("technology"):
                warns.append(f"{where}: container/component-level arrow has no technology/protocol (e.g. 'HTTPS/JSON', 'SQL/TLS').")
            if (kind == "container" and ids[r["from"]].get("shape") == "browser"
                    and ids[r["to"]].get("shape") in DATA_SHAPES
                    and not SECURED_WORDS.search(f"{r.get('label', '')} {r.get('technology', '')}")):
                warns.append(f"{where}: an app in the user's browser talks straight to a data store. How is that "
                             "access authenticated and authorised? Say so in the arrow's technology (e.g. "
                             "'Firestore SDK, security rules') or route it through a backend (book Ch. 4).")
        if kind == "dynamic" and not isinstance(r.get("order"), (int, str)):
            errors.append(f"{where}: dynamic diagrams need an 'order' (step number) on every relationship.")
    for eid, el in ids.items():
        if el.get("type") not in {"boundary", "node"} and eid not in touched and kind in {"context", "container", "component", "dynamic"}:
            warns.append(f"{eid}: element has no relationships; is it needed on this diagram?")
    # Acronyms (checklist: every acronym understandable by every reader)
    glossary = {k.upper() for k in (spec.get("glossary") or {})}
    found: set[str] = set()
    for el in els:
        for f in ("name", "description", "technology"):
            found |= acronyms_in(el.get(f, ""))
    for r in rels:
        found |= acronyms_in(r.get("label", "")) | acronyms_in(r.get("technology", ""))
    found |= acronyms_in(spec.get("title", "")) | acronyms_in(spec.get("subtitle", ""))
    missing = sorted(a for a in found if a.rstrip("s") not in COMMON_ACRONYMS and a not in COMMON_ACRONYMS
                     and a not in glossary and a.rstrip("s") not in glossary)
    if missing:
        warns.append("acronyms not in spec.glossary (readers may not know them): " + ", ".join(missing))
    return errors, warns


# --------------------------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------------------------
def palette_key(el: dict) -> str:
    t = el["type"]
    if t == "infra":
        return "infra"
    return f"{t}_ext" if el.get("external") else t


def type_line(el: dict) -> str:
    t = el["type"]
    base = {"person": "Person", "system": "Software System", "container": "Container",
            "component": "Component", "infra": "Infrastructure Node"}[t]
    if el.get("external") and t in {"person", "system"}:
        base = "External " + base
    tech = el.get("technology")
    if tech and t in {"container", "component", "infra"}:
        return f"[{base}: {tech}]"
    return f"[{base}]"


def layout_element(el: dict) -> None:
    t = el["type"]
    shape = el.get("shape", "box")
    w = float(el.get("w") or (200 if t == "person" else 240))
    inset = {"hexagon": 34, "queue": 22, "bucket": 18}.get(shape, 0)
    if t == "infra":
        inset = 32                     # infrastructure nodes are ellipses (book Ch. 8)
    usable = w - 2 * PAD - 2 * inset
    name_lines = wrap(el["name"], usable, 16, True)
    type_lines = wrap(type_line(el), usable, 11)
    desc_lines = wrap(el.get("description", ""), usable, 11)
    text_h = 19 * len(name_lines) + 14 * len(type_lines) + 8 + 14 * len(desc_lines)
    top_extra = {"database": 20, "browser": 22, "folder": 12, "bucket": 16, "server": 14}.get(shape, 0)
    body_h = max(110.0, text_h + 2 * PAD + top_extra + (30 if t == "infra" else 0))
    head_off = 45.0 if t == "person" else 0.0
    h = float(el.get("h") or (body_h + head_off))
    row, col = el["pos"]
    cx, cy = col * COL_W, row * ROW_H
    el["_box"] = [cx - w / 2, cy - h / 2, w, h]
    el["_text"] = (name_lines, type_lines, desc_lines, text_h, head_off + top_extra)


def layout_containers(els: dict[str, dict]) -> None:
    """Size boundaries/nodes around their members (recursively; nested ones first)."""
    done: set[str] = set()

    def size(eid: str, depth: int = 0) -> list[float]:
        el = els[eid]
        if el["type"] not in {"boundary", "node"}:
            return el["_box"]
        if eid in done:
            return el["_box"]
        if depth > 20:
            raise SpecError(f"containment cycle at {eid}")
        boxes = [size(c, depth + 1) for c in el["contains"]]
        x0 = min(b[0] for b in boxes) - BOUNDARY_PAD
        y0 = min(b[1] for b in boxes) - BOUNDARY_PAD
        x1 = max(b[0] + b[2] for b in boxes) + BOUNDARY_PAD
        y1 = max(b[1] + b[3] for b in boxes) + BOUNDARY_PAD + BOUNDARY_LABEL_H
        el["_box"] = [x0, y0, x1 - x0, y1 - y0]
        el["_depth"] = 0
        done.add(eid)
        return el["_box"]

    for eid, el in els.items():
        if el["type"] in {"boundary", "node"}:
            size(eid)
    # nesting depth (for draw order): number of boundaries containing this one
    parents: dict[str, str] = {}
    for eid, el in els.items():
        for c in el.get("contains") or []:
            parents[c] = eid
    for eid, el in els.items():
        d, p = 0, parents.get(eid)
        while p:
            d, p = d + 1, parents.get(p)
        el["_depth"] = d


def route_edges(rels: list[dict], els: dict[str, dict], kind: str) -> None:
    sides: dict[tuple[str, str], list[tuple[float, int, str]]] = {}
    for i, r in enumerate(rels):
        S, T = els[r["from"]]["_box"], els[r["to"]]["_box"]
        scx, scy = S[0] + S[2] / 2, S[1] + S[3] / 2
        tcx, tcy = T[0] + T[2] / 2, T[1] + T[3] / 2
        dx, dy = tcx - scx, tcy - scy
        vgap = (T[1] - (S[1] + S[3])) if dy > 0 else (S[1] - (T[1] + T[3]))
        hgap = (T[0] - (S[0] + S[2])) if dx > 0 else (S[0] - (T[0] + T[2]))
        forced = r.get("route")
        if forced in {"vertical", "horizontal"}:
            vertical = forced == "vertical"
        elif vgap >= 30 and (vgap >= hgap or hgap < 30):
            vertical = True
        elif hgap >= 30:
            vertical = False
        else:
            vertical = abs(dy) >= abs(dx)
        if vertical:
            s_side, t_side = ("bottom", "top") if dy > 0 else ("top", "bottom")
            s_key, t_key = tcx, scx
        else:
            s_side, t_side = ("right", "left") if dx > 0 else ("left", "right")
            s_key, t_key = tcy, scy
        if r.get("via"):
            # Explicit route through grid points [row, col], e.g. around the outside of a
            # diagram (book Fig. 8-9's "Delivers" arrow). Sides face the first/last point.
            vpts = [(float(c) * COL_W, float(rw) * ROW_H) for rw, c in r["via"]]
            r["_via"] = vpts
            s_side, t_side = side_toward(S, vpts[0]), side_toward(T, vpts[-1])
            vertical = s_side in {"top", "bottom"}
            s_key = vpts[0][0] if s_side in {"top", "bottom"} else vpts[0][1]
            t_key = vpts[-1][0] if t_side in {"top", "bottom"} else vpts[-1][1]
        r["_sides"] = (s_side, t_side, vertical)
        sides.setdefault((r["from"], s_side), []).append((s_key, i, "s"))
        sides.setdefault((r["to"], t_side), []).append((t_key, i, "t"))
    frac: dict[tuple[int, str], float] = {}
    crowd: dict[tuple[int, str], int] = {}
    for _, entries in sides.items():
        entries.sort(key=lambda e: (e[0], e[1]))
        n = len(entries)
        for k, (_, i, end) in enumerate(entries):
            frac[(i, end)] = (k + 1) / (n + 1)
            crowd[(i, end)] = n

    def attach(box: list[float], side: str, f: float) -> tuple[float, float]:
        x, y, w, h = box
        return {"top": (x + f * w, y), "bottom": (x + f * w, y + h),
                "left": (x, y + f * h), "right": (x + w, y + f * h)}[side]

    # Pass 1: attachment points.
    for i, r in enumerate(rels):
        s_side, t_side, vertical = r["_sides"]
        S, T = els[r["from"]]["_box"], els[r["to"]]["_box"]
        r["_sp"] = attach(S, s_side, frac[(i, "s")])
        r["_tp"] = attach(T, t_side, frac[(i, "t")])

    # Pass 2: stagger the turn point ("mid") of elbow arrows that share a box side and
    # bend the same way, so their cross segments never sit on top of each other.
    # Fan-out from one side: the outermost arrow turns first. Fan-in: mirror image.
    auto_mid: dict[int, float] = {}
    groups: dict[tuple, list[tuple[float, int]]] = {}
    for i, r in enumerate(rels):
        if "mid" in r or r.get("_via"):
            continue
        s_side, t_side, vertical = r["_sides"]
        ax = 0 if vertical else 1                    # coordinate that varies along the side
        delta = r["_tp"][ax] - r["_sp"][ax]
        if abs(delta) < 3:
            continue                                  # straight arrow: nothing to stagger
        d = 1 if delta > 0 else -1
        groups.setdefault(("s", r["from"], s_side, d), []).append((r["_sp"][ax] * d, i))
        groups.setdefault(("t", r["to"], t_side, d), []).append((r["_tp"][ax] * d, i))
    for (end, *_), members in sorted(groups.items(), key=lambda kv: kv[0][0] != "s"):
        if len(members) < 2:
            continue
        members.sort(reverse=(end == "s"))
        n = len(members)
        for k, (_, i) in enumerate(members):
            if i in auto_mid:
                continue
            m = 0.3 + 0.4 * k / (n - 1)
            auto_mid[i] = m if end == "s" else 1 - m

    for i, r in enumerate(rels):
        s_side, t_side, vertical = r["_sides"]
        sf, tf = frac[(i, "s")], frac[(i, "t")]
        sp, tp = r["_sp"], r["_tp"]
        mid = float(r.get("mid", auto_mid.get(i, 0.5)))
        # Elbow labels go on the end segment at the LESS crowded box side, so labels of
        # arrows that fan in/out of one box don't pile up on top of each other.
        # Override with "label_at": "source" | "target" | "middle".
        at = r.get("label_at") or ("target" if crowd[(i, "t")] <= crowd[(i, "s")] else "source")
        if r.get("_via"):
            pts, lab = via_path(sp, tp, s_side, t_side, r["_via"])
        elif vertical:
            if abs(sp[0] - tp[0]) < 3:
                tp = (sp[0], tp[1])
                pts = [sp, tp]
                lab = (sp[0], sp[1] + (tp[1] - sp[1]) * mid)
            else:
                my = sp[1] + (tp[1] - sp[1]) * mid
                pts = [sp, (sp[0], my), (tp[0], my), tp]
                lab = {"source": (sp[0], (sp[1] + my) / 2), "target": (tp[0], (my + tp[1]) / 2),
                       "middle": ((sp[0] + tp[0]) / 2, my)}[at]
        else:
            if abs(sp[1] - tp[1]) < 3:
                tp = (tp[0], sp[1])
                pts = [sp, tp]
                lab = (sp[0] + (tp[0] - sp[0]) * mid, sp[1])
            else:
                mx = sp[0] + (tp[0] - sp[0]) * mid
                pts = [sp, (mx, sp[1]), (mx, tp[1]), tp]
                lab = {"source": ((sp[0] + mx) / 2, sp[1]), "target": ((mx + tp[0]) / 2, tp[1]),
                       "middle": (mx, (sp[1] + tp[1]) / 2)}[at]
        lab = (lab[0] + float(r.get("label_dx", 0)), lab[1] + float(r.get("label_dy", 0)))
        text = r["label"]
        if kind == "dynamic" and r.get("order") is not None:
            text = f"{r['order']}. {text}"
        lines = wrap(text, 190, 11, True)
        tech = f"[{r['technology']}]" if r.get("technology") else None
        lw = max([text_w(l, 11, True) for l in lines] + ([text_w(tech, 10)] if tech else [])) + 12
        lh = 13 * len(lines) + (12 if tech else 0) + 6
        r["_pts"], r["_label"] = pts, (lab, lines, tech, lw, lh)
        r["_exit"] = (sf if s_side in {"top", "bottom"} else (1.0 if s_side == "right" else 0.0),
                      sf if s_side in {"left", "right"} else (1.0 if s_side == "bottom" else 0.0))
        r["_entry"] = (tf if t_side in {"top", "bottom"} else (1.0 if t_side == "right" else 0.0),
                       tf if t_side in {"left", "right"} else (1.0 if t_side == "bottom" else 0.0))


def side_toward(box: list[float], p: tuple[float, float]) -> str:
    """The side of `box` that faces point `p`."""
    x, y, w, h = box
    dxo = max(x - p[0], p[0] - (x + w), 0.0)
    dyo = max(y - p[1], p[1] - (y + h), 0.0)
    if dxo >= dyo:
        return "left" if p[0] < x + w / 2 else "right"
    return "top" if p[1] < y + h / 2 else "bottom"


def via_path(sp, tp, s_side, t_side, vias):
    """Orthogonal path sp -> via points -> tp; label sits on the longest segment."""
    pts = [sp]
    v0 = vias[0]
    pts.append((sp[0], v0[1]) if s_side in {"top", "bottom"} else (v0[0], sp[1]))
    pts.append(v0)
    for v in vias[1:]:
        pts.append((v[0], pts[-1][1]))
        pts.append(v)
    last = pts[-1]
    pts.append((tp[0], last[1]) if t_side in {"top", "bottom"} else (last[0], tp[1]))
    pts.append(tp)
    clean = [pts[0]]
    for p in pts[1:]:                       # drop repeats and collinear middle points
        if abs(p[0] - clean[-1][0]) < 0.5 and abs(p[1] - clean[-1][1]) < 0.5:
            continue
        if len(clean) >= 2:
            a, b = clean[-2], clean[-1]
            if (abs(a[0] - b[0]) < 0.5 and abs(b[0] - p[0]) < 0.5) or (abs(a[1] - b[1]) < 0.5 and abs(b[1] - p[1]) < 0.5):
                clean[-1] = p
                continue
        clean.append(p)
    segs = list(zip(clean, clean[1:]))
    a, b = max(segs, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
    return clean, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


# --------------------------------------------------------------------------------------
# SVG drawing
# --------------------------------------------------------------------------------------
def svg_text_lines(x: float, y: float, lines: list[str], size: float, colour: str,
                   bold: bool = False, anchor: str = "middle", lh: float | None = None) -> str:
    lh = lh or size * 1.25
    weight = ' font-weight="bold"' if bold else ""
    out = []
    for k, line in enumerate(lines):
        out.append(f'<text x="{x:.1f}" y="{y + k * lh:.1f}" font-family="{FONT}" font-size="{size}"'
                   f'{weight} fill="{colour}" text-anchor="{anchor}">{escape(line)}</text>')
    return "".join(out)


def stroke_attrs(base_stroke: str, status: str, base_width: float = 1.5) -> str:
    st = STATUS.get(status)
    if not st:
        return f'stroke="{base_stroke}" stroke-width="{base_width}"'
    s = st["stroke"] or base_stroke
    a = f'stroke="{s}" stroke-width="{st["width"]}"'
    if st["dash"]:
        a += f' stroke-dasharray="{st["dash"]}"'
    return a


def svg_element(el: dict) -> str:
    x, y, w, h = el["_box"]
    pal = PALETTE[palette_key(el)]
    status = el.get("status", "live")
    st = STATUS.get(status)
    opacity = st["opacity"] if st else 1.0
    sa = stroke_attrs(pal["stroke"], status)
    fill = pal["fill"]
    shape = el.get("shape", "box")
    parts = [f'<g opacity="{opacity}">']
    if el["type"] == "person":
        r = 30
        body_y = y + 45
        parts.append(f'<rect x="{x:.1f}" y="{body_y:.1f}" width="{w:.1f}" height="{h - 45:.1f}" rx="22" fill="{fill}" {sa}/>')
        parts.append(f'<circle cx="{x + w / 2:.1f}" cy="{y + r:.1f}" r="{r}" fill="{fill}" {sa}/>')
    elif el["type"] == "infra":
        parts.append(f'<ellipse cx="{x + w / 2:.1f}" cy="{y + h / 2:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}" fill="{fill}" {sa}/>')
    elif shape == "bucket":
        ry, k = 8, 16
        parts.append(f'<path d="M{x:.1f},{y + ry:.1f} L{x + k:.1f},{y + h - ry:.1f} A{w / 2 - k:.1f},{ry} 0 0 0 {x + w - k:.1f},{y + h - ry:.1f} '
                     f'L{x + w:.1f},{y + ry:.1f} Z" fill="{fill}" {sa}/>')
        parts.append(f'<ellipse cx="{x + w / 2:.1f}" cy="{y + ry:.1f}" rx="{w / 2:.1f}" ry="{ry}" fill="{fill}" {sa}/>')
    elif shape == "database":
        ry = 10
        parts.append(f'<path d="M{x:.1f},{y + ry:.1f} L{x:.1f},{y + h - ry:.1f} A{w / 2:.1f},{ry} 0 0 0 {x + w:.1f},{y + h - ry:.1f} '
                     f'L{x + w:.1f},{y + ry:.1f}" fill="{fill}" {sa}/>')
        parts.append(f'<ellipse cx="{x + w / 2:.1f}" cy="{y + ry:.1f}" rx="{w / 2:.1f}" ry="{ry}" fill="{fill}" {sa}/>')
    elif shape == "queue":
        rx = 12
        parts.append(f'<path d="M{x + rx:.1f},{y:.1f} L{x + w - rx:.1f},{y:.1f} A{rx},{h / 2:.1f} 0 0 1 {x + w - rx:.1f},{y + h:.1f} '
                     f'L{x + rx:.1f},{y + h:.1f} A{rx},{h / 2:.1f} 0 0 1 {x + rx:.1f},{y:.1f} Z" fill="{fill}" {sa}/>')
        parts.append(f'<ellipse cx="{x + w - rx:.1f}" cy="{y + h / 2:.1f}" rx="{rx}" ry="{h / 2:.1f}" fill="{fill}" {sa}/>')
    elif shape == "hexagon":
        k = 30
        pts = f"{x + k},{y} {x + w - k},{y} {x + w},{y + h / 2} {x + w - k},{y + h} {x + k},{y + h} {x},{y + h / 2}"
        parts.append(f'<polygon points="{pts}" fill="{fill}" {sa}/>')
    elif shape == "browser":
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="6" fill="{fill}" {sa}/>')
        parts.append(f'<line x1="{x:.1f}" y1="{y + 20:.1f}" x2="{x + w:.1f}" y2="{y + 20:.1f}" stroke="{pal["sub"]}" stroke-width="1" opacity="0.6"/>')
        for k in range(3):
            parts.append(f'<circle cx="{x + 12 + k * 11:.1f}" cy="{y + 10:.1f}" r="3.2" fill="{pal["sub"]}" opacity="0.8"/>')
    elif shape == "server":
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="10" fill="{fill}" {sa}/>')
        parts.append(f'<text x="{x + 10:.1f}" y="{y + 20:.1f}" font-family="Menlo, Consolas, monospace" font-size="14" '
                     f'font-weight="bold" fill="{pal["text"]}">&gt;_</text>')
    elif shape == "folder":
        parts.append(f'<path d="M{x:.1f},{y + 12:.1f} L{x:.1f},{y + h:.1f} L{x + w:.1f},{y + h:.1f} L{x + w:.1f},{y + 12:.1f} '
                     f'L{x + 90:.1f},{y + 12:.1f} L{x + 80:.1f},{y:.1f} L{x + 8:.1f},{y:.1f} L{x:.1f},{y + 8:.1f} Z" fill="{fill}" {sa}/>')
    else:
        rx = 6 if el["type"] == "component" else 10
        parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}" {sa}/>')
    name_lines, type_lines, desc_lines, text_h, top = el["_text"]
    body_top = y + top
    body_h = h - top
    ty = body_top + (body_h - text_h) / 2 + 15
    cx = x + w / 2
    parts.append(svg_text_lines(cx, ty, name_lines, 16, pal["text"], True, lh=19))
    ty += 19 * len(name_lines) - 3
    parts.append(svg_text_lines(cx, ty, type_lines, 11, pal["sub"], lh=14))
    ty += 14 * len(type_lines) + 8
    parts.append(svg_text_lines(cx, ty, desc_lines, 11, pal["text"], lh=14))
    parts.append("</g>")
    return "".join(parts)


def svg_boundary(el: dict) -> str:
    x, y, w, h = el["_box"]
    is_node = el["type"] == "node"
    col = NODE_COLOURS if is_node else BOUNDARY_COLOURS
    status = el.get("status", "live")
    st = STATUS.get(status)
    dash = (st["dash"] if st and st["dash"] else None) if is_node else "8 4"
    stroke = (st["stroke"] if st and st["stroke"] else col["stroke"])
    width = st["width"] if st else (1.5 if is_node else 1.3)
    fill = col.get("fill", "none") if is_node else "none"
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    out = [f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{6 if is_node else 14}" '
           f'fill="{fill}" fill-opacity="{0.55 if is_node else 0}" stroke="{stroke}" stroke-width="{width}"{dash_attr}/>']
    label = el["name"]
    sub = boundary_type_line(el)
    out.append(svg_text_lines(x + 12, y + h - 26, [label], 14, col["text"], True, anchor="start"))
    out.append(svg_text_lines(x + 12, y + h - 10, [sub], 11, col["sub"], anchor="start"))
    if is_node and el.get("instances"):
        out.append(svg_text_lines(x + w - 12, y + h - 10, [instance_text(el)], 13, col["text"], True, anchor="end"))
    return "".join(out)


def instance_text(el: dict) -> str:
    """Instance count/range on a deployment node, e.g. "1..10" -> "x1..10" (book Ch. 8, Fig. 8-9)."""
    return "x" + str(el.get("instances", "")).lstrip("xX× ")


def boundary_type_line(el: dict) -> str:
    if el["type"] == "node":
        tech = el.get("technology")
        return f"[Deployment Node: {tech}]" if tech else "[Deployment Node]"
    kind = el.get("boundary", "system")
    label = {"system": "Software System", "container": "Container",
             "enterprise": "Enterprise", "group": "Group"}.get(kind, kind)
    return f"[{label}]"


def svg_edge(r: dict) -> str:
    pts = r["_pts"]
    d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
    dash = ' stroke-dasharray="6 4"' if r.get("async") else ""
    status = r.get("status", "live")
    st = STATUS.get(status)
    colour = (st["stroke"] if st and st["stroke"] else EDGE_COLOUR)
    width = 2.5 if st and status in {"new", "changed"} else 1.5
    if st and st["dash"]:
        dash = f' stroke-dasharray="{st["dash"]}"'
    if r.get("private"):               # special connection, e.g. a private network link (book Fig. 8-9)
        colour, width, dash = PRIVATE_COLOUR, 3.2, ""
    op = st["opacity"] if st else 1.0
    return (f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{width}"{dash} opacity="{op}" '
            f'marker-end="url(#arrow)"/>')


def svg_edge_label(r: dict) -> str:
    (lx, ly), lines, tech, lw, lh = r["_label"]
    x0, y0 = lx - lw / 2, ly - lh / 2
    out = [f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{lw:.1f}" height="{lh:.1f}" rx="3" fill="#FFFFFF" fill-opacity="0.92"/>']
    out.append(svg_text_lines(lx, y0 + 13, lines, 11, EDGE_TEXT, True, lh=13))
    if tech:
        out.append(svg_text_lines(lx, y0 + 13 + 13 * len(lines), [tech], 10, "#555555"))
    return "".join(out)


# --------------------------------------------------------------------------------------
# draw.io (mxGraph) model — uses draw.io's C4 conventions (placeholders + Edit Data fields)
# --------------------------------------------------------------------------------------
PTS = ("points=[[0.25,0,0],[0.5,0,0],[0.75,0,0],[1,0.25,0],[1,0.5,0],[1,0.75,0],"
       "[0.75,1,0],[0.5,1,0],[0.25,1,0],[0,0.75,0],[0,0.5,0],[0,0.25,0]];")
LABEL_ELEMENT = ('<font style="font-size: 16px"><b>%c4Name%</b></font><div>[%c4Type%]</div><br>'
                 '<div><font style="font-size: 11px">%c4Description%</font></div>')
LABEL_TECH = ('<font style="font-size: 16px"><b>%c4Name%</b></font><div>[%c4Type%: %c4Technology%]</div><br>'
              '<div><font style="font-size: 11px">%c4Description%</font></div>')
LABEL_BOUNDARY = ('<font style="font-size: 14px"><b><div style="text-align: left">%c4Name%</div></b></font>'
                  '<div style="text-align: left">[%c4Application%]</div>')
LABEL_EDGE = ('<div style="text-align: center"><b>%c4Description%</b></div>'
              '<div style="text-align: center">[%c4Technology%]</div>')
LABEL_EDGE_NOTECH = '<div style="text-align: center"><b>%c4Description%</b></div>'


def mx_style(el: dict) -> str:
    pal = PALETTE[palette_key(el)]
    status = el.get("status", "live")
    st = STATUS.get(status)
    stroke = st["stroke"] if st and st["stroke"] else pal["stroke"]
    extra = ""
    if st:
        extra += f"strokeWidth={st['width']};"
        if st["dash"]:
            extra += f"dashed=1;dashPattern={st['dash']};"
        if st["opacity"] < 1:
            extra += f"opacity={int(st['opacity'] * 100)};"
    common = (f"whiteSpace=wrap;html=1;labelBackgroundColor=none;fillColor={pal['fill']};fontColor={pal['text']};"
              f"strokeColor={stroke};align=center;metaEdit=1;fontSize=11;{extra}")
    shape = el.get("shape", "box")
    if el["type"] == "person":
        return ("shape=mxgraph.c4.person2;dashed=0;" + common +
                "points=[[0.5,0,0],[1,0.5,0],[1,0.75,0],[0.75,1,0],[0.5,1,0],[0.25,1,0],[0,0.75,0],[0,0.5,0]];")
    if el["type"] == "infra":
        return "ellipse;perimeter=ellipsePerimeter;" + common
    if shape == "bucket":
        return "shape=trapezoid;perimeter=trapezoidPerimeter;flipV=1;size=0.07;" + common
    if shape == "database":
        return "shape=cylinder3;size=15;boundedLbl=1;rounded=0;" + common
    if shape == "queue":
        return "shape=cylinder3;size=15;direction=south;boundedLbl=1;rounded=0;" + common
    if shape == "hexagon":
        return "shape=hexagon;size=30;perimeter=hexagonPerimeter2;fixedSize=1;rounded=1;" + common
    if shape == "browser":
        return f"shape=mxgraph.c4.webBrowserContainer2;boundedLbl=1;rounded=0;strokeColor2={pal['stroke']};" + common
    if shape == "folder":
        return "shape=folder;tabWidth=90;tabHeight=12;tabPosition=left;" + common
    arc = 6 if el["type"] == "component" else 10
    return f"rounded=1;arcSize={arc};roundedPerimeter=1;" + common + PTS


def mx_boundary_style(el: dict) -> str:
    is_node = el["type"] == "node"
    st = STATUS.get(el.get("status", "live"))
    stroke = st["stroke"] if st and st["stroke"] else (NODE_COLOURS if is_node else BOUNDARY_COLOURS)["stroke"]
    s = (f"rounded=1;fontSize=11;whiteSpace=wrap;html=1;arcSize={6 if is_node else 14};absoluteArcSize=1;"
         f"fillColor={'#FAFAF7' if is_node else 'none'};{'opacity=60;' if is_node else ''}strokeColor={stroke};fontColor=#222222;"
         "labelBackgroundColor=none;align=left;verticalAlign=bottom;spacing=10;metaEdit=1;rotatable=0;"
         "expand=0;recursiveResize=0;pointerEvents=0;")
    if not is_node:                      # deployment nodes may be arrow ends; boundaries may not
        s += "allowArrows=0;connectable=0;"
    if not is_node:
        s += "dashed=1;dashPattern=8 4;"
    elif st and st["dash"]:
        s += f"dashed=1;dashPattern={st['dash']};"
    return s


def mx_attr(**kw: str) -> str:
    return " ".join(f"{k}={quoteattr(str(v))}" for k, v in kw.items() if v is not None)


def build_mxfile(spec: dict, els: dict[str, dict], rels: list[dict], ox: float, oy: float,
                 extra_cells: list[str], page_w: float, page_h: float) -> str:
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    cells.extend(extra_cells)
    for el in sorted((e for e in els.values() if e["type"] in {"boundary", "node"}), key=lambda e: e["_depth"]):
        x, y, w, h = el["_box"]
        cells.append(
            f'<object {mx_attr(id="c4-" + el["id"], label=LABEL_BOUNDARY, placeholders="1", c4Name=el["name"], c4Type="DeploymentNode" if el["type"] == "node" else "SystemScopeBoundary", c4Application=boundary_type_line(el).strip("[]"))}>'
            f'<mxCell style={quoteattr(mx_boundary_style(el))} vertex="1" parent="1">'
            f'<mxGeometry x="{x + ox:.1f}" y="{y + oy:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell></object>')
        if el["type"] == "node" and el.get("instances"):
            cells.append(f'<mxCell id="inst-{el["id"]}" value={quoteattr(instance_text(el))} '
                         'style="text;html=1;fontSize=13;fontStyle=1;align=right;verticalAlign=bottom;strokeColor=none;fillColor=none;" '
                         f'vertex="1" parent="1"><mxGeometry x="{x + ox + w - 90:.1f}" y="{y + oy + h - 26:.1f}" width="80" height="20" as="geometry"/></mxCell>')
    for el in els.values():
        if el["type"] in {"boundary", "node"}:
            continue
        x, y, w, h = el["_box"]
        t = type_line(el).strip("[]")
        c4type, _, tech = t.partition(": ")
        label = LABEL_TECH if tech else LABEL_ELEMENT
        cells.append(
            f'<object {mx_attr(id="c4-" + el["id"], label=label, placeholders="1", c4Name=el["name"], c4Type=c4type, c4Technology=tech or None, c4Description=el.get("description", ""), c4Status=el.get("status", "live"))}>'
            f'<mxCell style={quoteattr(mx_style(el))} vertex="1" parent="1">'
            f'<mxGeometry x="{x + ox:.1f}" y="{y + oy:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell></object>')
        if el.get("shape") == "server":          # the ">_" mark moves with its box (child cell)
            cells.append(f'<mxCell id="glyph-{el["id"]}" value="&gt;_" style="text;html=1;fontFamily=Courier New;fontSize=14;'
                         f'fontColor={PALETTE[palette_key(el)]["text"]};fontStyle=1;align=left;verticalAlign=top;strokeColor=none;fillColor=none;movable=0;resizable=0;" '
                         f'vertex="1" parent="c4-{el["id"]}"><mxGeometry x="6" y="1" width="34" height="22" as="geometry"/></mxCell>')
    for i, r in enumerate(rels):
        pts = r["_pts"]
        (ex, ey), (nx, ny) = r["_exit"], r["_entry"]
        st = STATUS.get(r.get("status", "live"))
        colour = st["stroke"] if st and st["stroke"] else EDGE_COLOUR
        style = (f"endArrow=blockThin;endFill=1;endSize=12;html=1;fontSize=11;fontColor={EDGE_TEXT};strokeWidth={2.5 if st and r.get('status') in ('new', 'changed') else 1.5};"
                 f"strokeColor={colour};metaEdit=1;rounded=0;edgeStyle=orthogonalEdgeStyle;jumpStyle=arc;jumpSize=12;"
                 f"labelBackgroundColor=#FFFFFF;exitX={ex:.3f};exitY={ey:.3f};exitDx=0;exitDy=0;exitPerimeter=0;"
                 f"entryX={nx:.3f};entryY={ny:.3f};entryDx=0;entryDy=0;entryPerimeter=0;")
        if r.get("async") or (st and st["dash"]):
            style += "dashed=1;"
        if r.get("private"):
            style += f"strokeWidth=3.2;strokeColor={PRIVATE_COLOUR};dashed=0;"
        desc = r["label"]
        if spec.get("kind") == "dynamic" and r.get("order") is not None:
            desc = f"{r['order']}. {desc}"
        waypoints = "".join(f'<mxPoint x="{px + ox:.1f}" y="{py + oy:.1f}"/>' for px, py in pts[1:-1])
        arr = f'<Array as="points">{waypoints}</Array>' if waypoints else ""
        cells.append(
            f'<object {mx_attr(id=f"rel-{i}", label=LABEL_EDGE if r.get("technology") else LABEL_EDGE_NOTECH, placeholders="1", c4Type="Relationship", c4Description=desc, c4Technology=r.get("technology"))}>'
            f'<mxCell style={quoteattr(style)} edge="1" parent="1" source="c4-{r["from"]}" target="c4-{r["to"]}">'
            f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry></mxCell></object>')
    model = (f'<mxGraphModel dx="{int(page_w)}" dy="{int(page_h)}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" '
             f'arrows="1" fold="1" page="0" pageScale="1" pageWidth="{int(page_w)}" pageHeight="{int(page_h)}" '
             f'background="#FFFFFF" math="0" shadow="0"><root>{"".join(cells)}</root></mxGraphModel>')
    name = spec.get("title", "C4")
    return (f'<mxfile host="c4_render.py" agent="c4-model skill" type="device">'
            f'<diagram id="c4" name={quoteattr(name)}>{model}</diagram></mxfile>')


# --------------------------------------------------------------------------------------
# Title + legend (both drawn in SVG and emitted as editable draw.io cells)
# --------------------------------------------------------------------------------------
def legend_entries(spec: dict, els: dict[str, dict], rels: list[dict]) -> list[tuple[str, str, str]]:
    seen: list[tuple[str, str, str]] = []

    def add(key: str, label: str, kind: str) -> None:
        if key not in [s[0] for s in seen]:
            seen.append((key, label, kind))
    order = ["person", "person_ext", "system", "system_ext", "container", "container_ext", "component", "component_ext", "infra"]
    names = {"person": "Person (a user role)", "person_ext": "External person",
             "system": "Software system (ours)", "system_ext": "External software system (not ours)",
             "container": "Container: an app or data store we run", "container_ext": "External container",
             "component": "Component: a part inside one container", "component_ext": "External component",
             "infra": "Ellipse: infrastructure node, used by the environment, not deployed into (DNS, load balancer, firewall)"}
    present = {palette_key(e) for e in els.values() if e["type"] not in {"boundary", "node"}}
    for k in order:
        if k in present:
            add(k, names[k], "element")
    shapes = {e.get("shape") for e in els.values()}
    if "database" in shapes:
        add("shape_database", "Cylinder: a database / data store", "shape")
    if "queue" in shapes:
        add("shape_queue", "Horizontal cylinder: a queue or topic", "shape")
    if "server" in shapes:
        add("shape_server", ">_ mark: a server-side application (an API, backend or job)", "shape")
    if "browser" in shapes:
        add("shape_browser", "Browser window: runs in the user's web browser", "shape")
    if "folder" in shapes:
        add("shape_folder", "Folder: a directory of files", "shape")
    if "bucket" in shapes:
        add("shape_bucket", "Bucket: an object-storage bucket (S3, Cloud Storage…)", "shape")
    if "hexagon" in shapes:
        add("shape_hexagon", "Hexagon: a microservice API", "shape")
    if any(e["type"] == "boundary" for e in els.values()):
        add("boundary", "Dashed box: boundary (what's inside belongs to it)", "boundary")
    if any(e["type"] == "node" for e in els.values()):
        add("node", "Solid box: deployment node (where things run)", "node")
    if any(e["type"] == "node" and e.get("instances") for e in els.values()):
        add("instances", "x1..10 on a node: how many instances run (scaling range)", "note")
    add("rel", "Arrow: one-way relationship, read 'source → label → target'", "rel")
    if any(r.get("async") for r in rels):
        add("rel_async", "Dashed arrow: asynchronous (fire-and-forget / queued)", "rel_async")
    if any(r.get("private") for r in rels):
        add("rel_private", "Thick dark arrow: via a private network connection", "rel_private")
    if spec.get("kind") == "dynamic":
        add("order", "Numbers on arrows: the order of the steps", "note")
    statuses = {e.get("status", "live") for e in els.values()} | {r.get("status", "live") for r in rels}
    for s in ["new", "changed", "removed", "planned"]:
        if s in statuses:
            add("status_" + s, STATUS[s]["legend"], "status")
    return seen


def draw_legend(entries: list[tuple[str, str, str]], glossary: dict, x0: float, y0: float,
                max_w: float) -> tuple[str, list[str], float]:
    """Return (svg, mx_cells, height). Laid out in a grid of fixed-size cells."""
    svg: list[str] = [svg_text_lines(x0, y0 + 16, ["Key"], 15, "#1F1F1F", True, anchor="start")]
    cells: list[str] = []
    cells.append(f'<mxCell id="legend-title" value="&lt;b&gt;Key&lt;/b&gt;" style="text;html=1;fontSize=15;align=left;verticalAlign=top;strokeColor=none;fillColor=none;" vertex="1" parent="1">'
                 f'<mxGeometry x="{x0:.1f}" y="{y0:.1f}" width="200" height="24" as="geometry"/></mxCell>')
    cw, ch = 300, 46
    cols = max(1, int(max_w // cw))
    y = y0 + 30
    for k, (key, label, kind) in enumerate(entries):
        cx = x0 + (k % cols) * cw
        cy = y + (k // cols) * ch
        sw_x, sw_y, sw_w, sw_h = cx, cy + 6, 46, 26
        mx_sw = None
        if kind == "element" and key == "infra":
            pal = PALETTE[key]
            svg.append(f'<ellipse cx="{sw_x + sw_w / 2}" cy="{sw_y + sw_h / 2}" rx="{sw_w / 2}" ry="{sw_h / 2}" fill="{pal["fill"]}" stroke="{pal["stroke"]}" stroke-width="1.2"/>')
            mx_sw = f"ellipse;fillColor={pal['fill']};strokeColor={pal['stroke']};"
        elif kind == "element":
            pal = PALETTE[key]
            svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="5" fill="{pal["fill"]}" stroke="{pal["stroke"]}" stroke-width="1.2"/>')
            mx_sw = f"rounded=1;fillColor={pal['fill']};strokeColor={pal['stroke']};"
        elif kind == "shape":
            pal = PALETTE["container"]
            if key == "shape_database":
                svg.append(f'<path d="M{sw_x},{sw_y + 5} L{sw_x},{sw_y + sw_h - 5} A{sw_w / 2},5 0 0 0 {sw_x + sw_w},{sw_y + sw_h - 5} L{sw_x + sw_w},{sw_y + 5}" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>'
                           f'<ellipse cx="{sw_x + sw_w / 2}" cy="{sw_y + 5}" rx="{sw_w / 2}" ry="5" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>')
                mx_sw = f"shape=cylinder3;size=6;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            elif key == "shape_queue":
                svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="12" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>')
                mx_sw = f"shape=cylinder3;size=6;direction=south;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            elif key == "shape_hexagon":
                svg.append(f'<polygon points="{sw_x + 9},{sw_y} {sw_x + sw_w - 9},{sw_y} {sw_x + sw_w},{sw_y + sw_h / 2} {sw_x + sw_w - 9},{sw_y + sw_h} {sw_x + 9},{sw_y + sw_h} {sw_x},{sw_y + sw_h / 2}" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>')
                mx_sw = f"shape=hexagon;size=9;fixedSize=1;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            elif key == "shape_folder":
                svg.append(f'<path d="M{sw_x},{sw_y + 5} L{sw_x},{sw_y + sw_h} L{sw_x + sw_w},{sw_y + sw_h} L{sw_x + sw_w},{sw_y + 5} L{sw_x + 20},{sw_y + 5} L{sw_x + 16},{sw_y} L{sw_x},{sw_y} Z" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>')
                mx_sw = f"shape=folder;tabWidth=20;tabHeight=5;tabPosition=left;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            elif key == "shape_bucket":
                svg.append(f'<path d="M{sw_x},{sw_y + 4} L{sw_x + 6},{sw_y + sw_h - 3} A{sw_w / 2 - 6},3 0 0 0 {sw_x + sw_w - 6},{sw_y + sw_h - 3} L{sw_x + sw_w},{sw_y + 4} Z" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>'
                           f'<ellipse cx="{sw_x + sw_w / 2}" cy="{sw_y + 4}" rx="{sw_w / 2}" ry="4" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>')
                mx_sw = f"shape=trapezoid;flipV=1;size=0.12;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            elif key == "shape_server":
                svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="5" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>'
                           f'<text x="{sw_x + 4}" y="{sw_y + 12}" font-family="Menlo, Consolas, monospace" font-size="10" font-weight="bold" fill="#FFFFFF">&gt;_</text>')
                mx_sw = f"rounded=1;fillColor={pal['fill']};strokeColor={pal['stroke']};"
            else:  # browser
                svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="3" fill="{pal["fill"]}" stroke="{pal["stroke"]}"/>'
                           f'<line x1="{sw_x}" y1="{sw_y + 8}" x2="{sw_x + sw_w}" y2="{sw_y + 8}" stroke="#E6F1FA"/>')
                mx_sw = f"shape=mxgraph.c4.webBrowserContainer2;fillColor={pal['fill']};strokeColor={pal['stroke']};strokeColor2={pal['stroke']};"
        elif kind in {"boundary", "node"}:
            dash = ' stroke-dasharray="6 3"' if kind == "boundary" else ""
            svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="5" fill="{"#FAFAF7" if kind == "node" else "none"}" stroke="#555555" stroke-width="1.3"{dash}/>')
            mx_sw = "rounded=1;fillColor=none;strokeColor=#555555;" + ("dashed=1;" if kind == "boundary" else "")
        elif kind in {"rel", "rel_async", "rel_private"}:
            dash = ' stroke-dasharray="6 4"' if kind == "rel_async" else ""
            colour, width = (PRIVATE_COLOUR, 3.2) if kind == "rel_private" else (EDGE_COLOUR, 1.5)
            svg.append(f'<path d="M{sw_x},{sw_y + sw_h / 2} L{sw_x + sw_w},{sw_y + sw_h / 2}" stroke="{colour}" stroke-width="{width}"{dash} marker-end="url(#arrow)"/>')
            mx_sw = None
        elif kind == "status":
            st = STATUS[key.split("_", 1)[1]]
            dash = f' stroke-dasharray="{st["dash"]}"' if st["dash"] else ""
            stroke = st["stroke"] or "#1F74AD"
            svg.append(f'<rect x="{sw_x}" y="{sw_y}" width="{sw_w}" height="{sw_h}" rx="5" fill="#1F74AD" opacity="{max(st["opacity"], 0.5)}" stroke="{stroke}" stroke-width="{st["width"]}"{dash}/>')
            mx_sw = f"rounded=1;fillColor=#1F74AD;strokeColor={stroke};strokeWidth={st['width']};" + (f"dashed=1;dashPattern={st['dash']};" if st["dash"] else "")
        elif kind == "note":
            svg.append(svg_text_lines(sw_x + sw_w / 2, sw_y + 18, ["x1..10" if key == "instances" else "1, 2, 3"], 12, "#1F1F1F", True))
        lab_lines = wrap(label, cw - sw_w - 22, 11)
        svg.append(svg_text_lines(cx + sw_w + 10, cy + 17 - (6 if len(lab_lines) > 1 else 0) + (0 if len(lab_lines) > 1 else 2),
                                  lab_lines, 11, "#1F1F1F", anchor="start", lh=13))
        if mx_sw:
            cells.append(f'<mxCell id="legend-sw-{k}" value="" style={quoteattr(mx_sw + "html=1;")} vertex="1" parent="1">'
                         f'<mxGeometry x="{sw_x:.1f}" y="{sw_y:.1f}" width="{sw_w}" height="{sw_h}" as="geometry"/></mxCell>')
        elif kind in {"rel", "rel_async", "rel_private"}:
            line = {"rel": f"strokeColor={EDGE_COLOUR};", "rel_async": f"strokeColor={EDGE_COLOUR};dashed=1;",
                    "rel_private": f"strokeColor={PRIVATE_COLOUR};strokeWidth=3.2;"}[kind]
            cells.append(f'<mxCell id="legend-sw-{k}" value="" style={quoteattr("endArrow=blockThin;endFill=1;html=1;" + line)} edge="1" parent="1">'
                         f'<mxGeometry relative="1" as="geometry"><mxPoint x="{sw_x:.1f}" y="{sw_y + sw_h / 2:.1f}" as="sourcePoint"/>'
                         f'<mxPoint x="{sw_x + sw_w:.1f}" y="{sw_y + sw_h / 2:.1f}" as="targetPoint"/></mxGeometry></mxCell>')
        cells.append(f'<mxCell id="legend-lab-{k}" value={quoteattr(escape(label))} style="text;html=1;fontSize=11;align=left;verticalAlign=middle;whiteSpace=wrap;strokeColor=none;fillColor=none;" vertex="1" parent="1">'
                     f'<mxGeometry x="{cx + sw_w + 8:.1f}" y="{cy + 2:.1f}" width="{cw - sw_w - 18}" height="{ch - 6}" as="geometry"/></mxCell>')
    rows = (len(entries) + cols - 1) // cols
    y_end = y + rows * ch
    if glossary:
        y_end += 8
        svg.append(svg_text_lines(x0, y_end + 14, ["Glossary"], 13, "#1F1F1F", True, anchor="start"))
        y_end += 22
        gl_html = []
        for term, meaning in glossary.items():
            lines = wrap(f"{term}: {meaning}", max_w, 11)
            svg.append(svg_text_lines(x0, y_end + 12, lines, 11, "#1F1F1F", anchor="start", lh=14))
            y_end += 14 * len(lines) + 2
            gl_html.append(f"<b>{escape(term)}</b>: {escape(meaning)}")
        g_h = 14 * sum(len(wrap(f"{t}: {m}", max_w, 11)) for t, m in glossary.items()) + 30
        cells.append(f'<mxCell id="legend-glossary" value={quoteattr("<b>Glossary</b><br>" + "<br>".join(gl_html))} style="text;html=1;fontSize=11;align=left;verticalAlign=top;whiteSpace=wrap;strokeColor=none;fillColor=none;" vertex="1" parent="1">'
                     f'<mxGeometry x="{x0:.1f}" y="{y + rows * ch + 8:.1f}" width="{max_w:.1f}" height="{g_h}" as="geometry"/></mxCell>')
    return "".join(svg), cells, y_end - y0 + 10


# --------------------------------------------------------------------------------------
# Main render
# --------------------------------------------------------------------------------------
def render(spec: dict) -> str:
    els = {e["id"]: dict(e) for e in spec["elements"]}
    rels = [dict(r) for r in spec.get("relationships") or []]
    for el in els.values():
        if el["type"] not in {"boundary", "node"}:
            layout_element(el)
    layout_containers(els)
    route_edges(rels, els, spec["kind"])

    # Bounding box of the diagram body
    xs, ys = [], []
    for el in els.values():
        x, y, w, h = el["_box"]
        xs += [x, x + w]
        ys += [y, y + h]
    for r in rels:
        (lx, ly), _, _, lw, lh = r["_label"]
        xs += [lx - lw / 2, lx + lw / 2]
        ys += [ly - lh / 2, ly + lh / 2]
    bx0, by0, bx1, by1 = min(xs), min(ys), max(xs), max(ys)

    title = spec["title"]
    subtitle = spec.get("subtitle", "")
    body_w = bx1 - bx0
    page_w = max(body_w + 2 * MARGIN, 700)
    sub_lines = wrap(subtitle, page_w - 2 * MARGIN, 12) if subtitle else []
    title_h = 30 + 16 * len(sub_lines) + 18
    ox = MARGIN - bx0 + (page_w - 2 * MARGIN - body_w) / 2
    oy = MARGIN + title_h - by0
    legend_y = by1 + oy + 34
    legend_entries_ = legend_entries(spec, els, rels)
    legend_svg, legend_cells, legend_h = draw_legend(legend_entries_, spec.get("glossary") or {},
                                                     MARGIN, legend_y, page_w - 2 * MARGIN)
    page_h = legend_y + legend_h + MARGIN

    # SVG body (draw order: boundaries outer→inner, edges, elements, edge labels)
    body: list[str] = []
    for el in sorted((e for e in els.values() if e["type"] in {"boundary", "node"}), key=lambda e: e["_depth"]):
        body.append(svg_boundary(el))
    body += [svg_edge(r) for r in rels]
    body += [svg_element(e) for e in els.values() if e["type"] not in {"boundary", "node"}]
    body += [svg_edge_label(r) for r in rels]

    title_svg = svg_text_lines(MARGIN, MARGIN + 18, [title], 20, "#111111", True, anchor="start")
    if sub_lines:
        title_svg += svg_text_lines(MARGIN, MARGIN + 40, sub_lines, 12, "#3A3A3A", anchor="start", lh=16)
    divider = (f'<line x1="{MARGIN}" y1="{legend_y - 14:.1f}" x2="{page_w - MARGIN:.1f}" y2="{legend_y - 14:.1f}" '
               f'stroke="#D0D0D0" stroke-width="1"/>')

    title_cell = (f'<mxCell id="title" value={quoteattr("<b><font style=\"font-size:20px\">" + escape(title) + "</font></b>" + ("<br>" + escape(subtitle) if subtitle else ""))} '
                  f'style="text;html=1;fontSize=12;align=left;verticalAlign=top;whiteSpace=wrap;strokeColor=none;fillColor=none;" vertex="1" parent="1">'
                  f'<mxGeometry x="{MARGIN}" y="{MARGIN - 4}" width="{page_w - 2 * MARGIN:.1f}" height="{title_h:.1f}" as="geometry"/></mxCell>')
    mxfile = build_mxfile(spec, els, rels, ox, oy, [title_cell] + legend_cells, page_w, page_h)

    defs = (f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
            f'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,0 L10,5 L0,10 z" fill="{EDGE_COLOUR}"/></marker></defs>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" version="1.1" '
            f'width="{page_w:.0f}" height="{page_h:.0f}" viewBox="0 0 {page_w:.0f} {page_h:.0f}" '
            f'style="background-color: #FFFFFF;" content={quoteattr(mxfile)}>'
            f'<title>{escape(title)}</title>{defs}'
            f'<rect x="0" y="0" width="{page_w:.0f}" height="{page_h:.0f}" fill="#FFFFFF"/>'
            f'{title_svg}<g transform="translate({ox:.1f},{oy:.1f})">{"".join(body)}</g>{divider}{legend_svg}</svg>\n')


def steps_markdown(spec: dict) -> str:
    rels = [r for r in spec.get("relationships") or [] if r.get("order") is not None]
    if not rels:
        return ""
    names = {e["id"]: e["name"] for e in spec["elements"]}

    def key(r: dict):
        parts = re.findall(r"\d+|\D+", str(r["order"]))
        return [int(p) if p.isdigit() else p for p in parts]
    rows = ["| # | From | To | What happens | Technology |", "| --- | --- | --- | --- | --- |"]
    for r in sorted(rels, key=key):
        rows.append(f"| {r['order']} | {names[r['from']]} | {names[r['to']]} | {r['label']} | {r.get('technology', '')} |")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("specs", nargs="+", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="output path (only with a single spec)")
    ap.add_argument("--check", action="store_true", help="validate only; write nothing")
    args = ap.parse_args(argv)
    if args.out and len(args.specs) != 1:
        ap.error("-o/--out needs exactly one spec")
    status = 0
    for spec_path in args.specs:
        try:
            spec = json.loads(spec_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[error] {spec_path}: {exc}", file=sys.stderr)
            status = 1
            continue
        errors, warns = validate(spec)
        for w in warns:
            print(f"[warn]  {spec_path.name}: {w}", file=sys.stderr)
        for e in errors:
            print(f"[error] {spec_path.name}: {e}", file=sys.stderr)
        if errors:
            status = 1
            continue
        if args.check:
            print(f"[ok]    {spec_path.name}: passes checks ({len(warns)} warning(s))")
            continue
        out = args.out or spec_path.with_name(re.sub(r"\.c4\.json$|\.json$", "", spec_path.name) + ".drawio.svg")
        try:
            svg = render(spec)
        except SpecError as exc:
            print(f"[error] {spec_path.name}: {exc}", file=sys.stderr)
            status = 1
            continue
        out.write_text(svg, encoding="utf-8")
        print(f"[ok]    wrote {out}  ({len(warns)} warning(s))")
        print(f"        embed: ![{spec['title']}]({out.name})")
        steps = steps_markdown(spec)
        if steps:
            print("        steps table:\n" + "\n".join("        " + line for line in steps.splitlines()))
    return status


if __name__ == "__main__":
    sys.exit(main())

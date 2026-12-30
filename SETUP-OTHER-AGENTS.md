# Setting up c4-model in other agents (Codex, Antigravity, …)

Paste the prompt below into the other agent **once per machine**. It installs the global skill by
linking to this folder, so every agent shares one copy and book-note improvements reach all of
them. The skill is its own git repo (see README.md); if this machine doesn't have it yet, clone
it to `~/.claude/skills/c4-model` first (step 0 of the prompt).
Project layers need no per-agent setup: the skill's Step 0 finds (or creates)
`<repo>/.claude/skills/c4-project/SKILL.md` in whichever project it's used in.

```text
Set up the "c4-model" skill for yourself. It already exists. Make it available to YOU
without creating a second copy.

Canonical global skill (single source of truth for Claude Code, Codex and Antigravity;
a git repo; don't move, rename, fork or edit it):
  ~/.claude/skills/c4-model/
    SKILL.md                  – when/how to draw C4 architecture diagrams, incl. "Step 0"
    references/               – C4 rules + review checklist, spec format, the owner's C4-book notes
    scripts/c4_render.py      – .c4.json -> .drawio.svg (Python 3 stdlib, no installs)
    scripts/c4_preview.py     – .drawio.svg -> PNG (headless Chrome) for checking layout
    templates/c4-project/SKILL.template.md – template for a per-project layer
    examples/                 – a worked example spec

How it works: the global skill is generic. Each project gets its own refinable "project
layer" at <repo root>/.claude/skills/c4-project/SKILL.md. It holds where that project's
diagrams live, the canonical names of its systems/containers, where the truth lives in its
code, and its open questions. That path is shared by ALL agents (Claude Code, Codex,
Antigravity), so there is one layer per project, not one per tool. On first use in a project
without a layer, the skill's Step 0 creates it from the template. Later uses read and refine it.

Steps:
0. If ~/.claude/skills/c4-model/SKILL.md doesn't exist, STOP and tell me: I'll clone the
   skill repo there first. Don't create the folder yourself.
1. Read SKILL.md, every file in references/, and templates/c4-project/SKILL.template.md in full.
2. Find out from YOUR OWN documentation how you discover GLOBAL (user-level) skills.
   Don't guess paths.
   - Codex: user skills live in ~/.codex/skills/ on this machine (other skills are
     already there). Confirm in your docs that a symlinked skill folder is supported.
   - Antigravity: check whether it supports Agent Skills (SKILL.md folders) and where
     global ones go (under ~/.gemini/…). If it only supports global rules/instructions,
     use those (step 4).
3. Install globally by SYMLINK to the canonical folder, e.g.
     ln -s ~/.claude/skills/c4-model <your-global-skills-dir>/c4-model
   Don't copy it. If a c4-model entry already exists there, show me what it is and ask
   before replacing it.
4. If you can't load skill folders at all, add a short rule to your GLOBAL instruction file
   (e.g. ~/.gemini/GEMINI.md, or Codex's global AGENTS.md) and edit nothing else in it:
     "C4 architecture diagrams: when writing or updating a spec, implementation plan or
      architecture doc, when asked how part of a system works, or when given notes from
      the C4 book, follow ~/.claude/skills/c4-model/SKILL.md,
      starting with its Step 0 (project layer at <repo>/.claude/skills/c4-project/SKILL.md)."
5. Don't adapt the canonical files to your tool. Where SKILL.md says something
   Claude-specific (e.g. "Read the PNG"), do the equivalent with your own tools. If a
   difference truly needs recording, tell me and I'll have it added to the canonical skill.
6. Verify, writing only to /tmp:
     python3 ~/.claude/skills/c4-model/scripts/c4_render.py \
       ~/.claude/skills/c4-model/examples/example-context.c4.json \
       -o /tmp/c4-test.drawio.svg
     python3 ~/.claude/skills/c4-model/scripts/c4_preview.py \
       /tmp/c4-test.drawio.svg -o /tmp/c4-test.png
   Look at /tmp/c4-test.png and confirm you can see a "System Context diagram for Bookshop".
7. Project layer, for the project you're open in right now:
   - If <repo root>/.claude/skills/c4-project/SKILL.md exists: read it, confirm you'd use it,
     and change nothing.
   - If it doesn't: don't create it now. The skill's Step 0 creates it the first time I
     ask for a diagram or plan in this project. Just tell me it's absent.
8. Confirm discovery: start a fresh session/thread if needed and check that c4-model (or
   your rule) shows up.

Rules: don't install software, don't commit or push, and touch nothing beyond what these
steps need. Ask me if any step is ambiguous.

Report back: the mechanism you used (skill symlink vs. rule), the exact path you created,
the verification output, whether this project has a c4-project layer, and anything that
didn't work, with the reason.
```

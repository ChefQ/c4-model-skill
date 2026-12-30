# c4-model skill

An agent skill (Claude Code, Codex, Antigravity) for drawing software architecture with the
[C4 model](https://c4model.com): System Context, Container, Component, Dynamic and Deployment
diagrams, as editable draw.io files (`.drawio.svg`) that sit next to the Markdown they explain,
each with a plain-English "how to read this" walkthrough.

- `SKILL.md`: what the agent reads: when to draw, which diagram, the workflow, the rules.
- `references/`: C4 rules + review checklist (`c4-reference.md`), the JSON spec format
  (`spec-format.md`), and notes from the C4 book (`book-notes.md`, these outrank the rest).
- `scripts/c4_render.py`: `.c4.json` → `.drawio.svg`, with built-in checks (Python 3, no installs).
- `scripts/c4_preview.py`: `.drawio.svg` → PNG to check the layout (uses Chrome if installed).
- `templates/c4-project/`: template for a project's own layer (see below).
- `examples/`: worked "Bookshop" examples (context, containers, deployment).

## Install on a machine

```bash
git clone <this repo's URL> ~/.claude/skills/c4-model
```

That path is where Claude Code finds global skills. For Codex and Antigravity, paste the prompt
in `SETUP-OTHER-AGENTS.md` into each one; it symlinks this same folder (one copy for all agents).

To open diagrams in VS Code, install the "Draw.io Integration" extension (hediet.vscode-drawio).

## Use it in a project

Nothing to copy. The first time an agent draws a diagram in a project, the skill's Step 0
creates `<repo>/.claude/skills/c4-project/SKILL.md` from the template: that project's diagram
folder, the canonical names of its systems and containers, and where the truth lives in its code.
Commit that file with the project.

## Updating

Edit here (or ask an agent to, e.g. after sending a new book chapter), then:

```bash
cd ~/.claude/skills/c4-model
python3 scripts/c4_render.py examples/example-containers.c4.json -o /tmp/check.drawio.svg  # still renders cleanly?
git add -A && git commit -m "…" && git push
```

On other machines: `git -C ~/.claude/skills/c4-model pull`.

Every change to the rules gets a line in the changelog at the bottom of `references/book-notes.md`.

## Keep this repo private

`references/book-notes.md` summarises a paid book (Simon Brown, *The C4 Model*). Don't make the
repo public without first removing or rewriting that file.

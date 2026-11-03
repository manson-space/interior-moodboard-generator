# Interior Moodboard Generator

An [Agent Skill](https://agentskills.io) that turns a client brief into a printable interior design mood board: concept text, colour palette, material samples, floor plan, inspiration photos and furniture, laid out on one A3 page.

**No API keys and no server.** It runs on your own Codex, Claude, ChatGPT or Grok account, using whatever that account can already do.

> Status: early. Install steps below are still being checked on each platform (see [docs/PLAN.md](docs/PLAN.md)).

## What you get

- `board/spec.json` holds the design decisions: palette, materials, furniture and scenes.
- `board/board.html` is the finished board as one self-contained file. Open it in any browser, and press Cmd+P (Ctrl+P on Windows) to save it as a PDF.

How complete the board is depends on your platform:

| Platform | Images |
|---|---|
| Codex, ChatGPT, Grok | Generated with the platform's own image tool |
| Claude | Claude can't generate images. You get your own photos, code-drawn material samples, and a prompt pack to paste into any image tool. Drop the results in and the board rebuilds. |

## Install

The skill is the [`interior-moodboard/`](interior-moodboard) folder.

| Platform | How |
|---|---|
| Claude Code | Copy the folder to `~/.claude/skills/` |
| Codex | Copy the folder to `~/.codex/skills/` |
| Grok Build | Copy the folder to `~/.grok/skills/` |
| claude.ai, ChatGPT | Zip the folder and upload it in the app's Skills settings |
| Grok Bot | To be confirmed |

## Use

Ask your assistant for a mood board, for example:

> Make a mood board for a 300 m² office in Hong Kong. Warm minimal, oak and stone, a client lounge and an exec office. Here's the floor plan.

It will ask about anything missing, write the spec, make or collect the images, and build the board.

You can also build a board yourself from a spec:

```bash
python3 interior-moodboard/scripts/compose.py examples/office-warm-minimal/spec.json
```

## Contributing

Turn on the secret check once per clone. It blocks commits that contain keys, tokens or personal paths:

```bash
git config core.hooksPath .githooks
```

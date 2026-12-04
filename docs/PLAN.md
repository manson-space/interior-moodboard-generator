# Plan

## Goal

Someone describes a space and what they want from it. Their AI assistant turns that into a presentation-ready interior mood board, with:

- a title and concept text
- a colour palette
- material samples
- the floor plan (when the user has one)
- inspiration photos
- furniture pieces

The finished board is one A3 page that can be shared or printed to PDF.

## Constraints

These are fixed and shape every decision below.

1. **Skill only.** The product is an [Agent Skill](https://agentskills.io): a folder with `SKILL.md`, references, scripts and templates. There is no server, hosted MCP or web app.
2. **No API keys at all.** It runs on any ordinary Codex, Claude, ChatGPT, Grok or Grok Bot account, using only what that account can already do. Image generation counts against the user's own plan.
3. **Nothing of the owner's in the repo.** No keys, tokens, account links or personal paths. `.githooks/pre-commit` blocks them.
4. **Scripts use the Python standard library only and never touch the network**, so they run in locked-down sandboxes.

## How it works

```
Brief ─► Spec (the host AI) ─► Images (host's own tool, or fallbacks) ─► compose.py ─► board.html
```

1. **Brief.** The host AI asks only for what's missing: space type, size, style, mood, brand colours, must-haves, and any photos or floor plan.
2. **Spec.** The host AI writes `board/spec.json` following `references/spec-schema.json`. It uses `references/styles.md` so the palette, materials and furniture belong together.
3. **Images.** What happens depends on what the platform can do:

   | Platform | Image tool | Board |
   |---|---|---|
   | Codex (ChatGPT login) | Built-in `image_gen` (gpt-image-2), including transparent backgrounds | Full |
   | ChatGPT | Built-in image generation | Full. Skills are GA on Business, Enterprise and Edu |
   | Grok Bot, Grok app | Grok Imagine | Full, still to be confirmed |
   | Claude Code, claude.ai | None | Draft: user photos, code-drawn samples, optional SVG line drawings, and a prompt pack for any image tool |

4. **Compose.** `scripts/compose.py` embeds every image into one self-contained `board.html`. Slots without an image still render: materials are drawn in code, and scenes and furniture show tidy placeholders. Furniture shot on white blends into the paper through CSS `mix-blend-mode: multiply`, so no background-removal step is needed.
5. **Export.** The skill asks which formats the user wants, and `--format` produces them:
   - **HTML:** always made.
   - **PDF and PNG:** printed from the HTML by a local Chrome, Edge, Brave or Chromium running headless, with a throwaway profile (`export_browser.py`).
   - **PPTX:** one editable A3 slide written with the standard library (`export_pptx.py`). Drawn samples become PNG textures (`textures.py`), and the fonts are Georgia and Arial so it looks the same everywhere.

**Floor plans only ever come from the user.** The skill never generates or draws one.

## Repo layout

```
interior-moodboard/          the skill users install
├─ SKILL.md
├─ references/
│  ├─ spec-schema.json       board spec format
│  ├─ styles.md              style recipes: palette, materials, furniture, lighting
│  └─ image-prompts.md       prompt patterns for each slot
├─ scripts/
│  ├─ compose.py             spec + images → board.html, plus any other formats asked for
│  ├─ export_browser.py      PDF and PNG via a local headless browser
│  ├─ export_pptx.py         editable PowerPoint slide
│  └─ textures.py            drawn material samples as PNG, for PowerPoint
└─ templates/board.html      A3 landscape layout
examples/                    sample specs for testing
docs/PLAN.md                 this file
```

## Phases

### Phase 0: prove each platform

- [x] **Codex:** `image_gen` makes a usable material flat-lay, transparent furniture and consistent scenes, and the files can be copied into `board/assets/`. Tested 2026-11-04 on a ChatGPT login with no API key: all 13 images for the example board took about 12 minutes over two runs.
  - **Transparent backgrounds work** for the flat-lay and furniture. The first flat-lay, asked for on white, came back light grey and showed as a box on the board, so prompts now ask for transparent.
  - **Board size:** with every PNG embedded, `board.html` is about 38 MB. Phase 2 needs a lighter option, such as linking `assets/` instead of embedding, or downscaling images first.
- [ ] **Claude Code:** the draft board looks intentional, and the SVG line drawings are good enough to keep.
- [ ] **claude.ai:** the skill uploads, and `compose.py` runs in the sandbox with network access off.
- [ ] **ChatGPT:** check skill availability on the plans people actually use. Check whether generated images can reach the sandbox so `compose.py` can use them.
- [ ] **Grok Bot:** the skill installs, and Imagine output lands as files on the Bot's computer.
- [ ] **Grok app / Grok Build:** the same checks.

Record what works, what the board looks like, and the usage cost per board on each plan.

### Phase 1: MVP skill

- Interview, spec, per-slot images and compose, end to end on Codex and Claude Code.
- One A3 landscape template for materials, scenes and furniture.

### Phase 2: quality

- More templates: A4 portrait, and a square one for social posts.
- A "redo one slot" flow (new sofa, warmer scene) without rebuilding the rest.
- A larger style library (about 15 styles), and labels in Traditional Chinese as well as English.
- Better code-drawn samples for the Claude path.

### Phase 3: release

- Verified install steps for each platform in the README.
- Release zips on GitHub Releases.
- MIT licence and a public residential example with seven generated images.
- Turn on GitHub secret scanning and push protection once the repo is public. They're free for public repos.

## Reference projects

| Repo | Why it's useful |
|---|---|
| [Nutlope/roomGPT](https://github.com/Nutlope/roomGPT) | The best-known open-source interior AI app (restyles a room photo) |
| [siegblink/interior-designer-ai](https://github.com/siegblink/interior-designer-ai) | A newer take on roomGPT, with style × room-type pickers |
| [wuciyouci/interior-design-skill](https://github.com/wuciyouci/interior-design-skill) | Style recipes (60/30/10 colour, lighting, materials) and checks against style drift, packaged as a skill |
| [Zlvsky/React-Konva-moodboard](https://github.com/Zlvsky/React-Konva-moodboard) | Drag-and-drop moodboard canvas |
| [nimrakhalidbutt/moodboard-studiopro](https://github.com/nimrakhalidbutt/moodboard-studiopro) | Item categories and a rooms data model |
| [openai/codex imagegen skill](https://github.com/openai/codex/blob/main/codex-rs/skills/src/assets/samples/imagegen/SKILL.md) | How Codex's built-in `image_gen` tool is meant to be used from a skill |

None of these turns a written brief into a composed board. That gap is what this project fills.

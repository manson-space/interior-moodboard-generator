# Interior Moodboard Generator

Turn an interior design brief into an A3 mood board you can discuss, revise and present. Start with a room, the people who use it and a decision you need to make. The skill brings a colour palette, material finishes, lighting, key pieces and views of the space onto one page. Add a floor plan or site photos when you have them.

A good brief can be as small as “help me choose finishes for a reading nook”. For a larger project, name the moments that matter: guests arriving at a hotel, children choosing books in a library, or shoppers trying on jewellery at a counter. For a mixed-use interior, describe how the activities share the space. The scenes and objects follow your brief.

## Explore three example boards

| Brief | Design decision | Editable example |
|---|---|---|
| Apartment living and dining room | Give two people space to eat while keeping a window seat free for reading. Compare ash, moss linen and limestone. | [Apartment with a window seat](examples/apartment-window-seat/spec.json) |
| Neighbourhood bakery | Connect bread selection, coffee pickup and a window perch through the counter finishes, shelving and stools. | [Bakery counter](examples/bakery-counter/spec.json) |
| Office fit-out | Carry one palette through meeting, reception and lounge areas while giving each a distinct use. | [Warm minimal office](examples/office-warm-minimal/spec.json) |

Each example is an editable brief with image prompts. Build it as supplied to see the palette, drawn material samples and composition. Add your own photography or generate the suggested images to fill the scene and furniture slots.

## What to put in your brief

Describe who uses the space, what they do there, what should stay and what you want to explore. A favourite material, an existing chair or a description of the evening light gives the assistant something concrete to design around. You can use the same process for a home, shop, hotel, restaurant, school, clinic, gallery, workplace or a space that spans several uses.

> Create a mood board for a ceramics workshop that becomes a shop at weekends. Keep the clay-marked workbench. Show how movable display shelves and warmer evening lighting could change the feel of the same room. I need an editable PowerPoint slide.

## What you get

- `board/spec.json` holds the design decisions: palette, materials, furniture and scenes.
- The finished board, in the formats you ask for:

| Format | File | Notes |
|---|---|---|
| HTML | `board.html` | Always made. One self-contained file that opens in any browser. |
| PDF | `board.pdf` | A3 landscape, printed from the HTML by Chrome, Edge, Brave or Chromium |
| PNG | `board.png` | 3176 × 2246 px, made the same way |
| PPTX | `board.pptx` | One editable A3 slide for PowerPoint, Keynote or Google Slides; every element is its own shape |

PDF and PNG need one of those browsers installed. Without one, open `board.html` and print it to PDF yourself.

## Images and plans

The skill uses the image tools available in your assistant. When it can generate images, it prepares matching material, scene and object views. Otherwise, use your own photos, the built-in material samples and the prompt pack for the remaining slots. The floor plan always comes from you. The skill requires no API key or hosted backend.

## Install

Platform setup is still being verified. The skill is the [`interior-moodboard/`](interior-moodboard) folder.

| Platform | How |
|---|---|
| Claude Code | Copy the folder to `~/.claude/skills/` |
| Codex | Copy the folder to `~/.codex/skills/` |
| Grok Build | Copy the folder to `~/.grok/skills/` |
| claude.ai, ChatGPT | Zip the folder and upload it in the app's Skills settings |
| Grok Bot | To be confirmed |

## Use

Ask your assistant for a mood board, for example:

> Make a mood board for a family living room. Keep our blue sofa, compare warm timber and wool finishes, and show a reading corner under the window. Export a PDF.

It will ask about anything missing, write the spec, make or collect the images, and build the board.

You can also build a board yourself from a spec:

```bash
python3 interior-moodboard/scripts/compose.py examples/apartment-window-seat/spec.json --format pdf,png,pptx
```

## Contributing

Turn on the secret check once per clone. It blocks commits that contain keys, tokens or personal paths:

```bash
git config core.hooksPath .githooks
```

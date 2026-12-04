# Interior Moodboard Generator — an Agent Skill for interior design

Turn an interior design brief into an A3 mood board you can discuss, revise and present. Start with a room, the people who use it and a decision you need to make. The skill brings a colour palette, material finishes, lighting, key pieces and views of the space onto one page. Add a floor plan or site photos when you have them.

![Residential mood board with ash and moss linen samples, furniture cutouts and three views of a window seat used for coffee, dining and reading](examples/apartment-window-seat/preview.jpg)

**A room for two rituals.** The apartment example includes seven AI-generated concept images: a material flat-lay, three views of the room and three furniture or lighting cutouts. Build it from the supplied files with Python 3.10+ and no image-generation account.

A good brief can be as small as “help me choose finishes for a reading nook”. For a larger project, name the moments that matter: guests arriving at a hotel, children choosing books in a library, or shoppers trying on jewellery at a counter. For a mixed-use interior, describe how the activities share the space. The scenes and objects follow your brief.

## Explore three example boards

| Brief | Design decision | Editable example |
|---|---|---|
| Apartment living and dining room | Give two people space to eat while keeping a window seat free for reading. Compare ash, moss linen and limestone. | [Apartment with a window seat](examples/apartment-window-seat/spec.json) |
| Neighbourhood bakery | Connect bread selection, coffee pickup and a window perch through the counter finishes, shelving and stools. | [Bakery counter](examples/bakery-counter/spec.json) |
| Office fit-out | Carry one palette through meeting, reception and lounge areas while giving each a distinct use. | [Warm minimal office](examples/office-warm-minimal/spec.json) |

The apartment renders with all seven images. The bakery and office examples include editable briefs and image prompts. Their first render shows the palette and drawn material samples; add photography or generated images to complete those boards.

## What to put in your brief

Describe who uses the space, what they do there, what should stay and what you want to explore. A favourite material, an existing chair or a description of the evening light gives the assistant something concrete to design around. You can use the same process for a home, shop, hotel, restaurant, school, clinic, gallery, workplace or a space that spans several uses.

> Create a mood board for a ceramics workshop that becomes a shop at weekends. Keep the clay-marked workbench. Show how movable display shelves and warmer evening lighting could change the feel of the same room. I need an editable PowerPoint slide.

## What you get

- `board/spec.json` holds the design decisions: palette, materials, furniture and scenes.
- The finished board, in the formats you ask for:

| Format | File | Notes |
|---|---|---|
| HTML | `board.html` | Always made. Images are embedded; the layout uses fallback fonts when Google Fonts is unavailable. |
| PDF | `board.pdf` | A3 landscape, printed from the HTML by Chrome, Edge, Brave or Chromium |
| PNG | `board.png` | 3176 × 2246 px, made the same way |
| PPTX | `board.pptx` | One editable A3 slide for PowerPoint, Keynote or Google Slides; every element is its own shape |

PDF and PNG need one of those browsers installed. Without one, open `board.html` and print it to PDF yourself.

## Images and plans

The skill uses the image tools available in your assistant. When it can generate images, it prepares matching material, scene and object views. Otherwise, use your own photos, the built-in material samples and the prompt pack for the remaining slots. The floor plan always comes from you. The skill requires no API key or hosted backend.

## Install

Download the source ZIP from the green **Code** menu and extract it, or clone the repository. The skill to copy is the [`interior-moodboard/`](interior-moodboard) folder.

| Platform | How |
|---|---|
| Claude Code | Copy the folder to `~/.claude/skills/` |
| Codex | Copy the folder to `~/.codex/skills/` |
| Grok Build (installation unverified) | Copy the folder to `~/.grok/skills/` |
| Other skills-compatible hosts | Where custom skill upload and code execution are available, import the skill folder using the host’s setup instructions. |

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

## Licence and example imagery

[MIT License](LICENSE). The residential visuals were generated for this fictional example. They illustrate a design concept; furniture pieces have no associated product listings.

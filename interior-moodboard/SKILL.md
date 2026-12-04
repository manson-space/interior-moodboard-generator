---
name: interior-moodboard
description: Create an interior design mood board from a client brief, laid out on one A3 page with concept text, colour palette, material samples, floor plan, inspiration photos and furniture pieces, delivered as HTML, PDF, PNG or an editable PowerPoint slide. Use when someone asks for a mood board, material board, concept board or design direction for any interior, from a single room to a mixed-use venue. Needs no API key. It uses the platform's own image generator when there is one, and the user's photos plus code-drawn samples when there isn't.
---

# Interior mood board

Turn a brief into `board/spec.json`, collect an image for each slot, then run `scripts/compose.py` to build `board/board.html`.

All paths below are relative to the user's working folder, except `scripts/`, `references/` and `templates/`, which live in this skill's folder.

## Rules

- **Never ask for, read or use an API key, and never call an external API.** Only use tools the platform already gives you.
- **Never generate, draw or "tidy up" a floor plan.** Use the user's plan exactly as given, or leave it out.
- **Don't present items as real, buyable products.** Don't name brands or prices unless the user gave them.
- **Don't invent room sizes or other facts about the site.** Write "to confirm" instead.

## 1. Get the brief

Ask at most one round of questions, and only for what's missing:

- **Space:** what the space is for, who uses it, and which activities or views the board should show. Use the user’s own category, including hybrid spaces. For a single room, show different views or details of that room.
- **Direction:** style or mood words, colours to use or avoid, and brand colours.
- **Must-haves:** materials, furniture or features they insist on.
- **Inputs:** a floor plan, photos of the site, reference images they like, and products already chosen.
- **Format:** which files they want. More than one is fine:

  | Format | Good for |
  |---|---|
  | HTML | A page to open in any browser. Always made, since the others are built from it. |
  | PDF | Printing, email and client presentations |
  | PNG | An image for chat apps and social posts |
  | PPTX | An editable slide for PowerPoint, Keynote or Google Slides, where every element can be moved |

If the user says "just go", choose sensible defaults and say which ones you chose. The default format is PDF, plus HTML.

## 2. Write the spec

Create `board/spec.json` following `references/spec-schema.json`.

- **Start from a style.** Pick the closest recipe in `references/styles.md` and adapt it to the brief. Use its palette as a starting point. The brief takes precedence when an existing finish, collection, brand or cultural reference sets the direction.
- **Fill each section:**
  - `title`
  - `concept`: 40–80 words saying why these choices suit this client
  - 4–6 `palette` colours
  - 4–8 `materials`, each with a `texture` key from the schema
  - 3–6 `scenes` drawn from the brief: zones, views or details
  - 3–6 relevant pieces in `furniture`, including fixtures, lighting, shelving or display objects when those define the space
- **Write a prompt for every image slot** (the flat-lay, each scene and each furniture piece), using `references/image-prompts.md`. Repeat the same style line in every scene prompt, so the photos look like one project.
- **Floor plan:** if the user gave one, copy it to `board/assets/floor-plan.<ext>` and set `floor_plan.image`.

## 3. Get the images

Check which case applies before generating anything.

### A. You have a built-in image tool

This covers Codex `image_gen`, ChatGPT image generation and Grok Imagine.

1. **Generate the material flat-lay first,** on a transparent background if the tool supports it. If the tool accepts reference images, attach it and the user's reference photos when you generate each scene. This keeps the scenes consistent.
2. **Generate the furniture with a transparent background,** or on pure white if transparency isn't supported. The board blends white away. Use 3:2 for wide pieces and 1:1 for compact ones.
3. **Generate one image per slot,** and save each to the filename given in `references/image-prompts.md` inside `board/assets/`. Set the slot's `image` path in the spec.
4. **Copy files the tool saved elsewhere into `board/assets/`.** For example, Codex saves under `$CODEX_HOME/generated_images/`.

### B. You have no image tool (for example, Claude)

Don't pretend to generate photos.

1. **Use the user's own photos** for any slot they fit. Copy them into `board/assets/` and set `image`.
2. **Leave materials without an `image`.** `compose.py` draws each one from its `texture` and `hex`.
3. **Optionally, draw furniture as simple SVG line art** and save it as `board/assets/furniture-N.svg`. Use a three-quarter view, one line weight, the piece's main colour as a light fill, and no text. Skip this if the drawings don't look convincing.
4. **Write `board/prompts.md`** listing every slot still without an image. Give each its filename and its ready-to-paste prompt, then tell the user: generate these in any image tool, save them into `board/assets/` with those names, and ask you to rebuild.

## 4. Build the board

Pass the formats the user chose:

```bash
python3 <this skill's folder>/scripts/compose.py board/spec.json --format pdf,pptx
```

It always writes `board/board.html`, then `board.pdf`, `board.png` or `board.pptx` as asked, and lists any slots still without an image.

- **PDF and PNG** are printed from the HTML by Chrome, Edge, Brave or Chromium, if one is installed. If none is found (common in cloud sandboxes), say so. The user can open `board.html` in a browser and print it to PDF or take a screenshot. You can also make the PDF with the platform's own tools, if it has them.
- **PPTX** works anywhere. It uses Georgia and Arial so it looks the same on every computer. SVG and WebP images can't go into PowerPoint; they appear as placeholders, and the script says which.
- **If Python isn't available,** fill `templates/board.html` by hand, following the markup `compose.py` would produce.

## 5. Hand over

- **Share each file the user asked for.** The PDF and PPTX are A3 landscape.
- **Say what's still missing,** and how to fill it.
- **Offer one-slot changes,** for example "warmer lounge photo" or "swap the sofa for a sectional". To make one: update that slot in the spec, regenerate only that image, and rebuild.

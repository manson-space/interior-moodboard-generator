# Image prompts

One prompt per slot. Fill the `{braces}` from the spec, and save each result into `board/assets/` under the filename shown.

## Rules for every slot

- **Name colours and materials, not hex codes.** Image models handle words better.
- **Nothing in the frame that isn't asked for:** no text, labels, logos, watermarks or hands.
- **Reuse one style line in every scene prompt,** word for word. For example:

  > Warm minimal interior, natural oak, Calacatta marble, bouclé and brushed brass, soft warm daylight, realistic architectural photography.

- **Attach references when the tool allows it.** Pass the material flat-lay, and any user reference photos, to each scene.

## Material flat-lay

- **File:** `materials-flatlay.png`
- **Shape:** portrait 4:5 when the board has a floor plan; landscape 3:2 when it doesn't, because the materials area is wider then.

```text
Top-down flat lay photograph of interior material samples: {material list with colours and finishes}. Samples overlap slightly like a designer's material board, arranged loosely in one cluster. {transparent background | pure white #FFFFFF background}. Soft daylight from the top left, true-to-life textures. No text, no labels, no hands, no other objects.
```

Use a transparent background when the tool supports it, so the samples sit straight on the board like cut-outs. Image tools rarely return true white; light grey shows up as a box on the page.

## Furniture piece

- **File:** `furniture-{n}.png`, numbered in spec order starting at 1
- **Shape:** match the piece. Use landscape 3:2 for sofas, desks, benches and tables, and square 1:1 for chairs, poufs and lamps. The board gives wider images more room, so a sofa ends up larger than a pouf.

```text
Studio product photograph of a {piece name}: {form, material and colour details}. Three-quarter front view, the whole piece in frame and centred with only a small margin, {transparent background | pure white background}. Soft even studio light, faint contact shadow. No props, no text.
```

Use a transparent background when the tool supports it; Codex `image_gen` does. Otherwise use pure white, never grey or off-white, so the board can blend it away.

## Scene

- **File:** `scene-{n}.png`, numbered in spec order starting at 1
- **Shape:** landscape 4:3. The board crops each photo to fit its frame.

```text
Photograph of a {zone or detail named in the brief} in a {space type and activity}. {2-3 key elements: furniture, joinery, lighting}. {Style line}. Eye-level view, 24-35mm lens, {lighting appropriate to the brief}, uncluttered, no people, no text, no watermark.
```

## Single material sample (optional)

Only needed when you want a photo of one sample instead of the drawn tile.

- **File:** `material-{n}.png`
- **Shape:** square, 1:1

```text
Close-up photograph of a {material name} sample, {finish}, filling the frame, even soft light, true-to-life texture. No text.
```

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
- **Shape:** portrait, 4:5

```text
Top-down flat lay photograph of interior material samples on a plain white surface: {material list with colours and finishes}. Samples overlap slightly like a designer's material board, arranged loosely in a cluster with white space around it. Soft daylight from the top left, gentle natural shadows, true-to-life textures. No text, no labels, no hands, no other objects.
```

## Furniture piece

- **File:** `furniture-{n}.png`, numbered in spec order starting at 1
- **Shape:** square, 1:1

```text
Studio product photograph of a {piece name}: {form, material and colour details}. Three-quarter front view, the whole piece in frame and centred, {transparent background | pure white background}. Soft even studio light, faint contact shadow. No props, no text.
```

Use a transparent background when the tool supports it; Codex `image_gen` does. Otherwise use pure white, never grey or off-white, so the board can blend it away.

## Scene

- **File:** `scene-{n}.png`, numbered in spec order starting at 1
- **Shape:** landscape 4:3. The board crops each photo to fit its frame.

```text
Photograph of a {area, such as client lounge} in a {space type}. {2-3 key elements: furniture, joinery, lighting}. {Style line}. Eye-level view, 24-35mm lens, natural light, uncluttered, no people, no text, no watermark.
```

## Single material sample (optional)

Only needed when you want a photo of one sample instead of the drawn tile.

- **File:** `material-{n}.png`
- **Shape:** square, 1:1

```text
Close-up photograph of a {material name} sample, {finish}, filling the frame, even soft light, true-to-life texture. No text.
```

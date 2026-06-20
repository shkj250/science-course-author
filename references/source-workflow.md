# Source Workflow

Use this reference whenever local PDFs/PPTX/image files, teacher handouts, lecture slides, past exam papers, handwritten questions, or external course research are part of the task.

## Simple Visual-First Workflow

Use this as the default workflow:

```text
PDF/PPTX/images -> pages/ PNGs -> AI visual understanding -> crop useful page regions or generate raster figures -> write Markdown
```

- Render PDF pages and PPTX slides to PNG when practical. The extractor does this automatically for PDFs when `pdftoppm` is installed, and for PPTX by using LibreOffice/soffice plus Python UNO to export slides directly to PNG.
- Treat `sources/<source>/pages/` as the only default visual intake folder. Do not extract embedded PDF images or PPTX media into separate `images/` or `media/` folders.
- For standalone image files, normalize or copy the image into that source's `pages/` folder so the later workflow is the same as PDF/PPTX pages.
- Use the PNGs as the primary source for formulas, diagrams, arrows, layout, and handwritten or scanned content.
- Keep `text.txt`/OCR as a search aid only. Do not copy raw extracted text into lesson files.
- Reuse course figures only when they are clear and conceptually useful.
- If a figure is cluttered, blurry, or has unreadable formulas, generate a clean raster schematic with ChatGPT image generation only after the required figure is specified precisely; verify the physics before using it.
- When the topic is diagram-dependent, plan to use images aggressively instead of explaining only in prose. Examples: circuit topology and polarity, free-body diagrams, electric or magnetic field patterns, thermodynamic process diagrams, flow devices, wave superposition, ray optics, and geometric constraints.
- Generated or redrawn figure labels should be Simplified Chinese by default, while conventional symbols such as `p`, `v`, `T`, `s`, `I`, `U`, `R`, and state numbers may remain as symbols.
- Write final Markdown as a clean explanation with `$...$` and `$$...$$` formulas, not as a cleaned-up dump of extracted text.

## Figure Generation Discipline

Before generating or redrawing a source-based figure, write a short figure specification in the working notes or nearby asset note. Include only information that is visible in the source or required by the physics:

- Source anchor: file plus page/slide/image and, for exams, question number when available.
- Purpose: what the learner must see from the figure.
- Required content: topology, geometry, labels, values, directions, polarities, axes, state order, boundary conditions, and measurement points.
- Required omissions: decorative elements, blurry background, unrelated text, and formulas that should be rendered in Markdown instead.
- Verification checklist: what must be checked after generation before the image is used.

For past-exam circuits and problem diagrams, reproduce the functional content exactly. A redrawn circuit must have the same connections, component types, component values, source orientation, node labels, current arrows, voltage polarities, switches, meters, and measurement points as the source. Do not invent a cleaner but different topology. If any symbol, value, or connection is uncertain, crop/zoom the source and ask for confirmation instead of generating from a guess.

## Local Source Intake

1. Scan the requested working folder for `.pdf`, `.pptx`, `.ppt`, and common image formats such as `.png`, `.jpg`, `.jpeg`, `.webp`, `.tif`, `.tiff`, and `.bmp`.
2. Run the bundled extractor from the skill directory:

```bash
python3 scripts/extract_learning_sources.py <working-folder> --out <topic-folder>/sources
```

Use `--no-render-pages` only when disk/time is a problem. Use `--render-dpi 220` or similar when PDF formulas are too small at the default resolution.
If PPTX rendering reports that the local UNO socket was blocked, rerun the extractor with permission to use LibreOffice's local UNO socket; do not fall back to PPTX-to-PDF conversion.

3. Read `source-manifest.md` and `source-manifest.json` before drafting any route or lesson.
4. Use extracted text to search for topic names, formula names, and page/slide anchors.
5. Use page/slide images under `pages/` to understand the actual content and decide which figures to reuse.

The extractor uses `pdftotext` for PDF text indexing and `pdftoppm` to render PDF pages to PNG under each source's `pages/` folder. It parses PPTX through the OOXML zip structure for slide and notes text; when LibreOffice/soffice and Python UNO are available, it exports each slide directly to PNG under `pages/` without converting through PDF. It does not extract embedded PDF/PPTX media by default. For standalone images it copies the image into `pages/page-001.*` and runs `tesseract` OCR when available. Legacy `.ppt` is reported as unsupported unless the environment has a converter; ask the user to provide `.pptx` or PDF when conversion is not available.

OCR and extracted text are not proof. Treat them as draft transcripts that must be checked against the original image/PDF page.

## Provenance Rules

- Keep source evidence tied to `file`, `page`, `slide`, or `note` whenever available.
- Keep exam/question evidence tied to `file`, `page` or `image`, and question number when available.
- For reused figures, crop clear regions from `pages/` into `assets/extracted/` and reference them with relative Markdown links.
- When a PDF has little extractable text, treat it as scanned/image-heavy and say that OCR or visual inspection may be needed.
- If a source is noisy, contradictory, incomplete, or seems wrong, record the uncertainty and cross-check with higher-quality sources.
- Never silently use a local file as authoritative just because it exists; compare it with established physics references.
- Preserve provenance in `sources/` manifests or indexes. Do not add source/citation sections to learner-facing lesson files unless requested.

## Past Exam And Handwritten Question Intake

When the folder contains past exam papers, problem sheets, screenshots, or handwritten photos:

1. Create or update `sources/exam-index.md`.
2. For each candidate problem, record source file, page/image, question number, OCR status, visual-check status, chapter mapping, and unresolved uncertainties.
3. Use OCR to accelerate transcription when available, but verify every symbol, number, unit, diagram label, and condition by visual inspection.
4. For PDFs, inspect rendered pages/screenshots when text extraction is sparse or when the problem contains handwriting, scanned text, diagrams, or formulas.
5. For standalone images, inspect the normalized `pages/page-001.*` image directly; crop/zoom if needed.
6. If recognition is not high-confidence, ask the user to confirm the ambiguous statement before solving or integrating it.
7. Once confirmed, place the question into the corresponding chapter's `例题` section with a detailed solution. Prefer exam questions over invented examples when they cover the same concept.
8. If a problem spans multiple chapters, place it in the chapter containing the main new idea and mention prerequisite steps inside the solution.
9. Keep provenance in `sources/exam-index.md`; do not clutter the learner-facing lesson with file paths unless the user asks.
10. When an exam problem includes a circuit, graph, apparatus, field pattern, ray diagram, geometry figure, or thermodynamic cycle, create a figure specification from the source before redrawing it. The generated or redrawn figure must match the problem's functional content exactly.

## Source Triage

Create brief notes before authoring:

- **Keep**: definitions, physical models, assumptions, core formulas, derivations, canonical examples, diagrams, common mistakes, homework-style problems.
- **Use images for**: any concept or problem where topology, geometry, direction, polarity, field shape, cycle order, or device structure matters. In circuits, include circuit diagrams and explicitly discuss node/mesh choices, current directions, voltage polarities, equivalent transformations, and measurement points.
- **Keep for examples**: confirmed past exam questions, especially those matching the course's notation, sign conventions, and recurring problem types.
- **Rewrite**: overly compressed derivations, unclear slide bullets, transcript-like fragments, formula lists without meaning. Expand them into detailed teaching explanations with intuition, assumptions, derivation steps, units, examples, and checks.
- **Discard or down-rank**: decorative slides, duplicated screenshots, administrative information, vague claims, OCR garbage, unsupported shortcuts.
- **Flag**: missing prerequisite knowledge, notation mismatches, unit/sign convention conflicts, formulas used outside their valid regime, and any low-confidence OCR/handwriting recognition.

## External Course Research

Use external research to learn how strong teachers sequence the topic and explain difficult parts. Prefer:

- MIT OpenCourseWare mechanics and electricity/magnetism courses.
- Feynman Lectures for conceptual depth and physical intuition.
- OpenStax or LibreTexts for open textbook structure and examples.
- HyperPhysics for compact concept maps and formula relationships.
- Khan Academy, NPTEL, or university lecture notes for alternate explanations and worked examples.

Record each useful external source in internal notes, the route source strategy, or a source manifest as appropriate. Do not add source sections to learner-facing lesson files unless requested. Summarize and synthesize; do not paste long copyrighted text.

## Conflict Resolution

When local materials and external sources disagree:

1. Check whether notation, sign convention, unit system, approximation, or course scope differs.
2. Prefer the convention used by the user's course when the learning goal is exam/course alignment.
3. Prefer standard textbook/physics convention when the user wants general understanding.
4. Explain the convention choice in the relevant lesson.

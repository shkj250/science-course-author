---
name: science-course-author
description: >-
  Author file-based Chinese learning materials for physics and engineering science topics such as mechanics, electricity, magnetism, waves, thermodynamics, circuits, and related applied mathematics. Use when the user wants Codex to learn from local PDF/PPTX/images, past exam papers, handwritten questions, or course materials; compare with reputable human-taught courses; produce a confirmable learning route first; then write detailed Markdown lesson files with renderable LaTeX formulas, step-by-step derivations, rich worked examples, verified diagrams, review questions, answers, and summaries. 中文触发：用于根据课件、PDF、PPT、图片、往年题、手写题、课堂资料、教材或讲义来生成中文学习路线、课程讲义、章节笔记、详细例题、公式推导、知识点总结、复习资料和自测题；适合用户说“帮我学物理/电路/力学/电磁学/热力学/波动光学”“根据老师课件写讲义”“整理历年题”“把题目放进对应章节详细讲解”等场景。 Do not use for ordinary programming-course generation unless programming is only a tool for explaining or visualizing a science concept.
---

# Science Course Author

## Overview

Create durable Chinese learning files for physics and engineering science instead of teaching mainly in chat. Use a visual-first workflow for local PDF/PPTX/image sources, write detailed Markdown lessons with renderable LaTeX, and keep source provenance in `sources/` artifacts rather than learner-facing citation sections unless requested.

## Core Workflow

1. **Clarify the learning target**
   - Ask only for missing high-impact information: topic, current background, target depth, exam/project/use case, deadlines, and whether local course files should dominate the result.
   - If the user already provided enough context, proceed with stated assumptions.

2. **Inspect local sources first**
   - Read `references/source-workflow.md` before processing PDF/PPTX/image files, exam papers, or handwritten materials.
   - Run `scripts/extract_learning_sources.py` when the working folder contains course PDFs/PPTX/images or when the user says they placed materials in the folder.
   - Prefer rendered page/slide PNGs for understanding; use extracted text only as a search index.

3. **Research strong teaching structures**
   - Use reputable course/textbook sources to shape chapter order, validate explanations, and resolve source conflicts.

4. **Create the outline gate**
   - Read `references/course-authoring.md` before writing the route.
   - Write `00-learning-route.md` first and stop for user confirmation.
   - The route must include `1 前备知识`, `2 所要学习的知识点和章节`, `3 总结计划`, source strategy, assumptions, and open uncertainties.
   - Do not write full lesson files until the user approves or explicitly asks to skip confirmation.

5. **Author lessons after confirmation**
   - Write lesson files in the folder, not as long chat responses.
   - Create prerequisite review material before main chapter files. Use `prerequisites/00-prerequisite-review.md` by default; if no review is needed, write a short baseline/assumptions note there instead of omitting it.
   - Follow `references/course-authoring.md` for lesson structure, detail level, worked examples, Markdown math, diagrams, summaries, and final validation.
   - Before generating or redrawing any figure, write a precise figure specification and verify the result against the source/domain model. For source-based exam diagrams, reproduce the functional content exactly or ask for confirmation.
   - Before finishing, run `scripts/validate_learning_markdown.py <topic-folder>` when lesson files were created or changed.
   - If the active environment permits delegated agents and the task is large, split source reading, course comparison, example checking, and diagram review into independent sub-agent tasks; keep final integration in the main agent.

## Output Defaults

- Language: Chinese.
- Format: Markdown with renderable LaTeX formulas. Use `$...$` for inline math and `$$...$$` for display math. Use `.tex` only when the user requests formal typesetting or the chapter is formula-dense enough to benefit from it.
- Folder layout: create a topic folder in the current working directory unless the user specifies a target folder.
- Figures: use useful source crops or verified raster diagrams with relative Markdown links; keep important formulas in Markdown rather than inside images.
- Learner-facing lessons: do not include standalone `来源`/citation sections by default; keep provenance in `sources/`.
- Final chat response: report created/updated file paths and verification status; do not duplicate full lessons in chat.

## Quality Rules

- Explain physical meaning before algebra when that improves understanding.
- Never skip important derivation steps; compress routine algebra only after the key idea is clear.
- Prefer detailed learner-facing explanations over compact summaries. For each non-trivial concept, include intuition, model assumptions, variable meanings, derivation logic, applicability, and at least one concrete use case.
- Make units, sign conventions, coordinate systems, approximations, and valid regimes explicit.
- Prefer examples that teach method transfer: conceptual example, derivation example, numerical example, and boundary-case example when appropriate.
- Mark uncertain extraction, OCR gaps, handwriting ambiguity, source conflicts, or unverified diagrams instead of forcing a confident synthesis.
- Do not copy long copyrighted passages from textbooks or course notes; summarize, derive independently, and cite.

## Bundled Resources

- `scripts/extract_learning_sources.py`: Extract PDF/PPTX/image text indexes and render or normalize visual sources into `pages/` PNG/image files when supporting tools are available.
- `scripts/validate_learning_markdown.py`: Check learner-facing Markdown for renderable math, extraction garbage, missing images, and invalid image files.
- `references/source-workflow.md`: Detailed PDF/PPTX/image, OCR, exam-question, and external-source workflow.
- `references/course-authoring.md`: Required file structure, route gate, Markdown math rules, lesson template, examples, diagrams, questions, and summaries.

## Example Requests

- “用 `$science-course-author` 帮我学静电场，当前文件夹有老师的课件。”
- “我想从零补牛顿力学，请先给学习路线，确认后再写讲义。”
- “读这些电路 PDF，提炼出能让我会做题的章节笔记和例题。”
- “我把往年期末题 PDF 和手写照片放进文件夹了，请识别后放进对应章节当详细例题。”

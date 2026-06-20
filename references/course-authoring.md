# Course Authoring Contract

Use this reference before writing `00-learning-route.md` or any lesson files.

## Folder Layout

Default to a topic folder under the current working directory:

```text
<topic-slug>/
  00-learning-route.md
  sources/
    source-manifest.md
    source-manifest.json
    exam-index.md
  assets/
    extracted/
    generated/
  prerequisites/
    00-prerequisite-review.md
  01-<chapter>.md
  02-<chapter>.md
  summary.md
```

Use fewer folders for small tasks, but keep `00-learning-route.md`, lesson files, `assets/`, and `summary.md` when writing a full course package.

## Outline Gate

Write `00-learning-route.md` first and stop before writing full lessons unless the user explicitly waived confirmation. Include:

- Topic, learner background, target depth, constraints, and assumptions.
- `1 前备知识`: what must be reviewed, why it matters, how deep to go, and which prerequisite review file(s) will be written before the main chapters.
- `2 所要学习的知识点和章节`: ordered chapters with goals, key formulas, example themes, and local/external source anchors.
- `3 总结计划`: what the final summary will contain, including core formulas, models, problem patterns, and common traps.
- Source strategy: local materials and trusted external courses checked, plus unresolved uncertainties. Keep this concise; detailed provenance belongs in `sources/` manifests/indexes, not in learner-facing lesson bodies.
- Confirmation request in the final response, not inside the file body.

## Prerequisite Review

After route confirmation and before writing `01-<chapter>.md`, create prerequisite review material. Use `prerequisites/00-prerequisite-review.md` by default. Do not skip this file in a full course package; if the learner already has all prerequisites, write a short baseline note stating the assumed background and quick checks.

The prerequisite review should include:

- Why each prerequisite matters for the target topic.
- The minimum concepts, formulas, units, sign conventions, diagrams, and mathematical tools needed.
- Short explanations and derivations only as deep as needed for the main course.
- At least one simple worked example for important prerequisites.
- Diagnostic self-check questions with direct answers.
- Links or references from later chapters when a prerequisite is used.

## Markdown And Formula Formatting

- Write learner-facing files in Markdown that renders directly.
- Use inline math as `$...$`.
- Use display math as:

```markdown
$$
Q = \Delta U + W
$$
```

- Use aligned derivations as:

```markdown
$$
\begin{aligned}
Q &= \Delta U + W \\
  &= mc_v(T_2-T_1)+W
\end{aligned}
$$
```

- Do not place formulas in fenced `tex` code blocks unless the user explicitly wants non-rendered source code.
- Do not put important formulas inside generated images. Prefer Markdown formulas next to the figure; use only minimal plain labels inside images.
- Keep prose and equations close: introduce what each equation means before or immediately after the formula.

## Lesson Template

Each chapter lesson should include:

1. `学习目标`: concrete abilities after reading.
2. `直觉图景`: physical picture, model assumptions, variables, coordinate/sign conventions.
3. `核心概念`: definitions and conceptual relations.
4. `公式推导`: derive step by step, with units and validity conditions.
5. `怎么用`: problem-solving procedure or decision checklist.
6. `例题`: worked examples are the center of the lesson.
7. `常见误区`: sign, units, limiting cases, hidden assumptions, notation traps.
8. `自测题`: short questions or calculation prompts.
9. `答案`: direct answers with enough reasoning to check understanding.

## Detail Standard

Write full teaching notes, not compressed slide summaries. For every non-trivial chapter:

- Start from the learner's likely confusion and build the physical picture before formulas.
- Define every important symbol, assumption, sign convention, coordinate choice, unit, and valid regime before using it in derivations or examples.
- Derive key formulas step by step. Show why each transformation is valid, and explain the physical meaning after major equations.
- Add method-transfer guidance: how to recognize the problem type, choose a model, select equations, check units, and test limiting cases.
- Use multiple worked examples when the concept is central or exam-relevant; follow the standard below.
- Include short self-check questions that test concepts, calculation setup, units, signs, and interpretation. Provide direct answers with enough reasoning for self-correction.
- Do not leave sections as bullet-only outlines unless the user asks for a compressed revision sheet.

## Worked Example Standard

Use examples to teach transfer, not only computation. For calculation-heavy chapters, include at least:

- One conceptual or diagram-based example.
- One symbolic derivation example.
- One numerical example with units.
- One boundary-case or common-mistake example when the topic is error-prone.

Every worked example should state known quantities, target quantity, model choice, formula selection, substitution/derivation steps, result, unit check, and interpretation.

When past exam questions are available:

- Transcribe the problem only after OCR plus visual verification.
- Put the problem into the chapter where its main concept belongs, even if it also touches earlier prerequisites.
- Label it as a past-exam style example or exam problem, but keep provenance details in `sources/exam-index.md` unless the user asks to show them in the lesson.
- Provide a detailed solution, not only a final answer. Include problem parsing, diagram interpretation, assumptions, sign convention, governing equations, algebra, numerical substitution, unit check, and a short exam-taking note.
- If a handwritten number, symbol, diagram label, or condition is uncertain, do not integrate the problem as solved; ask for confirmation or mark it as unresolved in the exam index.

## Images and Diagrams

- Use images whenever they materially improve understanding, not only as decoration. Diagram-dependent topics should normally include diagrams in both explanations and worked examples.
- For circuits, include and explain circuit diagrams whenever topology, equivalent transformation, node voltage, mesh current, current direction, voltage polarity, source orientation, or measurement location matters.
- Reuse valuable figures from local files when they directly support the explanation.
- For source-based redraws, follow `source-workflow.md` figure specification rules and record the source anchor.
- Store images under `assets/extracted/` or `assets/generated/`, reference them with relative Markdown links, and include a short caption.
- Do not paste full slide/page screenshots into lessons unless the whole page is genuinely the object of study. Prefer cropped, useful figures.
- Do not generate SVG assets by default. Use `.png` or `.webp` unless the user explicitly asks for vector output.
- Keep formulas in Markdown near the image. Generated figures should use minimal Simplified Chinese labels plus conventional symbols only when helpful.
- Validate diagrams before using them; if correctness is uncertain, omit, simplify, regenerate, or ask for confirmation.

## Summary File

Write `summary.md` after lessons are complete. It should contain:

- The smallest useful concept map for the topic.
- Core formulas, variables, units, assumptions, and valid regimes.
- Standard problem types and how to choose the method.
- Common mistakes and checks.
- A compact final exercise set with direct answers.

Do not include a bibliography/source section by default; keep provenance files in `sources/`.

## Final Validation

Before reporting completion after writing or changing lesson files, run:

```bash
python3 <skill-folder>/scripts/validate_learning_markdown.py <topic-folder>
```

Fix errors before finishing. Warnings can remain only when they are intentional and explained in the final response.

## Chat Discipline

Do not teach the full chapter in chat. Write or update files, then respond with concise status, paths, and remaining decisions.

---
name: project-report-ui-shell
description: Apply a fixed offline HTML interaction and visual shell to any technical project report, regardless of whether the project is about agents, RAG, ML, backend, frontend, systems, or tools. Use when the user wants reusable page style, typography, interactions, glossary UX, code block UX, TOC behavior, and font choices to stay consistent across different projects.
---

# Project Report UI Shell

Use this skill when the user wants to **standardize the HTML report shell** across different projects.

This skill is intentionally **project-agnostic**. It does not assume the repo is about agents, LLMs, RAG, or machine learning.

Its purpose is to keep these parts consistent across projects:

- page layout
- typography
- local font strategy
- code block appearance
- TOC behavior
- FAQ accordion behavior
- glossary interaction
- selected-text toolbar
- print behavior
- light-theme visual language

The content can change by project. The shell should stay stable.

## Core Principle

Split the work into two layers:

1. **Content layer**
   - project summary
   - architecture explanation
   - code walkthrough
   - glossary terms
   - interview questions

2. **Presentation shell**
   - HTML structure
   - CSS variables
   - font embedding
   - interaction patterns
   - reusable components

This skill only governs the second layer.

## What Should Stay Fixed

### 1. Global Layout

Prefer a stable desktop-first shell:

- outer centered container
- floating or sticky left TOC
- main reading column
- optional right code rail for source-reading sections

On narrower screens:

- collapse TOC above content or reduce to single column
- stack source explanation and code vertically

### 2. Visual Direction

Default look:

- GitHub-like light theme
- neutral gray-white surfaces
- restrained blue only for actionable emphasis
- generous whitespace
- strong reading hierarchy
- professional technical-report tone

Avoid:

- decorative gradients dominating the page
- high-saturation accent overload
- pill-heavy inline UI that interrupts reading
- dark theme by default unless the user explicitly wants it

### 3. Typography

Use a stable font system:

- body: readable sans-serif with Chinese fallback
- heading: slightly more editorial serif or strong display serif if it still feels professional
- code: embedded local monospace
- inline code and code blocks should share the same monospace family

If the user wants a fixed code font, embed local `woff2` and use `@font-face`.

Recommended pattern:

- code font for code blocks: `JetBrains Mono`
- note / annotation font for line-by-line comments: `Maple Mono`

Always keep local fallbacks.

### 4. Code Block UX

Keep these interactions stable across projects:

- line numbers
- copy button
- lightweight syntax highlighting
- indent guides similar to IDEs
- horizontally scrollable code area
- compact but readable line height
- code should still copy as raw code, without line numbers or annotation text

If there is a code-learning mode:

- allow line-by-line Chinese notes
- visually separate code from note text
- use a dedicated annotation font if requested

### 5. TOC Behavior

Keep the TOC shell reusable:

- sticky sidebar
- active section highlight
- smooth scroll
- include FAQ and glossary in TOC
- if document is long, prefer compressed spacing

Optional enhancement:

- collapse long second-level sections until active

### 6. FAQ Behavior

Treat FAQ as a reusable component, not project-specific styling.

Keep:

- accordion interaction
- default collapsed
- search box
- filter chips if needed
- expand all / collapse all

The FAQ content can vary by project, but the interaction pattern should stay fixed.

### 7. Glossary Behavior

Glossary should also be a reusable shell.

Keep:

- embedded glossary data
- click-to-open explanation
- glossary drawer / modal
- filterable categories
- search box
- selected-text toolbar with:
  - explain
  - find in page
  - external search

For正文术语触发：

- use subtle underline interaction
- avoid bright pill styling
- do not auto-link too aggressively
- avoid injecting glossary links into headings

### 8. Source Reading Pair Layout

When the report contains source walkthrough:

- left side: explanation
- right side: source card(s)
- source cards include file path and upstream link if available
- keep code rail visually lighter than the reading column

This layout should be optional by section. Do not force it where it harms readability.

### 9. Print Rules

Print should be a fixed part of the shell:

- hide floating controls
- hide copy buttons
- expand FAQ content in print
- reduce decorative shadows
- preserve readable contrast
- avoid broken code cards across pages when possible

## Fonts Strategy

If the user wants fonts fixed across projects:

- embed fonts locally under `assets/fonts/`
- use `@font-face`
- prefer `woff2`
- never rely on external font CDNs

Recommended stable setup:

- body: system/local CJK-safe sans stack
- code: `JetBrains Mono`
- annotations: `Maple Mono`

If the font is missing locally:

1. download from official source if allowed
2. store in project-local assets
3. wire it into CSS variables

## CSS Architecture

Keep a reusable token layer:

- `--bg`
- `--panel`
- `--panel-2`
- `--text`
- `--muted`
- `--line`
- `--accent`
- `--accent-strong`
- `--font-body`
- `--font-heading`
- `--font-mono`
- `--font-note-mono`

Do not hardcode the same colors repeatedly when a variable can express the design choice.

## Implementation Pattern

When applying this shell to a new project:

1. preserve the shell
2. swap the content sections
3. reuse the same interactive components
4. only add project-specific sections where needed
5. keep fonts and spacing consistent

## Deliverables

When the user asks for this style system, provide one or more of:

- a reusable HTML shell
- a style-spec prompt
- a generator script pattern
- a skill that applies the shell to arbitrary project content

## Validation Checklist

Before finalizing:

- HTML opens locally
- no external CSS or font dependency
- fonts resolve locally
- TOC works
- glossary drawer works
- selected-text toolbar works
- code copy still copies raw code
- FAQ expand/collapse works
- print CSS still hides controls

## When To Use This Instead Of A Content Skill

Use this skill when the user says things like:

- “I want this page style fixed across projects”
- “I don’t care whether the repo is about agents”
- “I mainly want the same interaction and typography”
- “I want a reusable report shell”
- “Keep the fonts and HTML behavior consistent”

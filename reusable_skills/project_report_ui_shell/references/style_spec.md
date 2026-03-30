# Project Report UI Shell Style Spec

This reference describes the stable UI shell that can be reused across technical project reports.

## Visual Baseline

- Theme: light
- Direction: GitHub Docs / engineering report
- Background: neutral off-white
- Surfaces: white / soft gray
- Accent: restrained blue
- Note accent: muted green for line annotations

## Typography

- Body:
  - `"Avenir Next", "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif`
- Headings:
  - `"Iowan Old Style", Georgia, "Songti SC", "STSong", serif`
- Code:
  - `"JetBrains Mono"`
- Line annotations:
  - `"Maple Mono"`

## Font Embedding Rule

Use local `@font-face` with `woff2`.

Recommended local assets:

- `assets/fonts/JetBrainsMono-Regular.woff2`
- `assets/fonts/JetBrainsMono-SemiBold.woff2`
- `assets/fonts/MapleMonoNormalNL-Regular.ttf.woff2`
- `assets/fonts/MapleMonoNormalNL-Medium.ttf.woff2`

## Layout

- Max width: wide technical report width
- Left sidebar:
  - sticky
  - compact TOC
- Main article:
  - strongest visual priority
- Optional code rail:
  - lighter chrome than main column
  - sticky when viewport allows

## Code Blocks

- line numbers
- indent guides
- copy button
- compact line height
- syntax colors closer to GitHub Light
- annotations must not be copied with code

## Glossary UX

- term trigger: subtle underline, not pill
- no glossary injection in headings
- drawer on click
- selected-text toolbar available in正文

## FAQ UX

- accordion
- quick search
- filter chips if useful
- expand all / collapse all

## Print Rules

- hide toolbar, floating controls, copy buttons
- expand collapsed FAQ sections
- reduce shadows and decorative chrome

## Do Not Change Without Strong Reason

- monospace font strategy
- glossary trigger style
- code block interaction model
- TOC interaction
- FAQ accordion model
- print behavior

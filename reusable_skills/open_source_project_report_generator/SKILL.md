---
name: open-source-project-report-generator
description: Generate a reusable offline HTML technical report for any GitHub open-source project, focused on source-code learning, interview Q&A, glossary, architecture explanation, and code-to-explanation mapping. Use when the user wants to turn an existing repository or an existing report into a study/interview report that can generalize across projects.
---

# Open Source Project Report Generator

Use this skill when the user wants to convert a GitHub repository into a reusable technical report for:

- source-code learning
- interview preparation
- glossary / terminology explanation
- architecture walkthrough
- HTML single-page presentation
- “left explanation, right code snippet” style study material

The goal is not to generate a generic summary page. The goal is to create a project-specific, evidence-backed report that stays close to the repo structure and execution flow.

## Inputs To Collect

Try to gather these from the user request or the workspace:

- project name
- GitHub repo URL or local repo path
- whether there is already an existing report to extend
- target audience
  - beginner learning
  - interview prep
  - architecture review
  - project showcase
- preferred output path
- preferred theme
  - light
  - GitHub-like
  - print-friendly
- project scenario
  - example: financial-report QA assistant, code agent runtime, RAG system, mobile agent

If some of these are missing, make reasonable assumptions and continue.

## Core Workflow

### 1. Build Repo Context First

Inspect the repository before writing the report.

Prioritize:

- `README`
- entry files
- runtime loop / main service path
- core modules
- adapters / providers / storage / tool layers
- config and deployment files
- tests if they reveal intended behavior

Use fast local inspection first. Use GitHub or official upstream files only when:

- the local workspace is incomplete
- the user explicitly wants official source mapping
- exact code references matter

### 2. Identify The Report Spine

Every project report should have a clear backbone. Pick one:

- main execution flow
- architecture layers
- request lifecycle
- training / inference pipeline
- retrieval / memory / tool loop

The report should follow this spine instead of becoming a loose pile of notes.

### 3. Extract A Small Set Of High-Value Files

Do not annotate every file. Pick the files that best explain the system:

- entrypoint
- main loop / orchestration
- context or state builder
- memory or storage layer
- tool or plugin registry
- adapter / provider abstraction
- scheduler / streaming / transport layer

For each selected file:

- explain why it matters
- map the key functions
- attach corresponding code snippets
- annotate the snippets in beginner-friendly Chinese if the audience is beginner-oriented

### 4. Generate Structured Sections

Use a stable section set, adapting names to the project:

1. What this project is
2. How to read this repo
3. Architecture overview
4. File-level deep dive
5. Execution flow / lifecycle
6. Memory / state / data flow
7. Tools / adapters / providers / extension points
8. Reliability / performance / token / cost considerations
9. Interview FAQ tied to the project
10. Glossary

Optional:

- benchmark / evaluation section
- domain use cases
- deployment / CI-CD section
- limitations and future improvements

### 5. Add Interview-Oriented Content

Do not write generic interview questions. Questions must map back to project structure.

For each question:

- give a project-specific answer
- point to relevant modules or files
- include a short “how to answer this in interview” block
- keep the tone technical, not overly casual

Recommended FAQ themes:

- architecture
- execution loop
- state / memory
- context handling
- retrieval or evidence flow
- provider or adapter abstraction
- tool calling
- streaming
- scheduling
- reliability and failure isolation
- performance and cost
- future optimization

### 6. Add Glossary

Glossary should be embedded in HTML or JS and should:

- explain core technical terms in simple Chinese
- include project-specific terms
- support click-to-explain from正文
- support selected-text actions when feasible

For each term, prefer this structure:

- concise definition
- what it means in this project
- where it appears in the project
- related terms

### 7. Keep Code And Explanation Connected

When building HTML:

- keep left-side narrative and right-side code rail when useful
- attach exact file paths and GitHub links if available
- use line numbers
- preserve copy buttons
- if beginner audience: add line-by-line Chinese notes

Important:

- code excerpts should be representative, not excessively long
- the report should explain why the code exists, not only what it says

### 8. Preserve Existing Reports When Present

If there is already an HTML report or markdown report:

- extend it rather than replacing it blindly
- preserve the existing learning spine when it is still valid
- do not discard useful source-reading content
- insert new modules in a way that still feels coherent

### 9. Output Style

Default output should be:

- single-file HTML
- local-open friendly
- no external CDN dependency
- print-friendly enough for A4
- professional, clear, engineering-oriented

Prefer:

- GitHub-like light UI
- clean hierarchy
- floating TOC
- FAQ accordion
- glossary drawer or modal
- back-to-top button

## Writing Rules

- Stay close to the repo, not generic theory
- Prefer exact module names and execution paths
- Explain tradeoffs, not just features
- Separate source of truth from memory / summary / cache
- If the project has a domain scenario, anchor the report to that scenario
- If the target reader is beginner-level, explain code in human terms

## Validation Checklist

Before finalizing:

- confirm output file exists
- confirm HTML opens locally without external dependencies
- verify embedded JS syntax if the page contains custom behavior
- verify key sections exist
- verify FAQ count if the user asked for a minimum
- verify glossary count if the user asked for a minimum
- verify code snippets still map to intended files

## Suggested Prompt Skeleton

If the user only wants a prompt instead of a full skill, use this skill to generate one that includes:

- project context
- target audience
- source-reading goal
- output structure
- glossary requirement
- interview FAQ requirement
- code-to-explanation mapping requirement
- HTML/UI requirements
- validation/output checklist

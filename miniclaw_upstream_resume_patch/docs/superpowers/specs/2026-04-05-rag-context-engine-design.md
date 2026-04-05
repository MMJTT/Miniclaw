# Miniclaw RAG And Context Engine Design

Date: 2026-04-05
Status: Proposed
Scope: Design only

## Summary

This document proposes a new context engine for Miniclaw that turns retrieval and compression into a product-level capability instead of a hidden implementation detail.

The core idea is a dual-mode system:

- Code mode builds a task-specific working set from repository structure, recent activity, relevant spans, and compact task state.
- General mode maintains a lightweight long-running task context using milestone summaries, layered memory, and digested tool outputs.

The intended product outcome is that Miniclaw feels more stable over long sessions, more accurate on code tasks, and more transparent about why specific context was selected.

## Goals

- Make RAG and context compression a visible Miniclaw differentiator.
- Improve code-task grounding without turning Miniclaw into a heavy platform.
- Keep long conversations usable without silently degrading model performance.
- Make context selection explainable to users and debuggable for developers.
- Preserve Miniclaw's lightweight identity through staged rollout and bounded complexity.

## Non-Goals

- Building a full vector database as a hard dependency.
- Reproducing proprietary Codex or Claude Code internals exactly.
- Adding large-scale semantic indexing before basic routing and budgeting are proven.
- Replacing the current memory system in one step.

## Current State

Miniclaw already has useful primitives:

- Query-aware layered memory in [memory.py](/Users/mijiatong/Code/Miniclaw/miniclaw_upstream_resume_patch/miniclaw/agent/memory.py)
- Workspace chunk retrieval in [retrieval.py](/Users/mijiatong/Code/Miniclaw/miniclaw_upstream_resume_patch/miniclaw/agent/retrieval.py)
- Prompt assembly in [context.py](/Users/mijiatong/Code/Miniclaw/miniclaw_upstream_resume_patch/miniclaw/agent/context.py)
- Token-aware history consolidation in [memory.py](/Users/mijiatong/Code/Miniclaw/miniclaw_upstream_resume_patch/miniclaw/agent/memory.py)

The main limitations are:

- Retrieval rescans and rechunks the workspace every turn.
- Ranking is mostly lexical overlap and substring matching.
- Code and general tasks share the same retrieval shape.
- Compression is mostly truncation plus memory consolidation, not workflow-aware state reduction.
- Users cannot easily tell what context was selected or discarded.

## External Inspiration

This design is informed by public documentation, not private source code.

- Codex emphasizes layered project guidance with `AGENTS.md`, configurable auto-compaction thresholds, thread compaction, and bounded tool-output history.
- Claude Code emphasizes hierarchical memory, recursive project guidance, manual compaction, and subagent-local context.

Useful public references:

- OpenAI Codex best practices on `AGENTS.md`: [developers.openai.com/codex/learn/best-practices](https://developers.openai.com/codex/learn/best-practices/#make-guidance-reusable-with-agentsmd)
- OpenAI Codex config reference: [developers.openai.com/codex/config-reference](https://developers.openai.com/codex/config-reference/)
- OpenAI Codex app server thread compaction: [developers.openai.com/codex/app-server](https://developers.openai.com/codex/app-server/)
- Anthropic Claude Code memory: [docs.anthropic.com/en/docs/claude-code/memory](https://docs.anthropic.com/en/docs/claude-code/memory)
- Anthropic Claude Code slash commands: [docs.anthropic.com/en/docs/claude-code/slash-commands](https://docs.anthropic.com/en/docs/claude-code/slash-commands)
- Anthropic Claude Code subagents: [docs.anthropic.com/en/docs/claude-code/sub-agents](https://docs.anthropic.com/en/docs/claude-code/sub-agents)

The key adaptation for Miniclaw is to keep the architecture lightweight while adopting the same product principles:

- hierarchical guidance
- bounded context budgets
- explicit compaction moments
- task-shaped working context
- explainability

## Proposed Architecture

Introduce a new `Context Orchestrator` between the agent loop and prompt builder.

Responsibilities:

- route each turn into `code` or `general` mode
- assemble a bounded working set
- compress old state into continuation-friendly summaries
- emit explainability metadata

Suggested module layout:

- `miniclaw/agent/context_orchestrator.py`
- `miniclaw/agent/retrieval_index.py`
- `miniclaw/agent/working_set.py`
- `miniclaw/agent/context_digest.py`

Existing modules should remain in place but shift roles:

- `retrieval.py` becomes lower-level retrieval helpers instead of the full policy layer
- `memory.py` continues to own long-term memory and episodic memory
- `context.py` remains responsible for final prompt assembly
- `loop.py` delegates context strategy to the orchestrator

## Mode Routing

Each turn is classified into one of two primary modes.

### Code Mode

Use for:

- repository understanding
- bug fixing
- code review
- symbol lookup
- editing existing files
- test failures
- stack traces

Signals:

- file paths or filenames
- code blocks
- error traces
- test names
- function or class identifiers
- recent file tool usage

### General Mode

Use for:

- open-ended conversation
- web-assisted tasks
- planning
- reminders
- knowledge questions
- personal productivity workflows

Signals:

- absence of code-oriented references
- stronger dependence on dialogue continuity than repository state

### Routing Policy

Start with heuristics rather than a model call. The classifier should be cheap, deterministic, and easy to debug. If routing uncertainty is high, default to general mode unless recent tool usage strongly indicates an active code task.

## Code Mode Design

Code mode replaces direct `top_k chunk` injection with a four-stage working-set pipeline.

### 1. Intent Classifier

Classify code requests into task types such as:

- `explain_code`
- `find_symbol`
- `review`
- `bugfix`
- `edit_existing`
- `test_failure`

This determines weighting, file budgets, and span budgets.

### 2. Candidate Files

Select files before selecting spans.

Candidate sources:

- explicit user-mentioned paths
- recently read or edited files
- lexical path matches
- symbol-name matches
- optional future structural index hits

Ranking signals:

- explicit mention boost
- recency boost
- task-type compatibility
- path and symbol overlap
- error or test-name overlap

### 3. Candidate Spans

Within selected files, retrieve structured spans instead of raw sliding windows.

Chunking rules:

- Python: module header, class blocks, function blocks
- Markdown: heading sections
- JSON, YAML, TOML: object or section blocks
- other text: paragraph-aware spans

Ranking signals:

- identifier overlap
- proximity to referenced lines or errors
- relation to active files
- file-header plus local-neighborhood pairing

Selection policy should prefer balanced coverage across several important files instead of overfitting a single file.

### 4. Working Set Builder

The final code-mode prompt payload should use fixed slots.

- `Task Frame`: one concise restatement of the current objective
- `Active Files`: the top 3 to 8 relevant files
- `Key Spans`: the highest-value code spans grouped by file
- `State Digest`: recent attempts, failures, and relevant tool outcomes
- `Decision Memory`: persistent constraints and repo-specific rules

This fixed-shape working set is the main architectural shift. Miniclaw stops acting like a generic RAG app and starts acting like a working-context planner.

## General Mode Design

General mode prioritizes continuity and cost control rather than repository recall.

### Context Layers

- `Recent Turns`: the newest 4 to 8 turns in raw form
- `Milestone Summary`: structured continuation summary
- `User Memory`: preferences, facts, and durable constraints
- `External Digest`: compressed results from tools such as web fetch, shell, or file reads

### Milestone Summary

Old dialogue should be compressed into a fixed structure rather than a generic paragraph.

- `Current Goal`
- `Confirmed Facts`
- `Decisions Made`
- `Open Questions`
- `Next Useful Step`

This summary is designed for continuation, not archival readability.

### External Digests

Large tool results should be converted into compact digests by default.

Examples:

- web digest: topic, key findings, source URL, unresolved uncertainty
- shell digest: command intent, result, failure mode, whether raw output is still needed
- file digest: file purpose, important content, follow-up reason to reopen

Raw outputs remain available for re-read but should not remain in the default working context unless explicitly needed.

## Compression Policy

Compression should happen at milestones, not every turn.

### Soft Trigger

When prompt usage crosses a configurable budget threshold, create summaries but keep most raw history temporarily.

Suggested initial threshold:

- 45% to 55% of available prompt budget

### Hard Trigger

When context approaches risk levels, discard distant raw turns and retain:

- recent turns
- milestone summary
- layered memory
- active digests

Suggested initial threshold:

- 65% to 75% of available prompt budget

### Phase Trigger

Compress aggressively when:

- a subtask completes
- a large tool-heavy phase ends
- the user changes goals
- a code task moves from diagnosis to implementation

This mirrors public compaction guidance from OpenAI: compact at major milestones rather than every turn.

## Explainability

Miniclaw should expose lightweight context metadata, even if the default UI does not show all of it.

Suggested metadata:

- active mode
- selected files
- selected memory hits
- selected digests
- compression state
- dropped context categories
- token allocation by category

Suggested user-visible affordances:

- mode badge: `code` or `general`
- context summary panel or debug command
- natural notification when milestone compaction occurs

Example:

`I compressed the earlier planning phase into a milestone summary so we can keep working without carrying the full raw history.`

## Data Model

Suggested internal structures:

### `TurnMode`

- `code`
- `general`

### `WorkingSet`

- `mode`
- `task_frame`
- `active_files`
- `spans`
- `memory_blocks`
- `digests`
- `token_budget`
- `token_usage`
- `selection_reasons`

### `MilestoneSummary`

- `goal`
- `confirmed_facts`
- `decisions`
- `open_questions`
- `next_step`
- `source_turn_range`

### `ContextDigest`

- `kind`
- `source`
- `summary`
- `needs_raw_reopen`

## Rollout Plan

### Phase 0: Instrumentation

Add observability before major behavior changes.

Track:

- retrieval latency
- files scanned per turn
- spans selected per turn
- prompt token composition
- tool-output token share
- compression events

### Phase 1: Code Working Set

Deliver the first visible product improvement.

- add mode routing
- add candidate file stage
- add structured code spans
- build fixed-slot working set
- emit explainability metadata

This is the first milestone that should be marketed as a feature.

### Phase 2: General Milestone Compression

- add milestone summaries
- add external digests
- add soft and hard compression triggers
- keep recent raw turns plus structured continuation state

### Phase 3: Persistence And Recovery

- add working-set cache
- add incremental retrieval index
- persist milestone summaries and digests
- restore compact state during resumed sessions

### Phase 4: Advanced Enhancements

- task-specific review and bugfix strategies
- lightweight structural symbol index
- subagent-local working sets
- future semantic ranking if justified by measured gains

## Success Metrics

### User-Facing

- fewer context-loss failures in long sessions
- higher perceived code relevance
- better continuity after tool-heavy turns
- clearer user trust through explainability

### System

- reduction in per-turn workspace scan cost
- lower average retrieval token usage
- stable or improved task completion quality
- lower rate of unnecessary rereads
- lower long-session degradation rate

## Risks

### Too Much Complexity

Risk:

- the context engine becomes heavier than Miniclaw's product identity supports

Mitigation:

- phase rollout
- keep heuristics first
- only add persistent indexes after measuring need

### Wrong Mode Routing

Risk:

- a code task is treated as general or vice versa

Mitigation:

- route by explicit signals
- bias toward code mode when recent file work exists
- expose mode in debug metadata for tuning

### Summary Drift

Risk:

- milestone summaries subtly distort original intent

Mitigation:

- fixed summary schema
- milestone-based compaction
- keep recent raw turns alongside summaries

### Explainability Noise

Risk:

- too much context metadata overwhelms users

Mitigation:

- default to concise hints
- keep full detail behind an opt-in debug surface

## Recommendation

Proceed with Phase 0 and Phase 1 first, but package Phase 1 as the first public-facing version of the feature.

The recommended product framing is:

- `Code mode`: builds a transparent working set from your codebase
- `General mode`: maintains milestone-based task context for long-running conversations

This positioning keeps Miniclaw lightweight while giving retrieval and compression a distinctive, user-understandable identity.

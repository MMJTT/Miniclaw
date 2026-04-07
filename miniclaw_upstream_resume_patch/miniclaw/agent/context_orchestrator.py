"""Deterministic context routing for code and general turns."""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from miniclaw.agent.memory import MemoryStore
from miniclaw.agent.retrieval import build_code_working_set, retrieve_workspace_selection
from miniclaw.agent.working_set import ContextSelection, ContextTelemetry, WorkingSet, render_working_set

_FILE_TOOL_NAMES = {"read_file", "edit_file", "write_file"}
_GENERAL_SIGNAL_RE = re.compile(
    r"\b(plan|planning|roadmap|outline|strategy|brainstorm|draft|schedule|timeline)\b",
    re.IGNORECASE,
)
_CODE_FOLLOW_UP_RE = re.compile(
    r"(traceback|stack trace|syntaxerror|typeerror|nameerror|valueerror|importerror|"
    r"modulenotfounderror|error|bug|fix|failing|test(?:s)?|refactor|rename|edit|change|"
    r"imports?|file|function|class|module|line|lines|def\b)",
    re.IGNORECASE,
)
_TRACEBACK_SIGNAL_RE = re.compile(
    r"(traceback \(most recent call last\)|stack trace|syntaxerror|typeerror|nameerror|"
    r"valueerror|importerror|modulenotfounderror|pytest|failing test|test failure)",
    re.IGNORECASE,
)
_CODE_SIGNAL_RE = re.compile(
    r"(```|`[^`]+`|/\S+\.(?:py|md|toml|json|yaml|yml|txt)\b|\bdef\b|\bclass\b|file\s+\")",
    re.IGNORECASE,
)


class ContextOrchestrator:
    """Route a turn into code or general context selection."""

    def __init__(self, workspace: Path, memory_store: MemoryStore | None = None) -> None:
        self.workspace = workspace.expanduser().resolve()
        self.memory_store = memory_store or MemoryStore(self.workspace)

    def select_context(
        self,
        query: str,
        history: Sequence[dict[str, Any]] | None = None,
        *,
        top_k: int = 6,
        include_globs: list[str] | None = None,
        max_chars: int = 3_000,
    ) -> ContextSelection:
        """Return the best context selection for the given turn."""
        recent_files = self._extract_recent_files(history or [])
        mode = self._route_mode(query, recent_files)
        if mode == "code":
            return self._build_code_context(
                query=query,
                recent_files=recent_files,
                top_k=top_k,
                include_globs=include_globs,
                max_chars=max_chars,
            )
        return self._build_general_context(
            query=query,
            recent_files=recent_files,
            top_k=top_k,
            include_globs=include_globs,
            max_chars=max_chars,
        )

    @classmethod
    def _route_mode(cls, query: str, recent_files: Sequence[str]) -> str:
        normalized = cls._normalize_query(query)
        if not normalized:
            return "general"
        if _TRACEBACK_SIGNAL_RE.search(normalized) or _CODE_SIGNAL_RE.search(normalized):
            return "code"
        if _GENERAL_SIGNAL_RE.search(normalized):
            return "general"
        if recent_files and cls._looks_like_code_follow_up(normalized):
            return "code"
        return "general"

    def _build_general_context(
        self,
        *,
        query: str,
        recent_files: Sequence[str],
        top_k: int,
        include_globs: list[str] | None,
        max_chars: int,
    ) -> ContextSelection:
        memory_context = self.memory_store.build_layered_memory_context(
            query,
            memory_top_k=top_k,
            episode_top_k=top_k,
            max_chars=max_chars,
        )
        workspace_context, workspace_telemetry = retrieve_workspace_selection(
            query=query,
            workspace=self.workspace,
            top_k=top_k,
            include_globs=include_globs,
            max_chars=max_chars,
            recent_paths=list(recent_files),
        )

        working_set = WorkingSet(
            task_frame=query.strip() or "Workspace selection",
            active_files=[],
            key_spans=[],
            state_digest=[memory_context] if memory_context else [],
            decision_memory=[workspace_context] if workspace_context else [],
        )
        rendered = render_working_set(working_set, max_chars=max_chars)
        telemetry = ContextTelemetry(
            turn_mode="general",
            selected_file_count=workspace_telemetry.selected_file_count,
            selected_span_count=workspace_telemetry.selected_span_count,
            state_digest_count=len(working_set.state_digest),
            decision_memory_count=len(working_set.decision_memory),
            rendered_chars=len(rendered),
        )
        return ContextSelection(working_set=working_set, telemetry=telemetry)

    def _build_code_context(
        self,
        *,
        query: str,
        recent_files: Sequence[str],
        top_k: int,
        include_globs: list[str] | None,
        max_chars: int,
    ) -> ContextSelection:
        working_set, base_telemetry = build_code_working_set(
            query=query,
            workspace=self.workspace,
            top_k=top_k,
            include_globs=include_globs,
            recent_paths=list(recent_files),
            max_chars=max_chars,
        )

        long_term_hits = self.memory_store.search_long_term_memory(query, top_k=top_k)
        episodic_hits = self.memory_store.search_episodic_memory(query, top_k=top_k)
        working_set.state_digest = []
        for hit in long_term_hits:
            text = self._stringify_hit(hit)
            if text:
                working_set.state_digest.append(text)
        working_set.decision_memory = [
            summary
            for summary in (self._format_episode(record) for record in episodic_hits)
            if summary
        ]

        rendered = render_working_set(working_set, max_chars=max_chars)
        telemetry = ContextTelemetry(
            turn_mode="code",
            selected_file_count=base_telemetry.selected_file_count or len(working_set.active_files),
            selected_span_count=base_telemetry.selected_span_count or len(working_set.key_spans),
            state_digest_count=len(working_set.state_digest),
            decision_memory_count=len(working_set.decision_memory),
            rendered_chars=len(rendered),
        )
        return ContextSelection(working_set=working_set, telemetry=telemetry)

    @staticmethod
    def _normalize_query(query: str) -> str:
        return re.sub(r"\s+", " ", query or "").strip().lower()

    @staticmethod
    def _looks_like_code_follow_up(query: str) -> bool:
        return bool(_CODE_FOLLOW_UP_RE.search(query))

    @classmethod
    def _extract_recent_files(cls, history: Sequence[dict[str, Any]]) -> list[str]:
        messages = list(history)
        start = 0
        for index in range(len(messages) - 1, -1, -1):
            if messages[index].get("role") == "user":
                start = index + 1
                break

        files: list[str] = []
        seen: set[str] = set()
        for message in reversed(messages[start:]):
            if message.get("role") != "assistant":
                continue
            for tool_call in message.get("tool_calls") or []:
                tool_name, arguments = cls._tool_call_details(tool_call)
                if tool_name not in _FILE_TOOL_NAMES:
                    continue
                for path in cls._extract_paths(arguments):
                    if path not in seen:
                        seen.add(path)
                        files.append(path)
        return files

    @staticmethod
    def _tool_call_details(tool_call: Any) -> tuple[str, Any]:
        if isinstance(tool_call, dict):
            name = tool_call.get("name")
            if not name and isinstance(tool_call.get("function"), dict):
                name = tool_call["function"].get("name")
            arguments = tool_call.get("arguments")
            if arguments is None and isinstance(tool_call.get("function"), dict):
                arguments = tool_call["function"].get("arguments")
            return str(name or ""), arguments

        name = getattr(tool_call, "name", "")
        arguments = getattr(tool_call, "arguments", None)
        return str(name or ""), arguments

    @classmethod
    def _extract_paths(cls, arguments: Any) -> list[str]:
        if isinstance(arguments, str):
            try:
                parsed = json.loads(arguments)
            except Exception:
                return []
            return cls._extract_paths(parsed)

        if isinstance(arguments, list):
            paths: list[str] = []
            for item in arguments:
                paths.extend(cls._extract_paths(item))
            return paths

        if not isinstance(arguments, dict):
            return []

        paths: list[str] = []
        for key in ("path", "file_path", "file", "filename"):
            value = arguments.get(key)
            if isinstance(value, str) and value.strip():
                paths.append(value.strip())
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, str) and item.strip():
                        paths.append(item.strip())

        extra_paths = arguments.get("paths")
        if isinstance(extra_paths, list):
            for value in extra_paths:
                if isinstance(value, str) and value.strip():
                    paths.append(value.strip())

        return paths

    @staticmethod
    def _stringify_hit(hit: Any) -> str:
        if isinstance(hit, str):
            return hit.strip()
        return str(hit).strip()

    @staticmethod
    def _format_episode(record: Any) -> str:
        if not isinstance(record, dict):
            return str(record).strip()
        summary = str(record.get("summary", "")).strip()
        timestamp = str(record.get("timestamp", "")).strip()
        if timestamp and summary:
            return f"[{timestamp[:16]}] {summary}"
        return summary

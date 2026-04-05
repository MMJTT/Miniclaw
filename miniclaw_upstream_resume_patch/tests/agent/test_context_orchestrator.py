from pathlib import Path

import pytest

from miniclaw.agent.retrieval import (
    build_code_working_set,
    collect_candidate_files,
    collect_candidate_spans,
    retrieve_workspace_selection,
    retrieve_workspace_context,
)
from miniclaw.agent.working_set import WorkingSet


@pytest.fixture()
def workspace(tmp_path: Path) -> Path:
    app_dir = tmp_path / "app"
    tests_dir = tmp_path / "tests"
    app_dir.mkdir()
    tests_dir.mkdir()

    (app_dir / "service.py").write_text(
        '\n'.join(
            [
                '"""Service helpers."""',
                "",
                "from typing import Final",
                "",
                'SERVICE_NAME: Final[str] = "service"',
                "",
                "class Service:",
                "    def run(self) -> str:",
                "        return SERVICE_NAME",
                "",
                "def build_service() -> Service:",
                "    return Service()",
                "",
            ]
        ),
        encoding="utf-8",
    )
    (tests_dir / "test_service.py").write_text(
        '\n'.join(
            [
                "from app.service import build_service",
                "",
                "",
                "def test_build_service() -> None:",
                '    assert build_service().run() == "service"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "notes.md").write_text(
        "\n".join(
            [
                "# Service Notes",
                "",
                "Keep the service surface area small.",
                "",
                "## Follow-up",
                "",
                "Check deployment wiring and documentation.",
                "",
            ]
        ),
        encoding="utf-8",
    )

    return tmp_path


def test_collect_candidate_files_prioritizes_explicit_and_recent_paths(workspace: Path) -> None:
    candidates = collect_candidate_files(
        "service",
        workspace,
        top_k=3,
        explicit_paths=["notes.md"],
        recent_paths=["app/service.py"],
    )

    assert candidates[:2] == ["notes.md", "app/service.py"]
    assert "tests/test_service.py" in candidates


def test_collect_candidate_spans_prefers_structured_python_blocks(workspace: Path) -> None:
    candidate_files = ["app/service.py", "notes.md"]

    spans = collect_candidate_spans(
        "service",
        workspace,
        candidate_files,
        top_k=4,
    )

    assert spans[0].path == "app/service.py"
    assert spans[1].path == "app/service.py"
    preamble_span = next(
        span for span in spans if span.path == "app/service.py" and span.start_line == 1
    )
    assert preamble_span.end_line == 6
    assert preamble_span.excerpt.startswith(
        '"""Service helpers."""\n\nfrom typing import Final\n\nSERVICE_NAME: Final[str] = "service"'
    )
    assert "class Service" not in preamble_span.excerpt
    assert "class Service" in spans[1].excerpt or "def build_service" in spans[1].excerpt
    assert any(span.path == "notes.md" and span.excerpt.startswith("# Service Notes") for span in spans)


def test_retrieve_workspace_selection_returns_context_and_stats(workspace: Path) -> None:
    context, stats = retrieve_workspace_selection(
        "service",
        workspace,
        top_k=3,
        explicit_paths=["notes.md"],
        recent_paths=["app/service.py"],
    )

    assert "# Task Frame" in context
    assert "# Active Files" in context
    assert "# Key Spans" in context
    assert "notes.md" in context
    assert stats.turn_mode == "code"
    assert stats.selected_file_count == 3
    assert stats.selected_span_count >= 1
    assert stats.rendered_chars == len(context)


def test_retrieve_workspace_context_keeps_legacy_snippet_format(workspace: Path) -> None:
    context = retrieve_workspace_context(
        "service",
        workspace,
        top_k=3,
    )

    assert "# Retrieved Workspace Context" in context
    assert "Reference only." in context
    assert "# Task Frame" not in context
    assert "## app/service.py" in context


def test_build_code_working_set_produces_fixed_slot_working_set_and_telemetry(workspace: Path) -> None:
    working_set, stats = build_code_working_set(
        "service",
        workspace,
        top_k=3,
        explicit_paths=["notes.md"],
        recent_paths=["app/service.py"],
    )

    assert isinstance(working_set, WorkingSet)
    assert working_set.task_frame == "service"
    assert working_set.active_files == ["notes.md", "app/service.py", "tests/test_service.py"]
    assert working_set.key_spans
    assert working_set.key_spans[0].path == "app/service.py"
    preamble_span = next(
        span for span in working_set.key_spans if span.path == "app/service.py" and span.start_line == 1
    )
    assert preamble_span.end_line == 6
    assert preamble_span.excerpt.startswith(
        '"""Service helpers."""\n\nfrom typing import Final\n\nSERVICE_NAME: Final[str] = "service"'
    )
    assert "class Service" not in preamble_span.excerpt
    assert any(
        "class Service" in span.excerpt or "def build_service" in span.excerpt
        for span in working_set.key_spans
    )
    assert working_set.state_digest == []
    assert working_set.decision_memory == []
    assert stats.turn_mode == "code"
    assert stats.selected_file_count == len(working_set.active_files)
    assert stats.selected_span_count == len(working_set.key_spans)
    assert stats.rendered_chars > 0


def test_collect_candidate_spans_prefers_best_file_over_weak_unrelated_spans(workspace: Path) -> None:
    spans = collect_candidate_spans(
        "service",
        workspace,
        ["app/service.py", "notes.md"],
        top_k=2,
    )

    assert [span.path for span in spans] == ["app/service.py", "app/service.py"]

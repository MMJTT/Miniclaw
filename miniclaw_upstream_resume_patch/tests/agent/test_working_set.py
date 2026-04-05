import json

import pytest

from miniclaw.agent.working_set import (
    ContextSelection,
    ContextTelemetry,
    SelectedSpan,
    WorkingSet,
    render_working_set,
)


def test_render_working_set_keeps_multiline_spans_nested_and_sections_ordered() -> None:
    working_set = WorkingSet(
        task_frame="Fix the working-set rendering.",
        active_files=["miniclaw/agent/working_set.py", "miniclaw/config/schema.py"],
        key_spans=[
            SelectedSpan(
                path="miniclaw/agent/working_set.py",
                start_line=12,
                end_line=34,
                excerpt="def render_working_set(...):\n# State Digest\nreturn rendered",
            ),
            SelectedSpan(
                path="miniclaw/config/schema.py",
                start_line=20,
                end_line=28,
                excerpt="AgentDefaults picks up new context limits.",
            ),
        ],
        state_digest=[
            "Keep UI metadata free of raw prompt text.",
            "Render the same section order every time.",
        ],
        decision_memory=[
            "Prefer compact summaries over raw dumps.",
            "Expose counts rather than content in metadata.",
        ],
    )

    rendered = render_working_set(working_set, max_chars=3_000)

    assert rendered.index("# Task Frame") < rendered.index("# Active Files") < rendered.index("# Key Spans")
    assert rendered.index("# Key Spans") < rendered.index("# State Digest") < rendered.index("# Decision Memory")
    assert "miniclaw/agent/working_set.py" in rendered
    assert "miniclaw/config/schema.py" in rendered
    assert "def render_working_set(...):" in rendered
    assert rendered.splitlines().count("# State Digest") == 1
    assert "    # State Digest" in rendered
    assert "    return rendered" in rendered
    assert "AgentDefaults picks up new context limits." in rendered
    assert "Keep UI metadata free of raw prompt text." in rendered
    assert "Render the same section order every time." in rendered
    assert "Prefer compact summaries over raw dumps." in rendered
    assert "Expose counts rather than content in metadata." in rendered


def test_render_working_set_groups_files_spans_memory_and_digests() -> None:
    working_set = WorkingSet(
        task_frame="Fix the working-set rendering.",
        active_files=["miniclaw/agent/working_set.py"],
        key_spans=[
            SelectedSpan(
                path="miniclaw/agent/working_set.py",
                start_line=12,
                end_line=31,
                excerpt="Render fixed prompt sections.",
            )
        ],
        state_digest=["Keep UI metadata free of raw prompt text."],
        decision_memory=["Prefer compact summaries over raw dumps."],
    )

    rendered = render_working_set(working_set, max_chars=3_000)

    assert "# Task Frame" in rendered
    assert "# Active Files" in rendered
    assert "# Key Spans" in rendered
    assert "# State Digest" in rendered
    assert "# Decision Memory" in rendered
    assert "miniclaw/agent/working_set.py" in rendered
    assert "Render fixed prompt sections." in rendered
    assert "Keep UI metadata free of raw prompt text." in rendered
    assert "Prefer compact summaries over raw dumps." in rendered


def test_render_working_set_keeps_multiline_digest_and_memory_items_nested() -> None:
    working_set = WorkingSet(
        task_frame="Frame",
        active_files=["miniclaw/agent/working_set.py"],
        key_spans=[],
        state_digest=["Digest line one\n# Decision Memory\ndigest line three"],
        decision_memory=["Memory line one\n# State Digest\nmemory line three"],
    )

    rendered = render_working_set(working_set, max_chars=3_000)

    assert rendered.splitlines().count("# State Digest") == 1
    assert rendered.splitlines().count("# Decision Memory") == 1
    assert "  # Decision Memory" in rendered
    assert "  # State Digest" in rendered
    assert "Digest line one" in rendered
    assert "memory line three" in rendered


def test_render_working_set_preserves_later_sections_with_large_span_excerpts() -> None:
    working_set = WorkingSet(
        task_frame="Frame",
        active_files=["miniclaw/agent/working_set.py"],
        key_spans=[
            SelectedSpan(
                path="miniclaw/agent/working_set.py",
                start_line=10,
                end_line=200,
                excerpt="\n".join(["x" * 90 for _ in range(12)]),
            )
        ],
        state_digest=["Digest survives"],
        decision_memory=["Memory survives"],
    )

    rendered = render_working_set(working_set, max_chars=240)

    assert "# State Digest" in rendered
    assert "# Decision Memory" in rendered
    assert "Digest survives" in rendered
    assert "Memory survives" in rendered


def test_context_selection_to_metadata_exposes_telemetry_and_dropped_categories() -> None:
    working_set = WorkingSet(
        task_frame="Frame",
        active_files=["miniclaw/agent/working_set.py"],
        key_spans=[],
        state_digest=["Digest"],
        decision_memory=["Memory"],
    )
    selection = ContextSelection(
        working_set=working_set,
        telemetry=ContextTelemetry(
            turn_mode="code",
            selected_file_count=1,
            selected_span_count=0,
            state_digest_count=1,
            decision_memory_count=1,
            rendered_chars=1234,
        ),
        dropped_categories=("web", "tool_results"),
    )

    metadata = selection.to_metadata()

    assert "working_set" not in metadata
    assert metadata["telemetry"] == {
        "turn_mode": "code",
        "selected_file_count": 1,
        "selected_span_count": 0,
        "state_digest_count": 1,
        "decision_memory_count": 1,
        "rendered_chars": 1234,
    }
    assert metadata["dropped_categories"] == ["web", "tool_results"]
    assert json.dumps(metadata)


def test_selected_span_rejects_non_positive_start_line() -> None:
    with pytest.raises(ValueError):
        SelectedSpan(path="miniclaw/agent/working_set.py", start_line=0, end_line=1, excerpt="x")


def test_selected_span_rejects_end_before_start() -> None:
    with pytest.raises(ValueError):
        SelectedSpan(path="miniclaw/agent/working_set.py", start_line=3, end_line=2, excerpt="x")

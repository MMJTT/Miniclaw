import pytest
from pydantic import ValidationError

from miniclaw.config.schema import AgentDefaults


def test_agent_defaults_include_context_working_set_limits() -> None:
    defaults = AgentDefaults()

    assert defaults.context_code_file_limit == 6
    assert defaults.context_code_span_limit == 8
    assert defaults.context_recent_file_window == 12


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("context_code_file_limit", 0),
        ("context_code_span_limit", -1),
        ("context_recent_file_window", 0),
    ],
)
def test_agent_defaults_reject_non_positive_context_working_set_limits(field_name: str, value: int) -> None:
    with pytest.raises(ValidationError):
        AgentDefaults(**{field_name: value})

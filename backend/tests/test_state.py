
import pytest

from app.agents.state import AgentState, AgentStatus


def test_initial_status():

    state = AgentState("Create a campaign")

    assert state.status == AgentStatus.PENDING


def test_valid_transition():

    state = AgentState("Create a campaign")

    state.update_status(AgentStatus.PLANNING)
    state.update_status(AgentStatus.RUNNING)
    state.update_status(AgentStatus.COMPLETED)

    assert state.status == AgentStatus.COMPLETED


def test_invalid_transition():

    state = AgentState("Create a campaign")

    with pytest.raises(ValueError):
        state.update_status(AgentStatus.COMPLETED)


def test_failure_transition():

    state = AgentState("Create a campaign")

    state.update_status(AgentStatus.PLANNING)
    state.fail("Tool execution failed")

    assert state.status == AgentStatus.FAILED
    assert state.error == "Tool execution failed"

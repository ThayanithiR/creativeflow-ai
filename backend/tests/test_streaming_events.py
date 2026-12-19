
import asyncio

from fastapi.testclient import TestClient

from app.agents.router import execute_plan
from app.schemas.agent import AgentPlan, PlanStep
from app.agents import router
from app.main import app, conversation_manager


client = TestClient(app)


def test_execution_emits_progress_events(monkeypatch):
    events = []

    async def capture_event(event):
        events.append(event)

    def mock_generate(description, context):
        return {
            "status": "completed",
            "output": {
                "asset_id": "stream-test-image",
                "provider": "mock"
            }
        }

    monkeypatch.setattr(router, "get_tool", lambda name: mock_generate)

    plan = AgentPlan(
        goal="Generate an advertisement",
        steps=[
            PlanStep(
                step_id="task_1",
                tool_name="image_generate",
                description="Create a running shoe advertisement"
            )
        ]
    )

    result = asyncio.run(execute_plan(plan, on_event=capture_event))

    event_types = [event["type"] for event in events]

    assert result["status"] == "completed"
    assert event_types == [
        "planning",
        "execution_started",
        "step_started",
        "step_completed",
        "execution_completed"
    ]


def test_execution_emits_error_event(monkeypatch):
    events = []

    async def capture_event(event):
        events.append(event)

    def mock_generate(description, context):
        raise RuntimeError("Mock provider failure")

    monkeypatch.setattr(router, "get_tool", lambda name: mock_generate)

    plan = AgentPlan(
        goal="Generate an image",
        steps=[
            PlanStep(
                step_id="task_1",
                tool_name="image_generate",
                description="Create a product image"
            )
        ]
    )

    result = asyncio.run(execute_plan(plan, on_event=capture_event))

    assert result["status"] == "failed"
    assert any(event["type"] == "error" for event in events)
    assert not any(event["type"] == "execution_completed" for event in events)


def test_stream_endpoint_emits_progress_and_result(monkeypatch):
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    def mock_generate(description, context):
        return {
            "status": "completed",
            "output": {
                "asset_id": "stream-endpoint-image",
                "url": "/generated/stream-endpoint-image.png",
                "description": description,
                "provider": "mock"
            }
        }

    monkeypatch.setattr(router, "get_tool", lambda name: mock_generate)

    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        json={"message": "Create an advertisement for running shoes"}
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]

    body = response.text

    assert '"type": "planning"' in body
    assert '"type": "step_started"' in body
    assert '"type": "step_completed"' in body
    assert '"type": "execution_completed"' in body
    assert '"type": "result"' in body
    assert 'data: {"type":"done"}' in body

    updated = conversation_manager.get_conversation(conversation_id)

    assert updated["current_image"]["asset_id"] == "stream-endpoint-image"
    assert len(updated["images"]) == 1


def test_stream_endpoint_emits_clarification_event():
    conversation = conversation_manager.create_conversation()
    conversation_id = conversation["conversation_id"]

    response = client.post(
        f"/conversations/{conversation_id}/chat/stream",
        json={"message": "Change the background to blue"}
    )

    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]

    body = response.text

    assert '"type": "clarification"' in body
    assert '"type": "result"' in body
    assert '"requires_clarification": true' in body
    assert 'data: {"type":"done"}' in body

    updated = conversation_manager.get_conversation(conversation_id)

    assert updated["pending_type"] == "image_required"
    assert updated["pending_request"] == "Change the background to blue"
    assert updated["current_image"] is None

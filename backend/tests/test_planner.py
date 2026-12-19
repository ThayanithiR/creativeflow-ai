
from app.agents.planner import create_plan
from app.schemas.agent import PlanRequest


def test_generic_product_advertisement_creates_only_image():
    plan = create_plan(
        PlanRequest(message="Create a premium advertisement for my sports shoes")
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].tool_name == "image_generate"


def test_explicit_image_request_creates_only_image():
    plan = create_plan(
        PlanRequest(message="Generate a product image for my shoe brand")
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].tool_name == "image_generate"


def test_edit_existing_image_creates_edit_task():

    current_image = {
        "asset_id": "image-123",
        "url": "/generated/image.png"
    }

    plan = create_plan(
        PlanRequest(message="Change the background to blue"),
        current_image=current_image
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].tool_name == "image_edit"
    assert plan.requires_clarification is False


def test_edit_without_existing_image_requests_clarification():

    plan = create_plan(
        PlanRequest(message="Change the background to blue"),
        current_image=None
    )

    assert len(plan.steps) == 0
    assert plan.requires_clarification is True
    assert "generate or upload" in plan.clarification_question.lower()


def test_new_image_request_with_existing_image_still_generates():

    current_image = {
        "asset_id": "image-123",
        "url": "/generated/image.png"
    }

    plan = create_plan(
        PlanRequest(message="Generate a completely new image of running shoes"),
        current_image=current_image
    )

    assert len(plan.steps) == 1
    assert plan.steps[0].tool_name == "image_generate"

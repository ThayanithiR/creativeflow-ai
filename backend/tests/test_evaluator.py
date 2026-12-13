
import pytest

from app.agents.evaluator import (
    validate_tool_result,
    evaluate_execution
)


def test_valid_image_result():

    result = {
        "status": "completed",
        "output": {
            "asset_id": "image-001"
        }
    }

    validation = validate_tool_result(
        "image_generate",
        result
    )

    assert validation["valid"] is True


def test_invalid_image_result():

    result = {
        "status": "completed",
        "output": {}
    }

    with pytest.raises(ValueError):
        validate_tool_result("image_generate", result)


def test_valid_campaign_copy():

    result = {
        "status": "completed",
        "output": {
            "headline": "Run Beyond Limits",
            "caption": "Discover your next running shoe."
        }
    }

    validation = validate_tool_result(
        "campaign_copy",
        result
    )

    assert validation["valid"] is True


def test_execution_success_rate():

    results = {
        "task_1": {"status": "completed"},
        "task_2": {"status": "completed"},
        "task_3": {"status": "failed"},
        "task_4": {"status": "skipped"}
    }

    evaluation = evaluate_execution(results)

    assert evaluation["total_tasks"] == 4
    assert evaluation["completed_tasks"] == 2
    assert evaluation["failed_tasks"] == 1
    assert evaluation["skipped_tasks"] == 1
    assert evaluation["success_rate"] == 50.0

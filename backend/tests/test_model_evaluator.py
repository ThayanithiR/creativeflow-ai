
import pytest

from app.agents.model_evaluator import ModelEvaluator


def test_successful_generation():

    evaluator = ModelEvaluator()

    result = evaluator.evaluate(
        provider_name="mock",
        operation="image_generation",
        generation_function=lambda: {
            "status": "completed",
            "output": {"asset_id": "image-001"}
        },
        estimated_cost=0.0
    )

    assert result["evaluation"]["success"] is True
    assert result["evaluation"]["estimated_cost"] == 0.0


def test_failed_generation():

    evaluator = ModelEvaluator()

    with pytest.raises(RuntimeError):

        evaluator.evaluate(
            provider_name="mock",
            operation="image_generation",
            generation_function=lambda: (
                _raise_error()
            )
        )

    summary = evaluator.summary()

    assert summary["failed_runs"] == 1
    assert summary["success_rate"] == 0.0


def _raise_error():

    raise RuntimeError("Simulated provider failure")


def test_evaluation_summary():

    evaluator = ModelEvaluator()

    evaluator.evaluate(
        "mock",
        "image_generation",
        lambda: {
            "status": "completed",
            "output": {"asset_id": "image-001"}
        }
    )

    evaluator.evaluate(
        "mock",
        "video_generation",
        lambda: {
            "status": "completed",
            "output": {"asset_id": "video-001"}
        }
    )

    summary = evaluator.summary()

    assert summary["total_runs"] == 2
    assert summary["successful_runs"] == 2
    assert summary["success_rate"] == 100.0

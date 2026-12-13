
import asyncio

from app.agents.retry import execute_with_retry


def test_retry_until_success():

    attempts = {"count": 0}

    def unstable_tool(description, context):

        attempts["count"] += 1

        if attempts["count"] < 3:
            raise RuntimeError("Temporary provider failure")

        return {
            "status": "completed",
            "output": "Success"
        }

    result = asyncio.run(
        execute_with_retry(
            tool=unstable_tool,
            description="Test task",
            context={},
            max_attempts=3,
            base_delay=0.01,
            timeout=2
        )
    )

    assert attempts["count"] == 3
    assert result["status"] == "completed"
    assert result["attempts"] == 3


def test_retry_exhaustion():

    def failing_tool(description, context):

        raise RuntimeError("Provider unavailable")

    try:

        asyncio.run(
            execute_with_retry(
                tool=failing_tool,
                description="Test task",
                context={},
                max_attempts=3,
                base_delay=0.01,
                timeout=2
            )
        )

        assert False, "Expected RuntimeError"

    except RuntimeError as error:

        assert "failed after 3 attempts" in str(error)

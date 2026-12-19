
import uuid
import logging
from typing import Awaitable, Callable

from app.agents.checkpoint import CheckpointManager
from app.tools.registry import get_tool
from app.schemas.agent import AgentPlan
from app.agents.state import AgentState, AgentStatus
from app.agents.retry import execute_with_retry
from app.agents.evaluator import (
    validate_tool_result,
    evaluate_execution
)

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[dict], Awaitable[None]]


async def _emit(
    callback: ProgressCallback | None,
    event: dict
) -> None:
    """Send a progress event without interrupting agent execution."""
    if callback is None:
        return

    try:
        await callback(event)
    except Exception:
        logger.exception("Progress callback failed")


async def execute_plan(
    plan: AgentPlan,
    context: dict | None = None,
    on_event: ProgressCallback | None = None
) -> dict:
    state = AgentState(goal=plan.goal)
    execution_id = str(uuid.uuid4())

    await _emit(on_event, {
        "type": "planning",
        "execution_id": execution_id,
        "message": "Your request has been converted into an execution plan."
    })

    try:
        state.update_status(AgentStatus.PLANNING)
        state.update_status(AgentStatus.RUNNING)

        await _emit(on_event, {
            "type": "execution_started",
            "execution_id": execution_id,
            "message": "Execution has started."
        })

        for step in plan.steps:
            dependencies_completed = all(
                dependency in state.results
                and state.results[dependency]["status"] == "completed"
                for dependency in step.depends_on
            )

            if not dependencies_completed:
                skipped_result = {
                    "status": "skipped",
                    "reason": "Dependencies not completed"
                }

                state.add_result(step.step_id, skipped_result)

                await _emit(on_event, {
                    "type": "step_skipped",
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "message": "This step was skipped because a dependency did not complete."
                })
                continue

            await _emit(on_event, {
                "type": "step_started",
                "step_id": step.step_id,
                "tool": step.tool_name,
                "message": (
                    "Generating your image..."
                    if step.tool_name == "image_generate"
                    else "Editing your image..."
                )
            })

            try:
                tool = get_tool(step.tool_name)

                is_image_operation = (
                    step.tool_name in ["image_generate", "image_edit"]
                )

                result = await execute_with_retry(
                    tool=tool,
                    description=step.description,
                    context={
                        **(context or {}),
                        **state.results
                    },
                    max_attempts=1 if is_image_operation else 3,
                    base_delay=1,
                    timeout=180 if is_image_operation else 10
                )

                validation = validate_tool_result(
                    step.tool_name,
                    result
                )

                result["validation"] = validation
                state.add_result(step.step_id, result)

                checkpoint_manager.save(
                    execution_id,
                    state.to_dict()
                )

                await _emit(on_event, {
                    "type": "step_completed",
                    "step_id": step.step_id,
                    "tool": step.tool_name,
                    "message": (
                        "Image generated successfully."
                        if step.tool_name == "image_generate"
                        else "Image edited successfully."
                    )
                })

            except Exception as error:
                state.fail(str(error))

                await _emit(on_event, {
                    "type": "error",
                    "execution_id": execution_id,
                    "step_id": step.step_id,
                    "message": str(error)
                })
                break

        else:
            state.update_status(AgentStatus.COMPLETED)

    except Exception as error:
        if state.status not in [
            AgentStatus.FAILED,
            AgentStatus.COMPLETED
        ]:
            state.fail(str(error))

        await _emit(on_event, {
            "type": "error",
            "execution_id": execution_id,
            "message": str(error)
        })

    evaluation = evaluate_execution(state.results)
    response = state.to_dict()

    result = {
        "execution_id": execution_id,
        **response,
        "evaluation": evaluation
    }

    if state.status == AgentStatus.COMPLETED:
        await _emit(on_event, {
            "type": "execution_completed",
            "execution_id": execution_id,
            "message": "The workflow completed successfully."
        })

    return result


checkpoint_manager = CheckpointManager()

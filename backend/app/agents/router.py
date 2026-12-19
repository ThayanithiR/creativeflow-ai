
import uuid

from app.agents.checkpoint import CheckpointManager
from app.tools.registry import get_tool
from app.schemas.agent import AgentPlan
from app.agents.state import AgentState, AgentStatus
from app.agents.retry import execute_with_retry
from app.agents.evaluator import (
    validate_tool_result,
    evaluate_execution
)


async def execute_plan(
    plan: AgentPlan,
    context: dict | None = None
) -> dict:
    state = AgentState(goal=plan.goal)
    execution_id = str(uuid.uuid4())

    try:

        state.update_status(AgentStatus.PLANNING)
        state.update_status(AgentStatus.RUNNING)

        for step in plan.steps:

            dependencies_completed = all(
                dependency in state.results
                and state.results[dependency]["status"] == "completed"
                for dependency in step.depends_on
            )

            if not dependencies_completed:

                state.add_result(
                    step.step_id,
                    {
                        "status": "skipped",
                        "reason": "Dependencies not completed"
                    }
                )

                continue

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

            except Exception as error:

                state.fail(str(error))
                break

        else:
            state.update_status(AgentStatus.COMPLETED)

    except Exception as error:

        if state.status not in [
            AgentStatus.FAILED,
            AgentStatus.COMPLETED
        ]:
            state.fail(str(error))

    evaluation = evaluate_execution(state.results)

    response = state.to_dict()

    return {
        "execution_id": execution_id,
        **response,
        "evaluation": evaluation
    }


checkpoint_manager = CheckpointManager()

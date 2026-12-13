
from app.schemas.agent import PlanRequest, AgentPlan, PlanStep


def create_plan(request: PlanRequest) -> AgentPlan:

    message = request.message.lower()

    steps = []

    wants_image = any(
        word in message
        for word in ["image", "photo", "picture", "poster"]
    )

    wants_video = any(
        word in message
        for word in ["video", "reel", "animation"]
    )

    wants_copy = any(
        word in message
        for word in ["caption", "copy", "description", "text"]
    )

    # Default campaign behavior
    if not (wants_image or wants_video or wants_copy):
        wants_image = True
        wants_video = True
        wants_copy = True

    # Image generation task
    if wants_image:
        steps.append(
            PlanStep(
                step_id="task_1",
                tool_name="image_generate",
                description="Create a marketing image"
            )
        )

    # Video generation task
    if wants_video:
        dependencies = ["task_1"] if wants_image else []

        steps.append(
            PlanStep(
                step_id=f"task_{len(steps) + 1}",
                tool_name="video_generate",
                description="Create a promotional video",
                depends_on=dependencies
            )
        )

    # Marketing copy task
    if wants_copy:
        steps.append(
            PlanStep(
                step_id=f"task_{len(steps) + 1}",
                tool_name="campaign_copy",
                description="Write promotional marketing copy"
            )
        )

    return AgentPlan(
        goal=request.message,
        steps=steps
    )

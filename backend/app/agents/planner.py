
from app.schemas.agent import PlanRequest, AgentPlan, PlanStep


def create_plan(
    request: PlanRequest,
    current_image: dict | None = None
) -> AgentPlan:

    message = request.message.strip()
    normalized = message.lower()

    edit_indicators = [
        "edit", "change", "modify", "replace",
        "remove", "add", "make it",
        "make the background", "change the background",
        "remove the background", "different color",
        "different colour", "brighter", "darker",
        "crop", "resize", "redesign", "improve",
    ]

    wants_edit = any(
        phrase in normalized
        for phrase in edit_indicators
    )

    if wants_edit and current_image is None:
        return AgentPlan(
            goal=message,
            steps=[],
            requires_clarification=True,
            clarification_question=(
                "There is no existing image to edit. "
                "Please generate or upload an image first."
            )
        )

    if wants_edit and current_image is not None:
        image_step = PlanStep(
            step_id="task_1",
            tool_name="image_edit",
            description=message
        )

        return AgentPlan(
            goal=message,
            steps=[image_step],
            requires_clarification=False
        )

    vague_subject_phrases = [
        "my product",
        "the product",
        "a product",
        "my brand",
        "the brand",
        "something",
    ]

    has_vague_subject = any(
        phrase in normalized
        for phrase in vague_subject_phrases
    )

    subject_indicators = [
        "shoe", "shoes", "sneaker", "sneakers",
        "watch", "phone", "laptop", "bottle",
        "perfume", "bag", "dress", "shirt",
        "car", "food", "coffee", "jewelry",
        "product photo",
    ]

    has_subject = any(
        word in normalized
        for word in subject_indicators
    )

    if has_vague_subject and not has_subject:
        return AgentPlan(
            goal=message,
            steps=[],
            requires_clarification=True,
            clarification_question=(
                "What product or subject would you like me to create "
                "an image for? Please describe it briefly."
            )
        )

    image_step = PlanStep(
        step_id="task_1",
        tool_name="image_generate",
        description=message
    )

    return AgentPlan(
        goal=message,
        steps=[image_step],
        requires_clarification=False
    )

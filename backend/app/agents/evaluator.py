
def validate_tool_result(tool_name: str, result: dict):

    if not isinstance(result, dict):
        raise ValueError("Tool result must be a dictionary")

    if result.get("status") != "completed":
        raise ValueError("Tool did not complete successfully")

    output = result.get("output")

    if not isinstance(output, dict):
        raise ValueError("Tool output must be a dictionary")

    if tool_name in [
    "image_generate",
    "image_edit",
    "video_generate"
    ]:

        asset_id = output.get("asset_id")

        if not isinstance(asset_id, str) or not asset_id.strip():
            raise ValueError("Missing or invalid asset_id")

    elif tool_name == "campaign_copy":

        for field in ["headline", "caption"]:

            value = output.get(field)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Missing or invalid {field}")

    else:
        raise ValueError(f"No validation rules for {tool_name}")

    return {
        "valid": True,
        "message": f"{tool_name} output validated successfully"
    }


def evaluate_execution(results: dict):

    completed = sum(
        1 for result in results.values()
        if result.get("status") == "completed"
    )

    failed = sum(
        1 for result in results.values()
        if result.get("status") == "failed"
    )

    skipped = sum(
        1 for result in results.values()
        if result.get("status") == "skipped"
    )

    return {
        "total_tasks": len(results),
        "completed_tasks": completed,
        "failed_tasks": failed,
        "skipped_tasks": skipped,
        "success_rate": (
            round(completed / len(results) * 100, 2)
            if results else 0
        )
    }

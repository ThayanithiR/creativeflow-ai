
from app.tools.image_tool import generate_image
from app.tools.image_edit_tool import edit_image
from app.tools.video_tool import generate_video
from app.tools.copy_tool import generate_copy


TOOL_REGISTRY = {
    "image_generate": generate_image,
    "image_edit": edit_image,
    "video_generate": generate_video,
    "campaign_copy": generate_copy
}


def get_tool(tool_name: str):

    tool = TOOL_REGISTRY.get(tool_name)

    if tool is None:
        raise ValueError(f"Unknown tool: {tool_name}")

    return tool

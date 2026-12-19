
import asyncio
import json

from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, StreamingResponse
import uuid
import logging

from fastapi import (
    BackgroundTasks,
    HTTPException,
    FastAPI,
    UploadFile,
    File
)
from fastapi.staticfiles import StaticFiles

from app.schemas.agent import PlanRequest
from app.agents.planner import create_plan
from app.agents.router import execute_plan, checkpoint_manager
from app.conversations.manager import ConversationManager
from pathlib import Path
from io import BytesIO
from PIL import Image, UnidentifiedImageError


# --------------------------------------------------
# Logging and application setup
# --------------------------------------------------

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("creativeflow")

app = FastAPI(
    title="CreativeFlow AI",
    description="AI-powered image generation agent",
    version="1.0.0"
)

# In-memory storage
jobs = {}
conversation_manager = ConversationManager()


# --------------------------------------------------
# Background agent job
# --------------------------------------------------

async def process_agent_job(job_id: str, request: PlanRequest):
    jobs[job_id]["status"] = "running"

    logger.info("Job %s started", job_id)

    try:
        plan = create_plan(request)
        execution = await execute_plan(plan)

        jobs[job_id]["result"] = {
            "plan": plan,
            "execution": execution
        }

        if execution.get("status") == "completed":
            jobs[job_id]["status"] = "completed"
        else:
            jobs[job_id]["status"] = "failed"

        logger.info(
            "Job %s finished with status %s",
            job_id,
            jobs[job_id]["status"]
        )

    except Exception as error:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["error"] = str(error)

        logger.exception("Job %s failed", job_id)


# --------------------------------------------------
# Basic endpoints
# --------------------------------------------------

@app.get("/")
def home():
    return FileResponse("app/static/index.html")


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "creativeflow-backend"
    }


# --------------------------------------------------
# Conversation endpoints
# --------------------------------------------------

@app.post("/conversations")
async def create_conversation():
    conversation = conversation_manager.create_conversation()
    return conversation


@app.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    conversation = conversation_manager.get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return conversation


@app.post("/conversations/{conversation_id}/messages")
async def add_conversation_message(
    conversation_id: str,
    request: dict
):
    role = request.get("role")
    content = request.get("content")

    if not role or not content:
        raise HTTPException(
            status_code=400,
            detail="Role and content are required"
        )

    try:
        message = conversation_manager.add_message(
            conversation_id,
            role,
            content
        )

        return message

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# --------------------------------------------------
# Image upload endpoint
# --------------------------------------------------

MAX_UPLOAD_SIZE = 10 * 1024 * 1024

GENERATED_DIR = (
    Path(__file__).resolve().parent
    / "static"
    / "generated"
)


@app.post("/conversations/{conversation_id}/images")
async def upload_conversation_image(
    conversation_id: str,
    file: UploadFile = File(...)
):
    conversation = conversation_manager.get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    allowed_types = {
        "image/png",
        "image/jpeg",
        "image/webp"
    }

    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Only PNG, JPEG and WebP images are supported"
        )

    try:
        image_bytes = await file.read(MAX_UPLOAD_SIZE + 1)

        if not image_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty"
            )

        if len(image_bytes) > MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Image must be 10 MB or smaller"
            )

        try:
            with Image.open(BytesIO(image_bytes)) as uploaded_image:
                uploaded_image.verify()

            with Image.open(BytesIO(image_bytes)) as uploaded_image:
                if uploaded_image.format not in {
                    "PNG", "JPEG", "WEBP"
                }:
                    raise HTTPException(
                        status_code=415,
                        detail="Unsupported image format"
                    )

                uploaded_image.load()
                normalized_image = uploaded_image.convert("RGBA")

                buffer = BytesIO()
                normalized_image.save(buffer, format="PNG")
                normalized_bytes = buffer.getvalue()

        except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is not a valid image"
            )

        import uuid

        filename = f"uploaded_{uuid.uuid4().hex}.png"

        GENERATED_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        output_path = GENERATED_DIR / filename
        output_path.write_bytes(normalized_bytes)

        image_data = {
            "asset_id": f"uploaded-{uuid.uuid4().hex[:8]}",
            "url": f"/generated/{filename}",
            "description": file.filename or "Uploaded image",
            "provider": "upload",
            "content_type": "image/png",
            "file_size": len(normalized_bytes)
        }

        conversation_manager.add_image(
            conversation_id,
            image_data
        )

        return {
            "status": "success",
            "image": image_data,
            "conversation": conversation_manager.get_conversation(
                conversation_id
            )
        }

    finally:
        await file.close()



# --------------------------------------------------
# Conversational image-generation agent
# --------------------------------------------------

async def process_conversation_message(
    conversation_id: str,
    request: PlanRequest,
    on_event=None
):
    conversation = conversation_manager.get_conversation(
        conversation_id
    )

    if conversation is None:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    try:
        conversation_manager.add_message(
            conversation_id,
            "user",
            request.message
        )
    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    try:
        effective_request = request

        pending_request = conversation.get("pending_request")
        pending_type = conversation.get("pending_type")

        if pending_request:
            if pending_type == "image_required":
                effective_request = request
            else:
                effective_request = PlanRequest(
                    message=(
                        f"{pending_request}\n"
                        f"Additional details: {request.message}"
                    ),
                    conversation_id=conversation_id
                )

            conversation["pending_request"] = None
            conversation["pending_type"] = None

        current_image = conversation.get("current_image")

        plan = create_plan(
            effective_request,
            current_image=current_image
        )

        if plan.requires_clarification:
            conversation["pending_request"] = request.message

            if current_image is None and plan.steps == []:
                conversation["pending_type"] = "image_required"
            else:
                conversation["pending_type"] = "details_required"

            conversation_manager.add_message(
                conversation_id,
                "assistant",
                plan.clarification_question
            )

            result = {
                "conversation": conversation_manager.get_conversation(
                    conversation_id
                ),
                "plan": plan,
                "execution": None,
                "requires_clarification": True
            }

            if on_event:
                await on_event({
                    "type": "clarification",
                    "message": plan.clarification_question
                })

            return result

        execution = await execute_plan(
            plan,
            context={
                "current_image": current_image
            },
            on_event=on_event
        )

        assistant_message = (
            "Your image operation could not be completed. "
            "Please try again."
        )

        operation = (
            plan.steps[0].tool_name
            if plan.steps
            else "image_generate"
        )

        operation_label = (
            "edited"
            if operation == "image_edit"
            else "generated"
        )

        if execution.get("status") == "completed":
            results = execution.get("results", {})

            step_id = plan.steps[0].step_id if plan.steps else None
            image_result = results.get(step_id, {}) if step_id else {}

            if image_result.get("status") == "completed":
                image_output = image_result.get("output", {})

                if image_output.get("asset_id"):
                    conversation_manager.add_image(
                        conversation_id,
                        image_output
                    )

                    assistant_message = (
                        f"Your image has been {operation_label} successfully."
                    )
                else:
                    assistant_message = (
                        "The image operation finished, "
                        "but no valid image was returned."
                    )
            else:
                assistant_message = (
                    image_result.get("error")
                    or "The image operation failed."
                )
        else:
            assistant_message = (
                execution.get("error")
                or "The image operation failed. Please try again."
            )

        conversation_manager.add_message(
            conversation_id,
            "assistant",
            assistant_message
        )

        return {
            "conversation": conversation_manager.get_conversation(
                conversation_id
            ),
            "plan": plan,
            "execution": execution
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Conversation chat failed for %s",
            conversation_id
        )

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while processing your request."
        )


@app.post("/conversations/{conversation_id}/chat")
async def chat_with_agent(
    conversation_id: str,
    request: PlanRequest
):
    return await process_conversation_message(
        conversation_id,
        request
    )


@app.post("/conversations/{conversation_id}/chat/stream")
async def stream_chat_with_agent(
    conversation_id: str,
    request: PlanRequest
):
    async def event_stream():
        event_queue = asyncio.Queue()

        async def publish_event(event: dict):
            await event_queue.put(event)

        task = asyncio.create_task(
            process_conversation_message(
                conversation_id,
                request,
                on_event=publish_event
            )
        )

        try:
            while not task.done() or not event_queue.empty():
                try:
                    event = await asyncio.wait_for(
                        event_queue.get(),
                        timeout=0.25
                    )
                except asyncio.TimeoutError:
                    continue

                yield (
                    f"data: {json.dumps(jsonable_encoder(event))}\n\n"
                )

            try:
                result = task.result()

                yield (
                    "data: "
                    + json.dumps(jsonable_encoder({
                        "type": "result",
                        "data": result
                    }))
                    + "\n\n"
                )

            except HTTPException as error:
                yield (
                    "data: "
                    + json.dumps({
                        "type": "error",
                        "message": error.detail,
                        "status_code": error.status_code
                    })
                    + "\n\n"
                )

            yield 'data: {"type":"done"}\n\n'

        finally:
            if not task.done():
                task.cancel()

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )


# --------------------------------------------------
# Agent planning and execution
# --------------------------------------------------

@app.post("/agent/plan")
async def generate_plan(request: PlanRequest):
    return create_plan(request)


@app.post("/agent/run")
async def run_agent(request: PlanRequest):
    plan = create_plan(request)
    execution = await execute_plan(plan)

    return {
        "plan": plan,
        "execution": execution
    }


# --------------------------------------------------
# Checkpoint endpoint
# --------------------------------------------------

@app.get("/agent/checkpoint/{execution_id}")
async def get_checkpoint(execution_id: str):
    checkpoint = checkpoint_manager.load(execution_id)

    if checkpoint is None:
        return {
            "found": False,
            "message": "Checkpoint not found"
        }

    return {
        "found": True,
        "checkpoint": checkpoint
    }


# --------------------------------------------------
# Background job endpoints
# --------------------------------------------------

@app.post("/agent/jobs", status_code=202)
async def create_agent_job(
    request: PlanRequest,
    background_tasks: BackgroundTasks
):
    job_id = str(uuid.uuid4())

    jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "result": None,
        "error": None
    }

    background_tasks.add_task(
        process_agent_job,
        job_id,
        request
    )

    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Agent workflow accepted"
    }


@app.get("/agent/jobs/{job_id}")
async def get_agent_job(job_id: str):
    job = jobs.get(job_id)

    if job is None:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job


# --------------------------------------------------
# Serve frontend static files
# Keep this as the final route
# --------------------------------------------------

app.mount(
    "/",
    StaticFiles(directory="app/static", html=True),
    name="frontend"
)

import uuid
import logging
from fastapi import BackgroundTasks, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi import FastAPI
from app.schemas.agent import PlanRequest
from app.agents.planner import create_plan
from app.agents.router import execute_plan
from app.agents.router import checkpoint_manager
from fastapi.responses import FileResponse

# Basic application logging
logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("creativeflow")

# In-memory job storage
jobs = {}

async def process_agent_job(job_id: str, request):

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


app = FastAPI(
    title="CreativeFlow AI",
    description="AI-powered creative campaign agent",
    version="1.0.0"
)


@app.get("/")
def home():
    return FileResponse("app/static/index.html")


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "creativeflow-backend"
    }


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




app.mount(
    "/",
    StaticFiles(directory="app/static", html=True),
    name="frontend"
)
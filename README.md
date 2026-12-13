CreativeFlow AI
An AI-powered creative campaign agent that plans and orchestrates
multi-step creative workflows.

CreativeFlow AI accepts a campaign goal, creates an execution plan, and
routes tasks to tools. The current implementation demonstrates an
image-to-video workflow using a mock provider, with task dependencies,
retries, validation, checkpoints, and background job tracking.
Current implementation status: This repository currently uses a
mock AI provider. It simulates image and video generation and returns
mock asset IDs; it does not generate real images or videos yet. A
provider interface and registry are in place to make future
integrations easier.

Features
- Goal-based planning --- converts a creative request into an
  ordered task plan.
- Tool orchestration --- routes planned tasks to registered tools
  such as image_generate and video_generate.
- Task dependencies --- supports workflows where a later task
  consumes an earlier task's output, such as using an image asset as
  the source for a video task.
- Execution state and checkpoints --- tracks task execution and
  saves checkpoints in memory.
- Retry handling --- includes retry logic for failed task
  execution.
- Output validation and evaluation --- validates tool results and
  reports workflow completion metrics.
- Provider abstraction --- defines a common interface for image
  and video providers, with a mock implementation and
  environment-based provider selection.
- Background jobs --- accepts jobs asynchronously and exposes an
  endpoint for polling job status.
- Web interface and API --- serves a lightweight frontend from the
  FastAPI application and exposes API endpoints.
- Automated tests --- includes tests for provider behavior,
  workflow state, retries, checkpoints, and evaluation.
Architecture
User
 |
 v
Web UI / FastAPI API
 |
 v
Planner
 |  creates ordered tasks
 v
Execution Router
 |
 +------------------------------+
 |                              |
 v                              v
Image Tool                  Video Tool
 |                              |
 v                              |
Provider Registry               |
 |                              |
 v                              |
Mock Provider ------------------+
 |
 v
Task Results
 |
 v
Validation + Evaluation
 |
 v
Job Status / Workflow Result
The video task can use the image task's output as an input dependency.
The provider registry currently selects MockProvider when
AI_PROVIDER=mock.
Technology Stack
- Language: Python
- Backend: FastAPI
- Data validation: Pydantic
- ASGI server: Uvicorn
- Configuration: python-dotenv
- Testing: pytest
- Frontend: HTML, CSS, and JavaScript served by FastAPI
Project Structure
creativeflow-ai/
├── .gitignore
├── README.md
└── backend/
    ├── README.md
    ├── requirements.txt
    ├── .env.example          # Create this locally; do not commit secrets
    ├── app/
    │   ├── main.py
    │   ├── agents/
    │   │   ├── checkpoint.py
    │   │   ├── evaluator.py
    │   │   ├── model_evaluator.py
    │   │   ├── planner.py
    │   │   ├── retry.py
    │   │   ├── router.py
    │   │   └── state.py
    │   ├── providers/
    │   │   ├── base.py
    │   │   ├── mock_provider.py
    │   │   └── registry.py
    │   ├── schemas/
    │   │   └── agent.py
    │   ├── static/
    │   │   └── index.html
    │   └── tools/
    │       ├── copy_tool.py
    │       ├── image_tool.py
    │       ├── registry.py
    │       └── video_tool.py
    └── tests/
        ├── test_checkpoint.py
        ├── test_evaluator.py
        ├── test_model_evaluator.py
        ├── test_provider.py
        ├── test_retry.py
        └── test_state.py
Getting Started
Prerequisites
- Python 3.10 or later
- Git
1. Clone the repository
git clone https://github.com/ThayanithiR/creativeflow-ai.git
cd creativeflow-ai
2. Create and activate a virtual environment
Windows Command Prompt:
cd backend
python -m venv .venv
.venv\Scripts\activate
macOS / Linux:
cd backend
python -m venv .venv
source .venv/bin/activate
3. Install dependencies
python -m pip install -r requirements.txt
4. Configure the provider
Create a file named .env inside the backend/ directory:
AI_PROVIDER=mock
The mock provider is the currently supported provider. Do not put API
keys or other secrets in source files or commit your .env file.
5. Run the application
From the backend/ directory, with the virtual environment activated:
uvicorn app.main:app --reload
Open:
- Web application: http://127.0.0.1:8000/
- Health check: http://127.0.0.1:8000/health
- Interactive API documentation: http://127.0.0.1:8000/docs
API Overview
  Method                  Endpoint                             Purpose
  GET                   /                                  Serves the web
interface

  GET                   /health                            Checks whether the
backend is healthy

  POST                  /agent/plan                        Creates a plan for a
submitted agent request

  POST                  /agent/run                         Runs a workflow
synchronously

  POST                  /agent/jobs                        Submits a workflow as a
background job

  GET                   /agent/jobs/{job_id}               Retrieves background
job status and result
GET                   /agent/checkpoint/{execution_id}   Retrieves an execution
checkpoint, if
available
For request schemas and interactive endpoint testing, run the
application and visit /docs.
Example Workflow
A request such as:
Create a premium image and promotional video for my sports shoes.

can be planned as:
1. image_generate --- create the campaign image.
2. video_generate --- create a promotional video using the image
   task's output.
With AI_PROVIDER=mock, the tools return simulated results with mock
asset IDs. The workflow response includes task statuses, validation
results, retry counts, and an execution evaluation.
Run Tests
From the backend/ directory with the virtual environment activated:
python -m pytest -q
The project currently has 22 automated tests passing in the
development environment.
Current Limitations
- Mock media only: real image and video generation provider
  integrations are not implemented.
- In-memory job storage: background job status is held in process
  memory and is lost when the backend process restarts.
- In-memory checkpoints: checkpoints are not persisted to a
  database and are lost when the process restarts.
- Single-process demonstration: the current in-memory job and
  checkpoint managers are intended for a development/demo workflow,
  not multi-worker production deployment.
- Provider selection: the registry currently supports mock;
  other provider names raise an unsupported-provider error.
These limitations are explicit extension points for future development.
Roadmap
- [ ] Integrate a real image-generation provider.
- [ ] Integrate a real video-generation provider.
- [ ] Add persistent job and checkpoint storage.
- [ ] Add durable background task processing.
- [ ] Add authentication, authorization, and request-level safeguards.
- [ ] Add structured monitoring and production deployment
  configuration.
- [ ] Expand integration and end-to-end test coverage.
Contributing
Contributions and suggestions are welcome. For substantial changes, open
an issue first to discuss the proposed improvement.

When contributing:
1. Keep provider-specific logic behind the provider interface.
2. Add or update tests for behavior changes.
3. Never commit .env files, credentials, or generated secrets.
4. Run the test suite before submitting changes.
License
No license has been specified yet. Until a license is added, the
repository is not granted an open-source license; do not assume that
others have permission to reuse, modify, or distribute the code.
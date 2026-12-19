# CreativeFlow AI

**An agentic AI image creation workspace**

CreativeFlow AI is a conversational creative workspace where users can describe an image they want to create, upload a reference image, and request edits through a chat-based interface.

The application uses a custom agent orchestration backend to plan tasks, route them to tools, execute operations, validate results, and manage workflow state.

## Features

### Conversational image workflows
- Create and manage conversations.
- Submit creative prompts through a chat interface.
- Convert user requests into structured execution plans.
- Route tasks to registered image tools.
- Display generated and edited assets in the conversation.

### Image upload and editing
- Upload PNG, JPEG, and WebP reference images.
- Validate uploaded image formats and file sizes.
- Maximum upload size: 10 MB.
- Preview uploaded images in the conversation and asset panel.
- Use an uploaded image as the reference for subsequent editing requests.

### Agent orchestration
- Goal-based task planning.
- Tool registry and execution router.
- Task state management.
- Retry handling.
- Execution checkpoints.
- Output validation and workflow evaluation.

### Image provider abstraction
- Mock image provider for development and testing.
- Cloudflare image provider integration.
- Environment-based image provider selection.

**Provider status:** The mock workflow is covered by automated tests. Cloudflare image generation has been successfully verified with a live API call through the application. Generated output was validated as a genuine PNG image (1024 x 1024). Cloudflare image editing has also been successfully verified with a live API request. The edited output was validated as a genuine PNG image (1024 x 1024), and the original reference image was preserved.

## Architecture

```text
                 Next.js Frontend
                        |
                        v
                 FastAPI Backend
                        |
                        v
                 Conversation API
                        |
                        v
                  Agent Planner
                        |
                        v
                 Execution Router
                        |
                        v
                  Tool Registry
                        |
              +---------+---------+
              |                   |
              v                   v
         Image Tool          Image Edit Tool
              |                   |
              +---------+---------+
                        |
                        v
                 Provider Registry
                        |
              +---------+---------+
              |                   |
              v                   v
          Mock Provider     Cloudflare Provider
              |                   |
              +---------+---------+
                        |
                        v
                 Result Validation
                        |
                        v
                Conversation Assets
```

## Technology stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI |
| Data validation | Pydantic |
| Image processing | Pillow |
| HTTP | HTTPX, Python urllib |
| Configuration | python-dotenv |
| Testing | pytest |
| Development | Git, npm |

## Project structure

```text
creativeflow-ai/
|-- README.md
|-- .gitignore
|-- backend/
|   |-- .env.example
|   |-- requirements.txt
|   |-- app/
|   |   |-- main.py
|   |   |-- agents/
|   |   |-- conversations/
|   |   |-- providers/
|   |   |-- schemas/
|   |   |-- static/
|   |   `-- tools/
|   |-- scripts/
|   |   `-- manual/
|   `-- tests/
`-- frontend/
    |-- package.json
    `-- src/
        |-- app/
        |   |-- api/
        |   |-- globals.css
        |   |-- layout.tsx
        |   `-- page.tsx
        `-- lib/

## Getting started

### Prerequisites

- Python 3.10 or later
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/ThayanithiR/creativeflow-ai.git
cd creativeflow-ai
```

### 2. Configure the backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

The default configuration uses mock providers, so external API credentials are not required for the mock workflow.

Backend environment variables:

| Variable | Purpose |
|---|---|
| `AI_PROVIDER` | General agent provider selection; defaults to `mock` |
| `IMAGE_PROVIDER` | Image provider: `mock` or `cloudflare` |
| `CLOUDFLARE_ACCOUNT_ID` | Required for Cloudflare image generation |
| `CLOUDFLARE_API_TOKEN` | Required for Cloudflare image generation |

To use Cloudflare, configure the account ID and API token in `backend/.env`, then set:

```dotenv
IMAGE_PROVIDER=cloudflare
```

Never commit `.env` or API credentials.

### 3. Start the backend

From the `backend/` directory:

```powershell
uvicorn app.main:app --reload
```

Backend URLs:

- Application: http://127.0.0.1:8000
- Health check: http://127.0.0.1:8000/health
- API documentation: http://127.0.0.1:8000/docs

### 4. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open:

http://localhost:3000

Optional frontend environment variables:

| Variable | Purpose |
|---|---|
| `BACKEND_URL` | Backend URL used by Next.js API routes |
| `NEXT_PUBLIC_BACKEND_URL` | Backend URL used by the browser for asset access |

Both default to `http://127.0.0.1:8000`.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Backend health check |
| POST | `/conversations` | Create a conversation |
| GET | `/conversations/{conversation_id}` | Retrieve conversation |
| POST | `/conversations/{conversation_id}/messages` | Add a conversation message |
| POST | `/conversations/{conversation_id}/images` | Upload a reference image |
| POST | `/conversations/{conversation_id}/chat` | Submit a conversational creative request |
| POST | `/conversations/{conversation_id}/chat/stream` | Stream conversational execution progress and results using SSE |
| POST | `/agent/plan` | Create an execution plan |
| POST | `/agent/run` | Execute a workflow synchronously |
| POST | `/agent/jobs` | Submit a background workflow |
| GET | `/agent/jobs/{job_id}` | Retrieve background job status |
| GET | `/agent/checkpoint/{execution_id}` | Retrieve an execution checkpoint |

For request and response schemas, use the interactive API documentation at `/docs`.


## Testing

### Backend tests

From the `backend/` directory:

```powershell
python -m pytest tests/ -q
```

Latest verified result (December 19, 2026):

```text
50 passed, 1 warning
```

The warning is a Starlette/httpx deprecation notice and does not cause test failures.

### Frontend lint

From the `frontend/` directory:

```powershell
npm run lint
```

### Frontend production build

```powershell
npm run build
```

The frontend lint and production build have both been verified successfully during development.


## Product scope

### Version 1  Current prototype

- Conversational image creation workflow.
- Server-sent event (SSE) streaming for execution progress and results.
- Agent-based planning and tool execution.
- Reference image uploads.
- Image editing through conversational prompts.
- Asset display within conversations.
- Mock provider for development.
- Cloudflare image provider integration.
- Execution validation, retries, and checkpoints.

### Version 2  Future improvements

- Persistent conversation and asset storage.
- User authentication and authorization.
- URL-based reference attachments.
- Video upload and generation workflows.
- Model selection.
- Reusable creative skills and templates.
- More advanced agent clarification and approval flows.
- Production monitoring and deployment.

## Engineering decisions and trade-offs

- **Custom orchestration:** The application uses a Python-based planner, router, tool registry, and execution state system instead of the fal Agent SDK. This allowed the prototype to demonstrate explicit control over task execution, retries, validation, and checkpoints. This is a deliberate deviation from the assignment's suggested SDK.
- **Mock-first development:** Mock providers make workflows testable without requiring paid API calls during development.
- **Provider abstraction:** Image-generation implementations are isolated behind a provider interface to make future integrations easier.
- **In-memory conversations:** Conversations and their associated state are currently held in memory. They are not durable across backend restarts.
- **Image-first scope:** This prototype prioritizes image generation and editing rather than implementing the full image-and-video experience.

## Current limitations

- Conversation history is not persisted to a database.
- In-memory conversation state is lost when the backend restarts.
- Live Cloudflare image generation and image editing are verified with successful API requests.
- Video generation is outside the current prototype scope.
- Authentication and multi-user access controls are not implemented.
- The custom orchestration approach does not use the fal Agent SDK.

## License

No license has been specified yet. Until a license is added, the repository does not grant others permission to reuse, modify, or distribute the code.
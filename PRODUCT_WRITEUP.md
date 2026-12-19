# CreativeFlow AI - Product & Engineering Write-up

## 1. Product overview

CreativeFlow AI is a conversational, agent-powered image-creation workspace that helps creators and small businesses turn natural-language instructions into product visuals and image edits.

Instead of requiring users to navigate separate generation tools, the product brings prompting, reference-image uploads, image editing, and generated assets into one workflow.

The current prototype focuses on image creation and editing. Video generation is outside the implemented scope.

## 2. Target users and problem

**Target users:** Small e-commerce businesses, independent creators, and marketing teams that need product visuals or quick creative variations without a complex design workflow.

**Problem:** Creating and refining campaign images often involves switching between tools, repeatedly writing prompts, and manually managing reference and output files.

**Product approach:** A conversational agent interprets the request, asks for clarification when necessary, creates an execution plan, selects the appropriate image tool, executes the workflow, and presents results in the conversation and asset panel.

## 3. V1 scope and user journey

The first version focuses on a conversational image workflow:

1. A user starts a conversation and describes the desired image.
2. The agent interprets the request and asks clarifying questions when required.
3. The agent creates an execution plan and routes work to the appropriate tool.
4. A user can upload a reference image for an editing request.
5. The backend executes the image workflow with validation, retry handling, and checkpoints.
6. Execution progress is streamed to the frontend.
7. Results appear in the conversation and asset panel.

**Implemented V1 capabilities**
- Conversational image-generation workflow.
- Clarification before execution when required information is missing.
- PNG, JPEG, and WebP reference-image uploads, with a 10 MB upload limit.
- Image-edit workflow using an uploaded or existing image.
- Agent planning, tool routing, execution state, retries, checkpoints, and evaluation.
- Server-Sent Events (SSE) for execution progress.
- Provider abstraction supporting mock and Cloudflare image providers.
- Generated image storage and asset display.
- Next.js frontend integrated with a FastAPI backend.

## 4. Engineering architecture and decisions

The frontend is built with Next.js, React, and TypeScript. The backend uses Python, FastAPI, and Pydantic, with separate modules for planning, execution, tools, conversations, and image providers.

The agent uses a custom Python orchestration layer with a planner, router, tool registry, and execution state. This provides explicit control over tool selection, execution limits, retries, checkpoints, and validation.

**Important SDK trade-off:** The assignment requests the fal Agent SDK. This implementation does not integrate that SDK; it uses custom orchestration instead. The custom approach demonstrates the underlying agent workflow, but it is a deliberate deviation from the requested SDK and should not be considered SDK compliance.

A provider abstraction separates workflow logic from image-generation infrastructure. The mock provider supports deterministic development and testing without consuming API credits. The Cloudflare image provider supports live image generation and editing.

Both Cloudflare image generation and image editing have been successfully verified with live API requests. The returned outputs were saved and validated as genuine 1024 x 1024 PNG images. The image provider converts returned image data to PNG before storage. The live editing verification also confirmed that the original reference image remained preserved.

The application uses Server-Sent Events to communicate planning and execution progress to the frontend while retaining the regular JSON chat endpoint.

**Trade-offs:** Conversation state is currently stored in memory, so it does not survive a backend restart. Authentication, durable conversation storage, and multi-user access are deferred.

## 5. V2 priorities

The next version should prioritise:
- Integration of the requested fal Agent SDK, if required by the product direction.
- Persistent conversation and asset history.
- User authentication and account-level projects.
- Improved provider selection and generation settings.
- URL and additional media attachments.
- Video generation and richer media workflows.
- Saved prompts, reusable skills, and workflow templates.
- Production monitoring, usage tracking, and cost controls.

These capabilities are not represented as completed features in the current prototype.

## 6. Validation, limitations, and next steps

**Latest recorded backend test result:** 50 passed.

Python compilation, frontend linting, TypeScript checks, and the frontend production build have also passed during development. The backend SSE endpoint and frontend streaming integration have been exercised.

Live Cloudflare image generation and image editing have both been successfully verified. The generated and edited outputs were saved and validated as genuine 1024 x 1024 PNG images. The live editing test also confirmed that the original reference image was preserved.

The current prototype has the following limitations:
- The requested fal Agent SDK is not integrated; custom Python orchestration is used instead.
- Video generation is outside the current prototype scope.
- Conversation history is not persisted to a database.
- In-memory conversation state is lost when the backend restarts.
- Authentication and multi-user access controls are not implemented.
- Production deployment, operational monitoring, and production-scale reliability have not been established by the local verification results.

**Next steps:** Address the SDK requirement if strict assignment compliance is necessary, add persistent storage, improve production observability, and expand media workflows.

The current verification results demonstrate a working image-focused prototype; they do not establish that every requirement in the original assignment has been completed.

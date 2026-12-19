# CreativeFlow AI — Product & Engineering Write-up

## 1. Product overview

CreativeFlow AI is an agentic image-creation workspace that helps creators and small businesses turn natural-language instructions into product visuals and image edits through a conversational interface.

Instead of requiring users to navigate separate generation tools, the product brings prompting, reference-image uploads, editing, and generated assets into one workflow.

## 2. Target users and problem

**Target users:** Small e-commerce businesses, independent creators, and marketing teams that need product visuals or quick creative variations without a complex design workflow.

**Problem:** Creating and refining campaign images often involves switching between tools, repeatedly writing prompts, and manually managing reference and output files.

**Product approach:** A conversational agent interprets the request, selects an appropriate image tool, executes the workflow, and presents results in the conversation and asset panel.

## 3. V1 scope and user journey

The first version focuses on a complete image workflow:

1. A user starts a conversation and describes the desired image.
2. The agent creates an execution plan and routes work to the appropriate tool.
3. A user can upload a reference image for an edit request.
4. The backend executes the image workflow with validation and retry handling.
5. Results appear in the conversation and asset panel.

**Implemented V1 capabilities**
- Conversational image-generation workflow.
- PNG, JPEG, and WebP reference-image uploads.
- Image-edit workflow using an uploaded or existing image.
- Agent planning, tool routing, execution state, retries, checkpoints, and evaluation.
- Provider abstraction supporting mock and Cloudflare image providers.
- Next.js frontend integrated with a FastAPI backend.

## 4. Engineering architecture and decisions

The frontend is built with Next.js, React, and TypeScript. The backend uses Python and FastAPI, with separate modules for planning, execution, tools, conversations, and image providers.

The agent uses a custom orchestration layer rather than directly coupling the application to a single provider SDK. This provides control over tool routing, execution limits, retries, checkpoints, and validation.

A provider abstraction separates workflow logic from image-generation infrastructure. The mock provider supports deterministic development and testing without consuming API credits. A Cloudflare provider is implemented, but live API generation has not yet been verified.

**Trade-offs:** Conversations are currently stored in memory, so they do not survive a backend restart. Authentication and durable storage are deferred to a later version.

## 5. V2 priorities

The next version should prioritise:
- Persistent conversation and asset history.
- User authentication and account-level projects.
- Model/provider selection and generation settings.
- URL and additional media attachments.
- Video generation and richer media workflows.
- Saved prompts, reusable skills, and workflow templates.

These features were deliberately excluded from the first version to keep the initial scope focused on a working image workflow.

## 6. Validation, limitations, and next steps

The backend test suite currently passes **46 tests**. Frontend linting and production-build checks have also passed in the development workflow. The upload and image-edit interface has been exercised in the browser.

The current evidence does not establish successful live Cloudflare generation; provider tests use mocked network responses. The configured provider and live credentials should be verified before presenting the application as production-connected.

The assignment requests the fal Agent SDK. This implementation instead uses custom Python orchestration. That is a deliberate architectural deviation, not SDK compliance, and should be evaluated as a trade-off.

**Next steps:** Verify live image generation if credentials are available, add persistent storage, and improve execution feedback and recovery for longer-running workflows.
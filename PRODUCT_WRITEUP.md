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

A provider abstraction separates workflow logic from image-generation infrastructure. The mock provider supports deterministic development and testing without consuming API credits. The Cloudflare image provider has also been verified through a live application workflow. The generated image was validated as a genuine PNG (1024 × 1024), with the provider response converted to PNG before storage. The live image-editing API path is implemented but has not yet been independently verified.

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

The backend test suite passes **46 tests**. Python compilation, frontend linting, and the frontend production build have also passed during development.

The application has been tested with live Cloudflare image generation. A generated image was successfully returned through the application, saved, and verified as a genuine PNG image with dimensions of 1024 × 1024. Automated provider tests additionally validate image conversion and output integrity.

The live Cloudflare image-editing API path has been implemented but has not yet been independently verified with a live request. Automated tests do not replace that verification.

The assignment requests the fal Agent SDK. This implementation instead uses custom Python orchestration. This is a deliberate architectural deviation, not SDK compliance, and remains a potential evaluation trade-off.

Other limitations include in-memory conversation storage, no persistent database, and no authentication or multi-user access controls.

**Next steps:** Verify live image editing, introduce persistent storage, and improve execution feedback and recovery for longer-running workflows.

"use client";

import { useRef, useState } from "react";

type Message = {
  role: "user" | "assistant";
  content: string;
  imageUrl?: string;
};

type ImageAsset = {
  url: string;
  description: string;
  operation: "generated" | "edited" | "uploaded";
};

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://127.0.0.1:8000";

export default function Home() {
  const [prompt, setPrompt] = useState("");
  const [assetsOpen, setAssetsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [assets, setAssets] = useState<ImageAsset[]>([]);
  const [activeProject, setActiveProject] = useState("My workspace");
  const [isGenerating, setIsGenerating] = useState(false);
  const [generationStatus, setGenerationStatus] = useState(
  "Preparing your request..."
   );
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  const fileInputRef = useRef<HTMLInputElement>(null);

  async function getOrCreateConversation(): Promise<string> {
    if (conversationId) return conversationId;

    const response = await fetch("/api/conversations", {
      method: "POST",
      cache: "no-store",
    });

    const data = await response.json();

    if (!response.ok || !data.conversation_id) {
      throw new Error(data.error || "Could not start a conversation.");
    }

    setConversationId(data.conversation_id);
    return data.conversation_id;
  }


  async function uploadImage(file: File) {
    const allowedTypes = [
      "image/png",
      "image/jpeg",
      "image/webp",
    ];

    if (!allowedTypes.includes(file.type)) {
      alert("Please select a PNG, JPEG or WebP image.");
      return;
    }

    if (file.size === 0 || file.size > 10 * 1024 * 1024) {
      alert("Image must be between 1 byte and 10 MB.");
      return;
    }

    setIsUploading(true);

    try {
      const id = await getOrCreateConversation();

      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(
        `/api/conversations/${encodeURIComponent(id)}/images`,
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Image upload failed.");
      }

      const imageUrl = `${BACKEND_URL}${data.image.url}`;

      setMessages((previous) => [
        ...previous,
        {
          role: "user",
          content: `Uploaded image: ${file.name}`,
          imageUrl,
        },
      ]);

      setAssets((previous) => [
        {
          url: imageUrl,
          description: file.name,
          operation: "uploaded",
        },
        ...previous,
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            error instanceof Error
              ? error.message
              : "Image upload failed.",
        },
      ]);
    } finally {
      setIsUploading(false);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }


  async function sendMessage() {
    const value = prompt.trim();

    if (!value || isGenerating) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", content: value },
    ]);

    setPrompt("");
    setIsGenerating(true);
    setGenerationStatus("Preparing your request...");

    try {
      const id = await getOrCreateConversation();

      const response = await fetch("/api/conversations/stream", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
        },
        body: JSON.stringify({
          conversation_id: id,
          message: value,
        }),
      });

      if (!response.ok || !response.body) {
        const data = await response.json().catch(() => ({}));
        throw new Error(
          data.error || "Could not start the image generation process."
        );
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      let buffer = "";
      type StreamTask = {
  tool?: string;
  status?: string;
  output?: { url?: string };
};

type StreamResult = {
  requires_clarification?: boolean;
  plan?: { clarification_question?: string };
  conversation?: {
    messages?: { content?: string }[];
    images?: { url?: string }[];
  };
  execution?: {
    status?: string;
    error?: string;
    results?: Record<string, StreamTask>;
  };
};

const finalResult: { current: StreamResult | null } = {
  current: null,
};

let streamError: string | null = null;

      function processFrame(frame: string) {
        const dataLine = frame
          .split("\n")
          .find((line) => line.startsWith("data:"));

        if (!dataLine) return;

        const rawData = dataLine.slice(5).trim();
        if (!rawData) return;

        const event = JSON.parse(rawData) as {
          type?: string;
          message?: string;
          description?: string;
          step_id?: string;
          error?: string;
          data?: StreamResult;
        };

        switch (event.type) {
          case "planning":
            setGenerationStatus(
              event.message || "Planning your image..."
            );
            break;

          case "execution_started":
            setGenerationStatus("Starting image creation...");
            break;

          case "step_started":
            setGenerationStatus(
              event.description
                ? `Working on: ${event.description}`
                : event.step_id
                  ? `Working on: ${event.step_id}`
                  : "Creating your image..."
            );
            break;

          case "step_completed":
            setGenerationStatus("Finishing your image...");
            break;

          case "step_skipped":
            setGenerationStatus("Updating your image workflow...");
            break;

          case "clarification":
            setGenerationStatus("Preparing your response...");
            break;

          case "error":
            streamError =
              event.message || event.error || "Image generation failed.";
            break;

          case "result":
            finalResult.current = event.data || null;
            break;

          case "done":
            setGenerationStatus("Almost done...");
            break;
        }
      }

      while (true) {
        const { value: chunk, done } = await reader.read();

        if (done) break;

        buffer += decoder.decode(chunk, { stream: true });
        buffer = buffer.replace(/\r\n/g, "\n");

        let boundary = buffer.indexOf("\n\n");

        while (boundary !== -1) {
          const frame = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);

          processFrame(frame);

          boundary = buffer.indexOf("\n\n");
        }
      }

      buffer += decoder.decode();

      if (buffer.trim()) {
        processFrame(buffer);
      }

      const streamResult = finalResult.current;

    if (!streamResult) {
        throw new Error(
          streamError || "The server did not return a final result."
        );
      }

      // Handle clarification questions
      if (streamResult.requires_clarification) {
        const clarification =
          streamResult.plan?.clarification_question ||
          streamResult.conversation?.messages?.at(-1)?.content ||
          "Could you provide a little more detail?";

        setMessages((previous) => [
          ...previous,
          { role: "assistant", content: clarification },
        ]);

        return;
      }

      const execution = streamResult.execution;
      const results = execution?.results || {};

      const imageTask = Object.values(results).find(
        (task) =>
          ["image_generate", "image_edit"].includes(task.tool || "") &&
          task.status === "completed"
      );

      const relativeImageUrl =
        imageTask?.output?.url ||
        streamResult.conversation?.images?.at(-1)?.url;

      const imageUrl = relativeImageUrl
        ? `${BACKEND_URL}${relativeImageUrl}`
        : undefined;

      if (execution?.status !== "completed") {
        throw new Error(
          execution?.error ||
            streamError ||
            "The image generation failed."
        );
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            imageTask?.tool === "image_edit"
              ? "Your image has been edited successfully."
              : "Your image has been generated successfully.",
          imageUrl,
        },
      ]);

      if (imageUrl) {
        setAssets((previous) => [
          {
            url: imageUrl,
            description: value,
            operation:
              imageTask?.tool === "image_edit" ? "edited" : "generated",
          },
          ...previous,
        ]);
      }
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            error instanceof Error
              ? error.message
              : "Something went wrong. Please try again.",
        },
      ]);
    } finally {
      setIsGenerating(false);
      setGenerationStatus("Preparing your request...");
    }
  }


  function newConversation() {
    if (isGenerating) return;

    setMessages([]);
    setConversationId(null);
    setActiveProject("My workspace");
  }

  return (
    <main className="workspace">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <span>Synthesis</span>
        </div>

        <button
          className="new-chat"
          onClick={newConversation}
          disabled={isGenerating}
        >
          <span>+</span> New conversation
        </button>

        <div className="nav-section">
          <p className="nav-label">WORKSPACE</p>
          <button className="nav-item active">⌂ <span>Home</span></button>
          <button className="nav-item">▦ <span>Projects</span></button>
          <button className="nav-item">◷ <span>Recent conversations</span></button>
        </div>

        <div className="nav-section">
          <p className="nav-label">YOUR PROJECTS</p>
          <button
            className="nav-item"
            onClick={() => setActiveProject("Product campaigns")}
          >
            <span className="project-dot purple" /> Product campaigns
          </button>
          <button
            className="nav-item"
            onClick={() => setActiveProject("Brand visuals")}
          >
            <span className="project-dot orange" /> Brand visuals
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="profile-avatar">U</div>
          <div>
            <p className="profile-name">Your workspace</p>
            <p className="profile-subtitle">Personal account</p>
          </div>
          <span className="profile-menu">···</span>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / {activeProject}</p>
          </div>

          <button
            className={`assets-toggle ${assetsOpen ? "selected" : ""}`}
            onClick={() => setAssetsOpen(!assetsOpen)}
          >
            ▧ <span>Assets</span>
          </button>
        </header>

        <div className="chat-area">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">✳</div>
              <p className="eyebrow">YOUR CREATIVE WORKSPACE</p>
              <h1>What are we creating today?</h1>
              <p className="welcome-description">
                Bring your ideas to life with AI-generated images.
                Describe what you have in mind and Synthesis will help
                turn it into a visual.
              </p>

              <div className="suggestions">
                <button
                  onClick={() =>
                    setPrompt(
                      "Create a premium product advertisement for my brand."
                    )
                  }
                >
                  <span>✧</span>
                  <strong>Product advertisement</strong>
                  <small>Create stunning product visuals</small>
                </button>

                <button
                  onClick={() =>
                    setPrompt(
                      "Create a professional social media product image."
                    )
                  }
                >
                  <span>▧</span>
                  <strong>Social media visuals</strong>
                  <small>Create engaging brand imagery</small>
                </button>

                <button
                  onClick={() =>
                    setPrompt(
                      "Create a premium studio photograph of my product."
                    )
                  }
                >
                  <span>◈</span>
                  <strong>Studio photography</strong>
                  <small>Generate polished product photos</small>
                </button>
              </div>
            </div>
          ) : (
            <div className="messages">
              {messages.map((message, index) => (
                <div key={index} className={`message ${message.role}`}>
                  <div className="message-avatar">
                    {message.role === "user" ? "U" : "S"}
                  </div>

                  <div className="message-content">
                    <p className="message-author">
                      {message.role === "user" ? "You" : "Synthesis"}
                    </p>

                    <p>{message.content}</p>

                    {message.imageUrl && (
                      <>
                        {/* eslint-disable-next-line @next/next/no-img-element */}
                        <img
                          src={message.imageUrl}
                          alt="AI-generated creative"
                          style={{
                            display: "block",
                            width: "min(100%, 560px)",
                            height: "auto",
                            borderRadius: "12px",
                            marginTop: "12px",
                          }}
                        />
                      </>
                    )}
                  </div>
                </div>
              ))}

              {isGenerating && (
                <div className="connection-note" aria-live="polite">
                  {generationStatus}
                </div>
              )}
            </div>
          )}

          <div className="composer-wrapper">
            <div className="composer">
              <textarea
                value={prompt}
                onChange={(event) => setPrompt(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    sendMessage();
                  }
                }}
                placeholder="Describe the image you want to create..."
                rows={2}
                disabled={isGenerating}
              />

              <div className="composer-footer">

              <div className="composer-tools">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  hidden
                  onChange={(event) => {
                    const file = event.target.files?.[0];

                    if (file) {
                      uploadImage(file);
                    }
                  }}
                />

                <button
                  type="button"
                  title="Upload an image"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isGenerating || isUploading}
                >
                  +
                </button>

                <span>
                  {isUploading ? "Uploading image..." : "Upload an image"}
                </span>
              </div>


                <button
                  className="send-button"
                  onClick={sendMessage}
                  disabled={!prompt.trim() || isGenerating || isUploading}
                  aria-label="Send message"
                >
                  {isGenerating ? "…" : "↑"}
                </button>
              </div>
            </div>

            <p className="composer-disclaimer">
              Synthesis can make mistakes. Review generated content before use.
            </p>
          </div>
        </div>
      </section>

      {assetsOpen && (
        <aside className="assets-panel">
          <div className="assets-header">
            <div>
              <h2>Assets</h2>
              <p>Your reusable creative library</p>
            </div>
            <button onClick={() => setAssetsOpen(false)}>×</button>
          </div>

          {assets.length === 0 ? (
            <div className="assets-empty">
              <div>▧</div>
              <strong>No assets yet</strong>
              <p>Your generated images will appear here.</p>
            </div>
          ) : (
            <div className="assets-grid">
              {assets.map((asset, index) => (
                <div className="asset-card" key={`${asset.url}-${index}`}>
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={asset.url}
                    alt={asset.description}
                  />
                  <div className="asset-info">
                    <strong>
                      {asset.operation === "uploaded"
                        ? "Uploaded image"
                        : asset.operation === "edited"
                          ? "Edited image"
                          : "Generated image"}
                    </strong>
                    <p>{asset.description}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </aside>
      )}
    </main>
  );
}

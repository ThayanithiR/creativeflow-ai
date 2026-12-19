
import { NextRequest, NextResponse } from "next/server";

interface AgentTask {
  status?: string;
  tool?: string;
  output?: {
    url?: string;
    asset_id?: string;
    provider?: string;
    content_type?: string;
    file_size?: number;
  };
}

interface AgentResponse {
  execution?: {
    status?: string;
    execution_id?: string;
    results?: Record<string, AgentTask>;
    evaluation?: {
      total_tasks: number;
      completed_tasks: number;
      failed_tasks: number;
      skipped_tasks: number;
      success_rate: number;
    };
  };
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    const input =
      typeof body.input === "string" ? body.input.trim() : "";

    if (!input) {
      return NextResponse.json(
        { error: "Message cannot be empty." },
        { status: 400 }
      );
    }

    if (input.length > 2000) {
      return NextResponse.json(
        { error: "Message is too long. Maximum 2000 characters." },
        { status: 400 }
      );
    }

    const backendUrl =
      process.env.BACKEND_URL || "http://127.0.0.1:8000";

    const response = await fetch(`${backendUrl}/agent/run`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ message: input }),
      cache: "no-store",
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error("Backend error:", errorText);

      return NextResponse.json(
        { error: "Image generation failed. Please try again." },
        { status: 502 }
      );
    }

    const data: AgentResponse = await response.json();

    const execution = data.execution;
    const results = execution?.results || {};

    const imageTask = Object.values(results).find(
      (task) =>
        task.tool === "image_generate" &&
        task.status === "completed"
    );

    const relativeImageUrl = imageTask?.output?.url;

    const imageUrl = relativeImageUrl
      ? `${backendUrl}${relativeImageUrl}`
      : null;

    return NextResponse.json({
      status: execution?.status,
      execution_id: execution?.execution_id,
      image_url: imageUrl,
      output: imageTask?.output || null,
      evaluation: execution?.evaluation || null,
    });
  } catch (error) {
    console.error("Synthesis agent API error:", error);

    return NextResponse.json(
      { error: "The AI agent request failed. Please try again." },
      { status: 500 }
    );
  }
}


import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL =
  process.env.BACKEND_URL || "http://127.0.0.1:8000";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    const conversationId =
      typeof body.conversation_id === "string"
        ? body.conversation_id
        : "";

    const message =
      typeof body.message === "string"
        ? body.message.trim()
        : "";

    if (!conversationId || !message) {
      return NextResponse.json(
        { error: "Conversation ID and message are required." },
        { status: 400 }
      );
    }

    if (message.length > 2000) {
      return NextResponse.json(
        { error: "Message cannot exceed 2000 characters." },
        { status: 400 }
      );
    }

    const response = await fetch(
      `${BACKEND_URL}/conversations/${encodeURIComponent(conversationId)}/chat/stream`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "text/event-stream",
        },
        body: JSON.stringify({ message }),
        cache: "no-store",
      }
    );

    if (!response.ok || !response.body) {
      const data = await response.json().catch(() => ({}));

      return NextResponse.json(
        {
          error:
            data.detail ||
            "Could not start the streaming conversation.",
        },
        { status: response.status || 502 }
      );
    }

    return new Response(response.body, {
      status: response.status,
      headers: {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache, no-transform",
        "X-Accel-Buffering": "no",
      },
    });
  } catch (error) {
    console.error("Conversation streaming error:", error);

    return NextResponse.json(
      { error: "The streaming conversation request failed." },
      { status: 502 }
    );
  }
}

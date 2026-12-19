
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL =
  process.env.BACKEND_URL || "http://127.0.0.1:8000";

// Create a conversation
export async function POST() {
  try {
    const response = await fetch(
      `${BACKEND_URL}/conversations`,
      {
        method: "POST",
        cache: "no-store",
      }
    );

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(
        { error: "Could not create conversation." },
        { status: response.status }
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error("Create conversation error:", error);

    return NextResponse.json(
      { error: "Backend is unavailable." },
      { status: 502 }
    );
  }
}

// Send a message to an existing conversation
export async function PUT(request: NextRequest) {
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
      `${BACKEND_URL}/conversations/${encodeURIComponent(conversationId)}/chat`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ message }),
        cache: "no-store",
      }
    );

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(
        {
          error:
            data.detail || "Image generation failed. Please try again.",
        },
        { status: response.status }
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error("Conversation chat error:", error);

    return NextResponse.json(
      { error: "The conversation request failed." },
      { status: 502 }
    );
  }
}

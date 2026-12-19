
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL =
  process.env.BACKEND_URL || "http://127.0.0.1:8000";

const MAX_UPLOAD_SIZE = 10 * 1024 * 1024;

const ALLOWED_TYPES = [
  "image/png",
  "image/jpeg",
  "image/webp",
];

type RouteContext = {
  params: Promise<{
    conversationId: string;
  }>;
};

export async function POST(
  request: NextRequest,
  context: RouteContext
) {
  try {
    const { conversationId } = await context.params;

    if (!conversationId) {
      return NextResponse.json(
        { error: "Conversation ID is required." },
        { status: 400 }
      );
    }

    const formData = await request.formData();
    const file = formData.get("file");

    if (!(file instanceof File)) {
      return NextResponse.json(
        { error: "Please select an image." },
        { status: 400 }
      );
    }

    if (!ALLOWED_TYPES.includes(file.type)) {
      return NextResponse.json(
        { error: "Only PNG, JPEG and WebP images are supported." },
        { status: 415 }
      );
    }

    if (file.size === 0 || file.size > MAX_UPLOAD_SIZE) {
      return NextResponse.json(
        { error: "Image must be between 1 byte and 10 MB." },
        { status: 413 }
      );
    }

    const backendForm = new FormData();
    backendForm.append("file", file, file.name);

    const response = await fetch(
      `${BACKEND_URL}/conversations/${encodeURIComponent(conversationId)}/images`,
      {
        method: "POST",
        body: backendForm,
        cache: "no-store",
      }
    );

    const data = await response.json();

    if (!response.ok) {
      return NextResponse.json(
        {
          error: data.detail || "Image upload failed.",
        },
        { status: response.status }
      );
    }

    return NextResponse.json(data);
  } catch (error) {
    console.error("Image upload error:", error);

    return NextResponse.json(
      { error: "Image upload failed. Please try again." },
      { status: 502 }
    );
  }
}


import os
from dotenv import load_dotenv

from app.providers.mock_provider import MockProvider
from app.providers.cloudflare_image_provider import CloudflareImageProvider


# Load environment variables from backend/.env
load_dotenv()


def get_provider():

    provider_name = os.getenv(
        "AI_PROVIDER",
        "mock"
    ).strip().lower()

    if provider_name == "mock":
        return MockProvider()

    raise ValueError(
        f"Unsupported AI provider: {provider_name}"
    )


def get_image_provider():

    provider_name = os.getenv(
        "IMAGE_PROVIDER",
        "mock"
    ).strip().lower()

    if provider_name == "mock":
        return MockProvider()

    if provider_name == "cloudflare":
        return CloudflareImageProvider()

    raise ValueError(
        f"Unsupported image provider: {provider_name}"
    )

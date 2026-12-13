
import os
from dotenv import load_dotenv

from app.providers.mock_provider import MockProvider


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

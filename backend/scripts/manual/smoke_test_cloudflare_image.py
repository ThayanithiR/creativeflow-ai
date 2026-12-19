
import os
import json
import base64
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID")
API_TOKEN = os.getenv("CLOUDFLARE_API_TOKEN")

if not ACCOUNT_ID or not API_TOKEN:
    raise ValueError("Cloudflare credentials are missing from .env")

if len(ACCOUNT_ID) != 32:
    raise ValueError("Cloudflare Account ID should be 32 characters. Check .env")

url = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{ACCOUNT_ID}/ai/run/@cf/black-forest-labs/flux-1-schnell"
)

payload = {
    "prompt": (
        "A premium professional sports shoe product advertisement, "
        "modern studio lighting, dark luxury background, "
        "photorealistic commercial photography"
    ),
    "steps": 4
}

request = urllib.request.Request(
    url,
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {API_TOKEN}",
        "Content-Type": "application/json"
    },
    method="POST"
)

try:
    print("Sending image generation request to Cloudflare...")

    with urllib.request.urlopen(request, timeout=180) as response:
        content_type = response.headers.get("Content-Type", "")

        if "image/" in content_type:
            image_bytes = response.read()
        else:
            data = json.loads(response.read().decode("utf-8"))

            if data.get("success") is False:
                raise RuntimeError(
                    "Cloudflare API error: " +
                    str(data.get("errors", "Unknown error"))
                )

            result = data.get("result")

            if isinstance(result, dict):
                image_data = result.get("image")
            elif isinstance(result, str):
                image_data = result
            else:
                image_data = None

            if not image_data:
                raise RuntimeError(
                    "No image returned. Response structure: " +
                    str(list(data.keys()))
                )

            image_bytes = base64.b64decode(image_data)

    output_dir = Path("app/static/generated")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "cloudflare_test.png"
    output_file.write_bytes(image_bytes)

    print("SUCCESS: Real image generated!")
    print(f"Saved to: {output_file.resolve()}")
    print(f"Image size: {len(image_bytes)} bytes")

except urllib.error.HTTPError as error:
    print(f"Cloudflare HTTP error: {error.code}")
    print(error.read().decode("utf-8", errors="replace"))

except urllib.error.URLError as error:
    print("Connection error:", error.reason)

except Exception as error:
    print("Generation failed:", str(error))

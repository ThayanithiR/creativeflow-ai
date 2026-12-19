
import os
import json
import uuid
import base64
import urllib.request
import urllib.error

from pathlib import Path
from dotenv import load_dotenv
from io import BytesIO
from PIL import Image


BACKEND_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BACKEND_DIR / ".env")


class CloudflareImageProvider:

    def __init__(self):

        self.account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
        self.api_token = os.getenv("CLOUDFLARE_API_TOKEN")

        if not self.account_id or not self.api_token:
            raise ValueError(
                "Cloudflare credentials are missing from backend/.env"
            )

        if len(self.account_id) != 32:
            raise ValueError(
                "Invalid Cloudflare Account ID"
            )

        self.model = "@cf/black-forest-labs/flux-1-schnell"

        self.url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.account_id}/ai/run/{self.model}"
        )


    def _save_png(self, image_bytes: bytes, prefix: str) -> tuple[str, int]:

        with Image.open(BytesIO(image_bytes)) as image:
            image.load()

            if image.mode in ("RGBA", "LA") or "transparency" in image.info:
                image = image.convert("RGBA")
            else:
                image = image.convert("RGB")

            buffer = BytesIO()
            image.save(buffer, format="PNG")

        png_bytes = buffer.getvalue()

        output_dir = (
            BACKEND_DIR / "app" / "static" / "generated"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        filename = f"{prefix}_{uuid.uuid4().hex}.png"
        output_file = output_dir / filename

        output_file.write_bytes(png_bytes)

        return filename, len(png_bytes)


    def generate_image(self, description: str, context: dict) -> dict:

        payload = {
            "prompt": description,
            "steps": 4
        }

        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json"
            },
            method="POST"
        )

        try:

            with urllib.request.urlopen(request, timeout=170) as response:

                content_type = response.headers.get(
                    "Content-Type", ""
                )

                if "image/" in content_type:

                    image_bytes = response.read()

                else:

                    data = json.loads(
                        response.read().decode("utf-8")
                    )

                    if data.get("success") is False:
                        raise RuntimeError(
                            f"Cloudflare API error: {data.get('errors')}"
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
                            "Cloudflare returned no image"
                        )

                    image_bytes = base64.b64decode(image_data)

            if not image_bytes:
                raise RuntimeError("Generated image is empty")

            filename, file_size = self._save_png(
                    image_bytes,
                    "image"
                )

            return {
                "status": "completed",
                "output": {
                    "asset_id": f"cloudflare-image-{uuid.uuid4().hex[:8]}",
                    "url": f"/generated/{filename}",
                    "description": description,
                    "provider": "cloudflare",
                    "content_type": "image/png",
                    "file_size": file_size
                }
            }

        except urllib.error.HTTPError as error:

            error_body = error.read().decode(
                "utf-8",
                errors="replace"
            )

            raise RuntimeError(
                f"Cloudflare HTTP error {error.code}: {error_body}"
            ) from error

        except urllib.error.URLError as error:

            raise RuntimeError(
                f"Cloudflare connection error: {error.reason}"
            ) from error


    def edit_image(self, description: str, context: dict) -> dict:

        current_image = context.get("current_image")

        if not isinstance(current_image, dict):
            raise ValueError("No current image provided for editing")

        image_url = current_image.get("url")

        if not isinstance(image_url, str):
            raise ValueError("Current image URL is missing")

        if not image_url.startswith("/generated/"):
            raise ValueError("Invalid current image URL")

        filename = Path(image_url).name

        if filename != image_url.removeprefix("/generated/"):
            raise ValueError("Invalid image filename")

        image_path = (
            BACKEND_DIR
            / "app"
            / "static"
            / "generated"
            / filename
        )

        if not image_path.is_file():
            raise FileNotFoundError("Current image file not found")

        # Prepare a temporary reference image.
        with Image.open(image_path) as original:
            reference = original.convert("RGB")
            reference.thumbnail((511, 511))

            image_buffer = BytesIO()
            reference.save(image_buffer, format="JPEG", quality=90)

        reference_bytes = image_buffer.getvalue()

        # Build multipart form data.
        boundary = f"----CreativeFlow{uuid.uuid4().hex}"

        parts = []

        def add_field(name: str, value: str):
            parts.append(
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{name}"\r\n'
                "\r\n"
                f"{value}\r\n"
            )

        add_field("prompt", description)
        add_field("width", "1024")
        add_field("height", "1024")

        parts.append(
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; '
            'name="input_image_0"; filename="reference.jpg"\r\n'
            "Content-Type: image/jpeg\r\n"
            "\r\n"
        )

        body = b"".join(
            part.encode("utf-8") if isinstance(part, str) else part
            for part in parts
        )

        body += reference_bytes
        body += f"\r\n--{boundary}--\r\n".encode("utf-8")

        # Send the editing request to FLUX.2 Klein.
        model = "@cf/black-forest-labs/flux-2-klein-9b"

        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.account_id}/ai/run/{model}"
        )

        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": f"multipart/form-data; boundary={boundary}"
            },
            method="POST"
        )

        try:
            with urllib.request.urlopen(request, timeout=170) as response:

                content_type = response.headers.get("Content-Type", "")

                if "image/" in content_type:
                    image_bytes = response.read()

                else:
                    data = json.loads(
                        response.read().decode("utf-8")
                    )

                    if data.get("success") is False:
                        raise RuntimeError(
                            f"Cloudflare API error: {data.get('errors')}"
                        )

                    result = data.get("result")

                    image_data = (
                        result.get("image")
                        if isinstance(result, dict)
                        else result if isinstance(result, str)
                        else None
                    )

                    if not image_data:
                        raise RuntimeError(
                            "Cloudflare returned no edited image"
                        )

                    image_bytes = base64.b64decode(image_data)

            if not image_bytes:
                raise RuntimeError("Edited image is empty")

            # Save as a genuine PNG; preserve the original.
            filename, file_size = self._save_png(
                image_bytes,
                "edited"
            )

            return {
                "status": "completed",
                "output": {
                    "asset_id": f"cloudflare-edit-{uuid.uuid4().hex[:8]}",
                    "url": f"/generated/{filename}",
                    "description": description,
                    "provider": "cloudflare",
                    "content_type": "image/png",
                    "file_size": file_size,
                    "source_asset_id": current_image.get("asset_id")
                }
            }

        except urllib.error.HTTPError as error:
            error_body = error.read().decode(
                "utf-8",
                errors="replace"
            )
            raise RuntimeError(
                f"Cloudflare HTTP error {error.code}: {error_body}"
            ) from error

        except urllib.error.URLError as error:
            raise RuntimeError(
                f"Cloudflare connection error: {error.reason}"
            ) from error

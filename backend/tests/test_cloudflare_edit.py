
import base64
import json
from io import BytesIO

from PIL import Image

from app.providers.cloudflare_image_provider import CloudflareImageProvider


class MockResponse:

    def __init__(self, image_bytes):
        self.image_bytes = image_bytes
        self.headers = {"Content-Type": "application/json"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self):
        return json.dumps({
            "success": True,
            "result": {
                "image": base64.b64encode(
                    self.image_bytes
                ).decode("utf-8")
            }
        }).encode("utf-8")


def test_cloudflare_image_edit(monkeypatch, tmp_path):

    # Create a real reference image for the test.
    generated_dir = (
        tmp_path / "app" / "static" / "generated"
    )
    generated_dir.mkdir(parents=True)

    original_path = generated_dir / "original.png"

    original_image = Image.new(
        "RGB",
        (1024, 1024),
        "red"
    )
    original_image.save(original_path)

    original_bytes = original_path.read_bytes()

    # Prepare a mocked Cloudflare response.
    edited_buffer = BytesIO()
    Image.new("RGB", (1024, 1024), "blue").save(
        edited_buffer,
        format="PNG"
    )
    edited_bytes = edited_buffer.getvalue()

    captured = {}

    def mock_urlopen(request, timeout):

        captured["url"] = request.full_url
        captured["body"] = request.data
        captured["headers"] = request.headers
        captured["timeout"] = timeout

        return MockResponse(edited_bytes)

    monkeypatch.setattr(
        "app.providers.cloudflare_image_provider.BACKEND_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        "app.providers.cloudflare_image_provider.urllib.request.urlopen",
        mock_urlopen
    )

    monkeypatch.setenv(
        "CLOUDFLARE_ACCOUNT_ID",
        "a" * 32
    )
    monkeypatch.setenv(
        "CLOUDFLARE_API_TOKEN",
        "test-token"
    )

    provider = CloudflareImageProvider()

    result = provider.edit_image(
        "Change the red background to blue",
        {
            "current_image": {
                "asset_id": "original-123",
                "url": "/generated/original.png"
            }
        }
    )

    output = result["output"]

    # Verify successful editing response.
    assert result["status"] == "completed"
    assert output["asset_id"].startswith("cloudflare-edit-")
    assert output["provider"] == "cloudflare"
    assert output["source_asset_id"] == "original-123"

    # Verify correct Cloudflare model.
    assert "flux-2-klein-9b" in captured["url"]

    # Verify multipart fields.
    body = captured["body"]

    assert b'name="prompt"' in body
    assert b"Change the red background to blue" in body
    assert b'name="input_image_0"' in body
    assert b'name="width"' in body
    assert b'name="height"' in body

    assert "multipart/form-data" in captured["headers"]["Content-type"]

    # Verify the original image was not modified.
    assert original_path.read_bytes() == original_bytes

    # Verify edited image was saved separately.
    edited_path = generated_dir / output["url"].removeprefix(
        "/generated/"
    )

    assert edited_path.exists()

    with Image.open(edited_path) as edited_image:
        assert edited_image.size == (1024, 1024)
        assert edited_image.getpixel((0, 0)) == (0, 0, 255)

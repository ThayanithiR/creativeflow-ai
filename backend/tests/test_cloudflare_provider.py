
import base64
import json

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


def test_cloudflare_image_generation(monkeypatch, tmp_path):

    image_bytes = b"fake-image-data"

    monkeypatch.setattr(
        "app.providers.cloudflare_image_provider.BACKEND_DIR",
        tmp_path
    )

    monkeypatch.setattr(
        "app.providers.cloudflare_image_provider.urllib.request.urlopen",
        lambda *args, **kwargs: MockResponse(image_bytes)
    )

    provider = CloudflareImageProvider()

    result = provider.generate_image(
        "Premium sports shoe advertisement",
        {}
    )

    output = result["output"]

    assert result["status"] == "completed"
    assert output["asset_id"].startswith("cloudflare-image-")
    assert output["provider"] == "cloudflare"
    assert output["url"].startswith("/generated/")

    saved_file = (
    tmp_path
    / "app"
    / "static"
    / "generated"
    / output["url"].removeprefix("/generated/")
)

    assert saved_file.exists()
    assert saved_file.read_bytes() == image_bytes

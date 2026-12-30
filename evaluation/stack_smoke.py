"""Exercise the disposable Compose environment started by CI."""

import io
import secrets
import time
import httpx
from PIL import Image, ImageDraw, ImageFont


def check():
    with httpx.Client(
        base_url="http://127.0.0.1:8080/api/", headers={"x-study": "1"}, timeout=30
    ) as c:
        for _ in range(45):
            try:
                if c.get("ready").status_code == 200:
                    break
            except httpx.TransportError:
                pass
            time.sleep(2)
        else:
            raise RuntimeError("API was not ready")
        c.post(
            "login",
            json={
                "register": True,
                "email": secrets.token_hex(10) + "@example.test",
                "password": secrets.token_urlsafe(30),
            },
        ).raise_for_status()
        try:
            img = Image.new("RGB", (1024, 180), "white")
            ImageDraw.Draw(img).text(
                (40, 42),
                "Solar energy is renewable",
                font=ImageFont.load_default(size=54),
                fill="black",
            )
            buf = io.BytesIO()
            img.save(buf, "PNG")
            key = (
                c.post(
                    "upload",
                    files={"file": ("sample.png", buf.getvalue(), "image/png")},
                )
                .raise_for_status()
                .json()["id"]
            )
            for _ in range(60):
                row = c.get("document/" + key).raise_for_status().json()
                if row["status"] == "Ready":
                    break
                time.sleep(1)
            assert row["status"] == "Ready" and row["chunks"][0]["ocr"]
            response = c.post(
                "run", json={"question": "Solar", "documents": [key], "mode": "Ask"}
            ).raise_for_status()
            assert (
                "event: done" in response.text and "renewable" in response.text.lower()
            )
        finally:
            c.delete("account").raise_for_status()


if __name__ == "__main__":
    check()

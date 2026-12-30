import shutil
from io import BytesIO

import pytest
from PIL import Image, ImageDraw, ImageFont

from ingest import extract, ocr_engine


@pytest.mark.parametrize("ext", ["png", "pdf"])
def test_actual_ocr(ext):
    if not shutil.which(ocr_engine().pytesseract.tesseract_cmd):
        pytest.skip("Tesseract missing")
    if ext == "pdf" and not shutil.which("pdftoppm"):
        pytest.skip("Poppler missing")
    image = Image.new("RGB", (1000, 200), "white")
    ImageDraw.Draw(image).text(
        (40, 40),
        "Solar energy is renewable",
        fill="black",
        font=ImageFont.load_default(size=54),
    )
    buffer = BytesIO()
    image.save(buffer, format=ext)
    [(text, used_ocr)] = extract(buffer.getvalue(), ext)
    assert used_ocr and "Solar energy is renewable" in text

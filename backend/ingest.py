import os
import shutil
from io import BytesIO
from pathlib import Path
from threading import BoundedSemaphore
from zipfile import ZipFile

from storage import put

slots = BoundedSemaphore(2)


def ocr_engine():
    import pytesseract

    executable = os.getenv("TESSERACT_PATH") or shutil.which("tesseract")
    if not executable and os.name == "nt":
        executable = str(
            Path(os.environ["ProgramFiles"]) / "Tesseract-OCR" / "tesseract.exe"
        )
    if executable:
        pytesseract.pytesseract.tesseract_cmd = executable
    return pytesseract


def extract(raw, ext):
    f = BytesIO(raw)
    if ext in ("docx", "pptx"):
        with ZipFile(f) as archive:
            if sum(i.file_size for i in archive.infolist()) > 40000000:
                raise ValueError()
        f.seek(0)
    if ext == "docx":
        from docx import Document

        yield "\n".join(p.text for p in Document(f).paragraphs), False
    elif ext == "pptx":
        from pptx import Presentation

        for slide in Presentation(f).slides:
            yield "\n".join(getattr(s, "text", "") for s in slide.shapes), False
    elif ext in ("txt", "md"):
        yield raw.decode("utf-8-sig"), False
    elif ext == "pdf":
        from pdf2image import convert_from_bytes
        from pypdf import PdfReader

        reader = PdfReader(f)
        if len(reader.pages) > 100:
            raise ValueError()
        for n, page in enumerate(reader.pages, 1):
            text = page.extract_text() or ""
            if text.strip():
                yield text, False
            else:
                image = convert_from_bytes(
                    raw, first_page=n, last_page=n, size=1600, timeout=15
                )[0]
                yield ocr_engine().image_to_string(image, timeout=15), True
    else:
        from PIL import Image

        image = Image.open(f)
        if image.width * image.height > 16000000:
            raise ValueError()
        yield ocr_engine().image_to_string(image, timeout=15), True


def ingest(owner, id, data, raw, ext):
    with slots:
        try:
            put(owner, "document", dict(data, status="Extracting"), id)
            chunks = []
            for page, (text, ocr) in enumerate(extract(raw, ext), 1):
                tokens = text.split()
                for start in range(0, len(tokens), 180):
                    chunks.append(
                        dict(
                            text=" ".join(tokens[start : start + 210]),
                            page=page,
                            ocr=ocr,
                            ref=f"{id}-{len(chunks)}",
                        )
                    )
                    if len(chunks) > 500:
                        raise ValueError()
            if not chunks:
                raise ValueError()
            put(owner, "document", dict(data, status="Ready", chunks=chunks), id)
        except Exception:
            put(
                owner,
                "document",
                dict(
                    data,
                    status="Failed • check format, length or OCR setup and re-upload",
                ),
                id,
            )

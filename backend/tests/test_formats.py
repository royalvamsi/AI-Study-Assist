import sys
from pathlib import Path
from io import BytesIO

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ingest import extract
from retrieval_cache import lookup
from study import parse_goal, Criteria, rank
from generation import generate


def test_multipage_pdf():
    from reportlab.pdfgen.canvas import Canvas

    f = BytesIO()
    pdf = Canvas(f)
    for topic in ("Python", "Biology"):
        pdf.drawString(20, 40, topic)
        pdf.showPage()
    pdf.save()
    pages = list(extract(f.getvalue(), "pdf"))
    assert [t.strip() for t, _ in pages] == ["Python", "Biology"]


def test_word():
    from docx import Document

    doc = Document()
    doc.add_paragraph("Linear algebra")
    f = BytesIO()
    doc.save(f)
    assert list(extract(f.getvalue(), "docx")) == [("Linear algebra", False)]


def test_slides():
    from pptx import Presentation

    doc = Presentation()
    slide = doc.slides.add_slide(doc.slide_layouts[0])
    slide.shapes.title.text = "Cell division"
    f = BytesIO()
    doc.save(f)
    assert "Cell division" in next(extract(f.getvalue(), "pptx"))[0]


def test_cache():
    chunks = [dict(ref="unique-test-case", text="Cell division")]
    assert lookup("test1", "cell", chunks, False) == (chunks, False)
    assert lookup("test1", "cell", chunks, False) == (chunks, True)
    assert lookup("test2", "cell", chunks, False) == (chunks, False)
    assert lookup("test1", "cell", [], False) == ([], False)


def test_save8():
    c = parse_goal(
        "Machine learning course under ₹1,500 in 30 days one hour per day with projects and a certificate",
        Criteria(budget=0, days=2, hours=4),
    )
    assert (c.budget, c.days, c.hours) == (1500, 30, 1)
    result = rank(c)
    assert result[0]["title"] == "Machine learning foundations"
    assert all(not x["reasons"] or x["score"] is None for x in result)


def test_structured_generation(monkeypatch):
    from unittest.mock import MagicMock
    from runtime import Goal
    import json

    fake = MagicMock()
    monkeypatch.setattr("generation.get_groq_client", lambda: fake)
    create = fake.with_options.return_value.chat.completions.create
    item = dict(
        front="What supplies energy?",
        back="ATP",
        options=["ATP", "RNA"],
        quote="ATP supplies energy.",
        evidence=1,
    )
    create.return_value.choices[0].message.content = json.dumps(
        {"items": [dict(item, quote="An invented explanation"), item]}
    )
    out = generate(
        [dict(text="ATP supplies energy.", page=2, name="biology")],
        Goal(question="Test me"),
        "Choice",
    )
    assert len(out) == 1 and out[0]["page"] == 2

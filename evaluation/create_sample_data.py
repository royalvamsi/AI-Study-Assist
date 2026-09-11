"""
Generates a realistic, multi-paragraph Biology & Cell Energy study guide PDF.
"""
import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def create_sample_study_pdf(output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=54,
        leftMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontSize=20,
        leading=24,
        spaceAfter=12
    )
    heading_style = ParagraphStyle(
        'DocHeading',
        parent=styles['Heading2'],
        fontSize=14,
        leading=18,
        spaceBefore=10,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontSize=10.5,
        leading=15,
        spaceAfter=8
    )

    story = [
        Paragraph("Biology Revision Guide: Cell Biology, Organelles & Energy", title_style),
        Spacer(1, 10),
        Paragraph("1. The Classical Cell Theory", heading_style),
        Paragraph("The cell theory constitutes one of the foundations of biology. It establishes three fundamental tenets: first, all living organisms are composed of one or more biological cells. Second, the cell is the most elemental unit of structure, function, and organization in all life forms. Third, all cells arise from pre-existing living cells via cellular division.", body_style),
        Spacer(1, 6),
        Paragraph("2. Cellular Organelles and Their Functions", heading_style),
        Paragraph("<b>Mitochondria:</b> Often termed the powerhouse of the cell, mitochondria generate most of the chemical energy needed to power biochemical reactions via ATP (adenosine triphosphate) synthesis. Aerobic cellular respiration occurs in the inner mitochondrial membrane and matrix.", body_style),
        Paragraph("<b>Ribosomes:</b> Ribosomes are complex macromolecular machines found within all biological cells that perform protein synthesis. They translate messenger RNA (mRNA) sequences into polypeptide chains composed of amino acids.", body_style),
        Paragraph("<b>Chloroplasts:</b> Found in plant cells and algae, chloroplasts conduct photosynthesis. They absorb sunlight via chlorophyll pigments to convert carbon dioxide and water into glucose and oxygen.", body_style),
        Spacer(1, 6),
        Paragraph("3. Cellular Transport Mechanisms", heading_style),
        Paragraph("<b>Diffusion & Osmosis:</b> Diffusion is the passive movement of solute particles from an area of higher concentration to lower concentration until dynamic equilibrium is achieved. Osmosis specifically refers to the passive diffusion of water molecules across a selectively permeable membrane.", body_style),
        Paragraph("<b>Active Transport:</b> Unlike passive transport, active transport requires metabolic energy in the form of ATP to pump molecules against their concentration gradient, as demonstrated by the cellular sodium-potassium pump.", body_style),
    ]

    doc.build(story)
    print(f"Sample PDF successfully generated at: {output_path}")

if __name__ == "__main__":
    out_file = os.path.join(os.path.dirname(__file__), "sample_docs", "biology_cell_guide.pdf")
    create_sample_study_pdf(out_file)

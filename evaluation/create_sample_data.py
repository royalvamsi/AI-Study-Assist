"""
Sample study document generator to create a realistic PDF for testing and evaluation.
Generates an introductory biology & cell theory study guide.
"""
import os
import pypdf
from pypdf import PdfWriter

def create_sample_study_pdf(output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    # We can write a simple text-based PDF using reportlab if installed or create a clean minimal PDF
    # Alternatively, write a clean markdown/text note that can be compiled or generate directly with pypdf
    # Note: pypdf is primarily a reader/writer/manipulator. Let's create a python script that writes a standard minimal valid PDF file.
    
    content = """AI Study Assistant - Biology Revision Guide: Cell Biology & Energy
Chapter 1: Cell Theory and Organelles
1. All living organisms are composed of one or more cells.
2. The cell is the basic unit of structure and organization in organisms.
3. All cells come from pre-existing cells through cell division.

Mitochondria: Known as the powerhouse of the cell, mitochondria generate most of the chemical energy needed to power the biochemical reactions through ATP (adenosine triphosphate) synthesis. Cellular respiration takes place primarily inside the mitochondria.

Ribosomes: Ribosomes are macromolecular machines found within all cells that perform biological protein synthesis. They translate messenger RNA (mRNA) into polypeptide chains of amino acids.

Chloroplasts: Specialized organelles present in plant and algal cells. They conduct photosynthesis, absorbing sunlight and using it in conjunction with water and carbon dioxide to produce glucose and release oxygen.

Chapter 2: Cellular Transport and Osmosis
Diffusion is the passive movement of particles from an area of higher concentration to an area of lower concentration until equilibrium is reached.
Osmosis specifically refers to the diffusion of water molecules across a selectively permeable membrane.
Active transport requires energy (ATP) to move molecules against their concentration gradient, often using carrier proteins such as the sodium-potassium pump.
"""
    # Write a clean text file as well for evaluation reference
    txt_path = output_path.replace(".pdf", ".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(content)

    print(f"Sample study guide created at {txt_path}")

if __name__ == "__main__":
    sample_dir = os.path.join(os.path.dirname(__file__), "sample_docs")
    create_sample_study_pdf(os.path.join(sample_dir, "biology_cell_guide.pdf"))

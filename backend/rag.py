import os
from typing import List, Optional, Tuple, Dict, Any
import chromadb
from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from pypdf import PdfReader
import pytesseract
from pdf2image import convert_from_path

# Optional Tesseract / Poppler path overrides
TESSERACT_PATH = os.getenv("TESSERACT_PATH", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

POPPLER_PATH = os.getenv("POPPLER_PATH", r"C:\Program Files\poppler\bin")
if not os.path.exists(POPPLER_PATH):
    POPPLER_PATH = None  # Fallback to system PATH if directory does not exist

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
os.makedirs(CHROMA_PATH, exist_ok=True)

# Persistent ChromaDB client and collection
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection("study_docs")

# Initialize fastembed embedding model (fast, ONNX-based, 0 rate limits, zero scipy DLL issues)
_embedder = None
_reranker = None

def get_embedder():
    global _embedder
    if _embedder is None:
        # Uses BAAI/bge-small-en-v1.5 (384 dimensions, industry standard for RAG retrieval)
        _embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    return _embedder

def get_reranker():
    global _reranker
    if _reranker is None:
        _reranker = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")
    return _reranker

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract raw text from an uploaded PDF file."""
    reader = PdfReader(pdf_path)
    full_text = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            full_text.append(text)
    return "\n".join(full_text)

def extract_text_with_ocr_fallback(pdf_path: str) -> Tuple[str, bool]:
    """
    Returns (text, used_ocr).
    Tries normal text extraction first; falls back to OCR only if that yields
    near-empty text (i.e., the PDF is scanned or image-based).
    """
    text = extract_text_from_pdf(pdf_path)

    # Heuristic: if extracted text is sufficiently long, this is a native digital PDF
    if len(text.strip()) > 100:
        return text, False

    print(f"Text extraction yielded minimal content ({len(text.strip())} chars) — falling back to OCR for {pdf_path}")
    try:
        kwargs = {}
        if POPPLER_PATH:
            kwargs["poppler_path"] = POPPLER_PATH
        images = convert_from_path(pdf_path, **kwargs)
    except Exception as e:
        print(f"OCR fallback failed to convert PDF to images: {e}")
        return text, False

    ocr_text_parts = []
    for i, image in enumerate(images):
        try:
            page_text = pytesseract.image_to_string(image)
            if page_text.strip():
                ocr_text_parts.append(page_text)
        except Exception as ocr_err:
            print(f"OCR processing failed on page {i + 1}: {ocr_err}")

    ocr_text = "\n".join(ocr_text_parts).strip()
    if ocr_text:
        return ocr_text, True

    return text, False

def extract_text_from_docx(file_path: str) -> str:
    """Extract text from Word (.docx) documents."""
    try:
        import docx
        doc = docx.Document(file_path)
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    full_text.append(row_text)
        return "\n".join(full_text)
    except Exception as e:
        print(f"Error parsing docx {file_path}: {e}")
        return ""

def extract_text_from_pptx(file_path: str) -> str:
    """Extract text from PowerPoint (.pptx) slides."""
    try:
        from pptx import Presentation
        prs = Presentation(file_path)
        full_text = []
        for i, slide in enumerate(prs.slides):
            slide_text = []
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_text.append(shape.text.strip())
            if slide_text:
                full_text.append(f"--- Slide {i + 1} ---\n" + "\n".join(slide_text))
        return "\n\n".join(full_text)
    except Exception as e:
        print(f"Error parsing pptx {file_path}: {e}")
        return ""

def extract_text_from_txt(file_path: str) -> str:
    """Extract text from plain text (.txt) files."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1") as f:
            return f.read()

def extract_text_from_file(file_path: str) -> Tuple[str, bool]:
    """
    Auto-detects format from extension and extracts text.
    Returns (text, used_ocr).
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".docx":
        return extract_text_from_docx(file_path), False
    elif ext == ".pptx":
        return extract_text_from_pptx(file_path), False
    elif ext in [".txt", ".md"]:
        return extract_text_from_txt(file_path), False
    elif ext == ".pdf":
        return extract_text_with_ocr_fallback(file_path)
    else:
        try:
            return extract_text_from_txt(file_path), False
        except Exception:
            return extract_text_with_ocr_fallback(file_path)

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """
    Split text into word-based chunks with overlapping windows
    to maintain context across chunk boundaries.
    """
    words = text.split()
    if not words:
        return []
    chunks = []
    step = max(1, chunk_size - overlap)
    for i in range(0, len(words), step):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    return chunks

def ingest_document(file_path: str, doc_id: str, filename: str = "document") -> Tuple[int, bool]:
    """
    Reads a document (.pdf, .docx, .pptx, .txt), chunks it, generates vector embeddings,
    and stores them in persistent ChromaDB with document metadata.
    Returns (chunks_count, used_ocr).
    """
    text, used_ocr = extract_text_from_file(file_path)
    if not text.strip():
        raise ValueError(f"Could not extract readable text from '{filename}'. The file may be empty or unreadable.")
    
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("Could not create text chunks from document.")

    embedder = get_embedder()
    embeddings = [emb.tolist() for emb in embedder.embed(chunks)]
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [
        {"doc_id": doc_id, "filename": filename, "chunk_index": i, "used_ocr": used_ocr}
        for i in range(len(chunks))
    ]
    
    collection.add(
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    return len(chunks), used_ocr

def delete_document(doc_id: str) -> dict:
    """
    Deletes all chunks and metadata associated with doc_id from ChromaDB,
    and removes corresponding document files from disk if present.
    """
    data = collection.get(where={"doc_id": doc_id})
    chunk_ids = data.get("ids", [])
    count = len(chunk_ids)
    if count > 0:
        collection.delete(ids=chunk_ids)
    
    # Remove files from documents directory matching doc_id
    doc_dir = os.path.join(os.path.dirname(__file__), "documents")
    deleted_files = []
    if os.path.exists(doc_dir):
        for fname in os.listdir(doc_dir):
            if fname.startswith(f"{doc_id}_"):
                fpath = os.path.join(doc_dir, fname)
                try:
                    os.remove(fpath)
                    deleted_files.append(fname)
                except Exception as e:
                    print(f"Failed to remove file {fname}: {e}")

    return {
        "success": True,
        "doc_id": doc_id,
        "chunks_deleted": count,
        "files_deleted": deleted_files
    }

def retrieve_detailed(query: str, top_k: int = 4, doc_id: Optional[str] = None, rerank: bool = True) -> Dict[str, Any]:
    """
    Retrieves semantically relevant text chunks along with confidence scoring.
    Returns:
      {
        "chunks": List[str],
        "confidence": "high" | "medium" | "low",
        "score": float, # 0.0 to 1.0
        "top_distance": float
      }
    """
    count = collection.count()
    if count == 0:
        return {"chunks": [], "confidence": "low", "score": 0.0, "top_distance": 1.0}
    
    where_filter = {"doc_id": doc_id} if (doc_id and doc_id != "all") else None
    fetch_k = min(top_k * 3, count) if rerank else min(top_k, count)
    
    if where_filter:
        matching = collection.get(where=where_filter, include=[])
        matching_count = len(matching.get("ids", []))
        if matching_count == 0:
            return {"chunks": [], "confidence": "low", "score": 0.0, "top_distance": 1.0}
        fetch_k = min(fetch_k, matching_count)

    embedder = get_embedder()
    query_embedding = [emb.tolist() for emb in embedder.embed([query])][0]
    
    query_kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": fetch_k,
        "include": ["documents", "distances"]
    }
    if where_filter:
        query_kwargs["where"] = where_filter

    results = collection.query(**query_kwargs)
    
    if not (results and "documents" in results and results["documents"] and results["documents"][0]):
        return {"chunks": [], "confidence": "low", "score": 0.0, "top_distance": 1.0}
    
    chunks = results["documents"][0]
    distances = results.get("distances", [[]])[0] if "distances" in results else []
    top_distance = distances[0] if distances else 0.5
    
    # Calculate similarity score: cosine distance in ChromaDB is usually 0..2
    sim_score = max(0.0, min(1.0, 1.0 - (top_distance / 2.0 if top_distance > 1.0 else top_distance * 0.65)))
    sim_score = round(sim_score, 2)
    
    if top_distance <= 0.48 or sim_score >= 0.72:
        confidence = "high"
    elif top_distance <= 0.75 or sim_score >= 0.48:
        confidence = "medium"
    else:
        confidence = "low"

    if rerank and len(chunks) > 1:
        try:
            reranker = get_reranker()
            scores = list(reranker.rerank(query, chunks))
            scored_chunks = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
            chunks = [chunk for _, chunk in scored_chunks[:top_k]]
        except Exception:
            chunks = chunks[:top_k]
    else:
        chunks = chunks[:top_k]

    return {
        "chunks": chunks,
        "confidence": confidence,
        "score": sim_score,
        "top_distance": round(top_distance, 3)
    }

def retrieve(query: str, top_k: int = 4, doc_id: Optional[str] = None, rerank: bool = True) -> List[str]:
    """Retrieves the most semantically relevant text chunks (backward compatible)."""
    return retrieve_detailed(query, top_k=top_k, doc_id=doc_id, rerank=rerank)["chunks"]

def get_documents() -> List[dict]:
    """Return distinct uploaded documents with their IDs, filenames, and chunk counts."""
    data = collection.get(include=["metadatas"])
    docs = {}
    for m in data.get("metadatas", []):
        if m and "doc_id" in m:
            did = m["doc_id"]
            if did not in docs:
                docs[did] = {
                    "doc_id": did,
                    "filename": m.get("filename", f"Document ({did[:6]})"),
                    "chunks": 0
                }
            docs[did]["chunks"] += 1
    return list(docs.values())

def get_stats() -> dict:
    """Return vector store stats."""
    return {
        "total_chunks": collection.count(),
        "collection_name": collection.name
    }

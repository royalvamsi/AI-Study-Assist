import os
from typing import List, Optional, Tuple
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

def ingest_document(pdf_path: str, doc_id: str, filename: str = "document.pdf") -> Tuple[int, bool]:
    """
    Reads a PDF, chunks it, generates vector embeddings,
    and stores them in persistent ChromaDB with document metadata.
    Returns (chunks_count, used_ocr).
    """
    text, used_ocr = extract_text_with_ocr_fallback(pdf_path)
    if not text.strip():
        raise ValueError("Could not extract any text from this PDF, even with OCR. The document may be empty or unreadable.")
    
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

def retrieve(query: str, top_k: int = 4, doc_id: Optional[str] = None, rerank: bool = True) -> List[str]:
    """
    Retrieves the most semantically relevant text chunks for a student query.
    Optionally scopes retrieval to a specific document (doc_id).
    Optionally reranks with a cross-encoder for higher precision.
    """
    count = collection.count()
    if count == 0:
        return []
    
    where_filter = {"doc_id": doc_id} if (doc_id and doc_id != "all") else None

    # Over-fetch when reranking, then trim to top_k after scoring
    fetch_k = min(top_k * 3, count) if rerank else min(top_k, count)
    
    # If filtered to a specific document, safely clamp fetch_k to the document's chunk count
    if where_filter:
        matching = collection.get(where=where_filter, include=[])
        matching_count = len(matching.get("ids", []))
        if matching_count == 0:
            return []
        fetch_k = min(fetch_k, matching_count)

    embedder = get_embedder()
    query_embedding = [emb.tolist() for emb in embedder.embed([query])][0]
    
    query_kwargs = {
        "query_embeddings": [query_embedding],
        "n_results": fetch_k
    }
    if where_filter:
        query_kwargs["where"] = where_filter

    results = collection.query(**query_kwargs)
    
    if not (results and "documents" in results and results["documents"] and results["documents"][0]):
        return []
    
    chunks = results["documents"][0]
    
    if rerank and len(chunks) > 1:
        try:
            reranker = get_reranker()
            scores = list(reranker.rerank(query, chunks))
            scored_chunks = sorted(zip(scores, chunks), key=lambda x: x[0], reverse=True)
            chunks = [chunk for _, chunk in scored_chunks[:top_k]]
        except Exception:
            # Fallback to original order if reranker fails
            chunks = chunks[:top_k]
    else:
        chunks = chunks[:top_k]
    
    return chunks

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

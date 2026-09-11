import os
from typing import List
import chromadb
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader

CHROMA_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
os.makedirs(CHROMA_PATH, exist_ok=True)

# Persistent ChromaDB client and default collection
client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_or_create_collection("study_docs")

# Initialize embedding model (runs locally, zero rate limits)
print("Loading sentence-transformers embedding model (all-MiniLM-L6-v2)...")
embedder = SentenceTransformer("all-MiniLM-L6-v2")
print("Embedding model ready.")

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract raw text from an uploaded PDF file."""
    reader = PdfReader(pdf_path)
    full_text = []
    for idx, page in enumerate(reader.pages):
        text = page.extract_text()
        if text:
            full_text.append(text)
    return "\n".join(full_text)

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

def ingest_document(pdf_path: str, doc_id: str) -> int:
    """
    Reads a PDF, chunks it, generates vector embeddings,
    and stores them in persistent ChromaDB.
    """
    text = extract_text_from_pdf(pdf_path)
    if not text.strip():
        raise ValueError("No extractable text found in PDF. It might be scanned or empty.")
    
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("Could not create text chunks from document.")

    embeddings = embedder.encode(chunks, show_progress_bar=False).tolist()
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
    metadatas = [{"doc_id": doc_id, "chunk_index": i} for i in range(len(chunks))]
    
    collection.add(
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    return len(chunks)

def retrieve(query: str, top_k: int = 4) -> List[str]:
    """
    Retrieves the most semantically relevant text chunks for a student query.
    """
    if collection.count() == 0:
        return []
    
    # Cap top_k at existing documents count
    count = collection.count()
    actual_k = min(top_k, count)
    if actual_k <= 0:
        return []

    query_embedding = embedder.encode([query], show_progress_bar=False).tolist()
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=actual_k
    )
    
    if results and "documents" in results and results["documents"]:
        return results["documents"][0]
    return []

def get_stats() -> dict:
    """Return vector store stats."""
    return {
        "total_chunks": collection.count(),
        "collection_name": collection.name
    }

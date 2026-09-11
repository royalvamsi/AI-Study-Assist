import os
import shutil
import uuid
from typing import Optional
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag import ingest_document, retrieve, get_stats
from llm import ask_llm, get_groq_client
from agent import route_agent
from cache import get_cached_answer, set_cached_answer, clear_cache, cache_stats

app = FastAPI(
    title="AI Study Assistant API",
    description="RAG-powered document question answering and study tool router",
    version="1.0.0"
)

# Enable CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DOCUMENTS_DIR = os.path.join(os.path.dirname(__file__), "documents")
os.makedirs(DOCUMENTS_DIR, exist_ok=True)

class AgentRequest(BaseModel):
    action: str
    payload: str
    num_questions: Optional[int] = 3

@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "AI Study Assistant Backend",
        "endpoints": ["/upload", "/ask", "/agent", "/stats", "/health"]
    }

@app.get("/health")
async def health():
    stats = get_stats()
    has_groq = bool(os.getenv("GROQ_API_KEY", "").strip())
    return {
        "status": "healthy",
        "vector_store": stats,
        "groq_configured": has_groq
    }

@app.get("/stats")
async def stats():
    return get_stats()

@app.post("/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """Upload and process a study PDF into vector chunks."""
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    doc_id = str(uuid.uuid4())[:8]
    sanitized_filename = f"{doc_id}_{file.filename}"
    file_path = os.path.join(DOCUMENTS_DIR, sanitized_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        num_chunks = ingest_document(file_path, doc_id=doc_id)
        clear_cache()  # Invalidate cache when new documents are ingested
        return {
            "success": True,
            "filename": file.filename,
            "doc_id": doc_id,
            "chunks_ingested": num_chunks,
            "message": f"Successfully indexed {num_chunks} chunks from '{file.filename}'"
        }
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@app.post("/ask")
async def ask_question(question: str = Form(...), top_k: int = Form(4)):
    """Semantic retrieval and grounded LLM answer generation with caching."""
    q = question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    # Check cache first
    cached = get_cached_answer(q)
    if cached:
        return {**cached, "cached": True}
    
    try:
        chunks = retrieve(q, top_k=top_k)
        if not chunks:
            return {
                "answer": "No study documents have been uploaded yet, or no relevant content matches your query. Please upload a PDF first.",
                "sources": [],
                "chunks_found": 0,
                "cached": False
            }
        
        answer = ask_llm(q, chunks)
        result = {
            "question": q,
            "answer": answer,
            "sources": chunks[:top_k],
            "chunks_found": len(chunks)
        }
        set_cached_answer(q, result)
        return {**result, "cached": False}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@app.get("/cache-stats")
async def get_cache_stats():
    return cache_stats()

@app.post("/ask-stream")
async def ask_stream(question: str = Form(...)):
    """Streaming version of /ask — returns tokens as they are generated."""
    q = question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    chunks = retrieve(q)
    if not chunks:
        def empty_gen():
            yield "No study documents have been uploaded yet, or no relevant content matches your query."
        return StreamingResponse(empty_gen(), media_type="text/plain")
    
    context = "\n\n---\n\n".join(chunks)
    prompt = f"""You are an expert AI Study Assistant. Answer the question using ONLY the provided context.
If the answer is not in the context, say so. Be clear, concise, and educational.

Context:
{context}

Question: {q}

Answer:"""

    def generate():
        try:
            client = get_groq_client()
            stream = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {"role": "system", "content": "You are a precise, grounded educational study assistant."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                stream=True,
            )
            for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
        except Exception as e:
            yield f"\n\n[Error: {str(e)}]"
    
    return StreamingResponse(generate(), media_type="text/plain")

@app.post("/agent")
async def agent_endpoint(
    action: str = Form(...),
    payload: str = Form(...),
    num_questions: int = Form(3)
):
    """
    Tool-calling Agent endpoint.
    Actions supported: 'quiz', 'explain', 'summarize'
    """
    if not payload.strip():
        raise HTTPException(status_code=400, detail="Payload (topic or concept) cannot be empty.")
    
    try:
        result = route_agent(action=action, payload=payload, num_questions=num_questions)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

import os
import shutil
import uuid
import json
import time
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag import ingest_document, retrieve, retrieve_detailed, get_stats, get_documents, delete_document
from llm import ask_llm, get_groq_client, SYSTEM_PROMPT
from agent import route_agent
from cache import get_cached_answer, set_cached_answer, clear_cache, cache_stats
from guardrails import check_input_guardrails
from observability import record_query, get_metrics

app = FastAPI(
    title="AI Study Assistant API",
    description="RAG-powered document question answering and study tool router",
    version="1.0.0"
)

# Global tracker for most recently uploaded document ID
current_doc_id: Optional[str] = None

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

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".pptx", ".txt", ".md"}

class AgentRequest(BaseModel):
    action: str
    payload: str
    num_questions: Optional[int] = 3
    doc_id: Optional[str] = None
    difficulty: Optional[str] = "medium"
    timeframe: Optional[str] = "1 week"

@app.get("/")
async def root():
    return {
        "status": "online",
        "service": "AI Study Assistant Backend",
        "endpoints": ["/upload", "/ask", "/ask-stream", "/agent", "/stats", "/health", "/documents"]
    }

@app.get("/health")
async def health():
    stats = get_stats()
    has_groq = bool(os.getenv("GROQ_API_KEY", "").strip())
    return {
        "status": "healthy",
        "vector_store": stats,
        "groq_configured": has_groq,
        "current_doc_id": current_doc_id
    }

@app.get("/stats")
async def stats():
    return get_stats()

def resolve_target_doc_id(doc_id: Optional[str]) -> Optional[str]:
    """
    Resolves the target document ID.
    - 'all' or '' -> None (search all documents)
    - specific doc_id -> scopes retrieval to that document
    - None -> defaults to current_doc_id (or latest uploaded document if available)
    """
    global current_doc_id
    if doc_id == "all" or doc_id == "":
        return None
    if doc_id is not None:
        return doc_id
    if current_doc_id is None:
        docs = get_documents()
        if docs:
            current_doc_id = docs[-1]["doc_id"]
    return current_doc_id

@app.get("/documents")
async def list_documents():
    """Returns list of uploaded documents and the active default document ID."""
    global current_doc_id
    docs = get_documents()
    if not current_doc_id and docs:
        current_doc_id = docs[-1]["doc_id"]
    return {
        "documents": docs,
        "current_doc_id": current_doc_id
    }

@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a study document (.pdf, .docx, .pptx, .txt, .md) into vector chunks."""
    global current_doc_id
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    
    doc_id = str(uuid.uuid4())[:8]
    sanitized_filename = f"{doc_id}_{file.filename}"
    file_path = os.path.join(DOCUMENTS_DIR, sanitized_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        num_chunks, used_ocr = ingest_document(file_path, doc_id=doc_id, filename=file.filename)
        current_doc_id = doc_id
        clear_cache()  # Invalidate cache when new documents are ingested
        
        msg = f"Successfully indexed {num_chunks} chunks from '{file.filename}'"
        if used_ocr:
            msg += " (Indexed via OCR — scanned document detected)"

        return {
            "success": True,
            "filename": file.filename,
            "doc_id": doc_id,
            "chunks_ingested": num_chunks,
            "used_ocr": used_ocr,
            "message": msg
        }
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@app.post("/upload-batch")
async def upload_batch(files: List[UploadFile] = File(...)):
    """Upload and process multiple study documents (.pdf, .docx, .pptx, .txt, .md) concurrently."""
    global current_doc_id
    results = []
    total_chunks = 0

    for file in files:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            results.append({
                "filename": file.filename,
                "success": False,
                "error": f"Unsupported format '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            })
            continue

        doc_id = str(uuid.uuid4())[:8]
        sanitized_filename = f"{doc_id}_{file.filename}"
        file_path = os.path.join(DOCUMENTS_DIR, sanitized_filename)

        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            num_chunks, used_ocr = ingest_document(file_path, doc_id=doc_id, filename=file.filename)
            current_doc_id = doc_id
            total_chunks += num_chunks
            results.append({
                "filename": file.filename,
                "doc_id": doc_id,
                "success": True,
                "chunks_ingested": num_chunks,
                "used_ocr": used_ocr
            })
        except Exception as e:
            if os.path.exists(file_path):
                os.remove(file_path)
            results.append({
                "filename": file.filename,
                "success": False,
                "error": str(e)
            })

    clear_cache()
    return {
        "success": any(r.get("success") for r in results),
        "total_files": len(files),
        "total_chunks": total_chunks,
        "results": results,
        "current_doc_id": current_doc_id
    }

@app.delete("/documents/{doc_id}")
async def delete_doc(doc_id: str):
    """Delete an uploaded document and its vector chunks from the database."""
    global current_doc_id
    result = delete_document(doc_id)
    clear_cache()

    # Update current_doc_id if the deleted document was active
    if current_doc_id == doc_id:
        remaining = get_documents()
        current_doc_id = remaining[-1]["doc_id"] if remaining else None

    return {
        **result,
        "current_doc_id": current_doc_id
    }

@app.post("/ask")
async def ask_question(
    question: str = Form(...),
    top_k: int = Form(4),
    doc_id: Optional[str] = Form(None),
    history: Optional[str] = Form(None)
):
    """Semantic retrieval and grounded LLM answer generation with conversation memory, confidence score, document scoping, and telemetry."""
    t0 = time.perf_counter()
    q = question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    target_doc_id = resolve_target_doc_id(doc_id)
    
    # Input Guardrail Verification
    guard_result = check_input_guardrails(q)
    if not guard_result["safe"]:
        latency_ms = (time.perf_counter() - t0) * 1000
        record_query(endpoint="/ask", latency_ms=latency_ms, blocked=True, doc_id=target_doc_id)
        return {
            "question": q,
            "answer": guard_result["reason"],
            "blocked": True,
            "sources": [],
            "chunks_found": 0,
            "cached": False,
            "doc_id": target_doc_id,
            "confidence": "low",
            "confidence_score": 0.0
        }
    
    # Parse conversation history if provided
    parsed_history = []
    if history:
        try:
            parsed_history = json.loads(history)
            if not isinstance(parsed_history, list):
                parsed_history = []
        except Exception:
            parsed_history = []

    # Check cache first (only if no multi-turn history)
    if not parsed_history:
        cached = get_cached_answer(q, doc_id=target_doc_id)
        if cached:
            latency_ms = (time.perf_counter() - t0) * 1000
            record_query(endpoint="/ask", latency_ms=latency_ms, cache_hit=True, doc_id=target_doc_id)
            return {**cached, "cached": True}
    
    try:
        retrieval_data = retrieve_detailed(q, top_k=top_k, doc_id=target_doc_id)
        chunks = retrieval_data["chunks"]
        confidence = retrieval_data["confidence"]
        confidence_score = retrieval_data["score"]

        if not chunks:
            latency_ms = (time.perf_counter() - t0) * 1000
            record_query(endpoint="/ask", latency_ms=latency_ms, doc_id=target_doc_id)
            return {
                "answer": "No study documents found for this query within the selected scope. Please select 'All Documents' or upload relevant study notes.",
                "sources": [],
                "chunks_found": 0,
                "cached": False,
                "doc_id": target_doc_id,
                "confidence": "low",
                "confidence_score": 0.0
            }
        
        answer = ask_llm(q, chunks, history=parsed_history)
        result = {
            "question": q,
            "answer": answer,
            "sources": chunks[:top_k],
            "chunks_found": len(chunks),
            "doc_id": target_doc_id,
            "confidence": confidence,
            "confidence_score": confidence_score
        }
        if not parsed_history:
            set_cached_answer(q, result, doc_id=target_doc_id)
        
        latency_ms = (time.perf_counter() - t0) * 1000
        record_query(endpoint="/ask", latency_ms=latency_ms, doc_id=target_doc_id)
        return {**result, "cached": False}
    except Exception as e:
        latency_ms = (time.perf_counter() - t0) * 1000
        record_query(endpoint="/ask", latency_ms=latency_ms, doc_id=target_doc_id, status_code=500)
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@app.get("/cache-stats")
async def get_cache_stats():
    return cache_stats()

@app.get("/observability")
async def observability_endpoint():
    """Returns real-time system observability, latency metrics, and query telemetry."""
    return get_metrics()

@app.post("/ask-stream")
async def ask_stream(
    question: str = Form(...),
    doc_id: Optional[str] = Form(None),
    history: Optional[str] = Form(None)
):
    """Streaming version of /ask with conversation memory and document scoping."""
    t0 = time.perf_counter()
    q = question.strip()
    if not q:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    
    target_doc_id = resolve_target_doc_id(doc_id)

    # Input Guardrail Verification
    guard_result = check_input_guardrails(q)
    if not guard_result["safe"]:
        record_query(endpoint="/ask-stream", latency_ms=(time.perf_counter() - t0) * 1000, blocked=True, doc_id=target_doc_id)
        def blocked_gen():
            yield guard_result["reason"]
        return StreamingResponse(blocked_gen(), media_type="text/plain")

    chunks = retrieve(q, doc_id=target_doc_id)
    if not chunks:
        record_query(endpoint="/ask-stream", latency_ms=(time.perf_counter() - t0) * 1000, doc_id=target_doc_id)
        def empty_gen():
            yield "No study documents found for this query within the selected scope. Please upload a document or select 'All Documents'."
        return StreamingResponse(empty_gen(), media_type="text/plain")
    
    # Parse conversation history
    parsed_history = []
    if history:
        try:
            parsed_history = json.loads(history)
            if not isinstance(parsed_history, list):
                parsed_history = []
        except Exception:
            parsed_history = []

    context = "\n\n---\n\n".join(chunks)
    system_instruction = f"""{SYSTEM_PROMPT}

Answer the student's questions using ONLY the provided context from their uploaded study materials.
If the answer is not present or cannot be directly inferred from the context, state:
"I don't have enough information from your uploaded study documents to answer that."
Do NOT invent facts outside the context. Maintain helpful educational continuity.

Study Materials Context:
{context}"""

    messages = [{"role": "system", "content": system_instruction}]
    if parsed_history:
        for turn in parsed_history[-6:]:
            role = turn.get("role")
            content = turn.get("content", "").strip()
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({
        "role": "user",
        "content": f"Student Question: {q}\n\nAnswer grounded only in the study context:"
    })

    def generate():
        try:
            client = get_groq_client()
            stream = client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=messages,
                temperature=0.2,
                stream=True,
                timeout=30.0
            )
            for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
            record_query(endpoint="/ask-stream", latency_ms=(time.perf_counter() - t0) * 1000, doc_id=target_doc_id)
        except Exception as e:
            record_query(endpoint="/ask-stream", latency_ms=(time.perf_counter() - t0) * 1000, doc_id=target_doc_id, status_code=500)
            yield f"\n\n[Error: {str(e)}]"
    
    return StreamingResponse(generate(), media_type="text/plain")

@app.post("/agent")
async def agent_endpoint(
    action: str = Form(...),
    payload: str = Form(...),
    num_questions: int = Form(3),
    doc_id: Optional[str] = Form(None),
    difficulty: str = Form("medium"),
    timeframe: str = Form("1 week")
):
    """
    Tool-calling Agent endpoint with optional document scoping and telemetry.
    Actions supported: 'quiz', 'flashcards', 'study_plan', 'explain', 'summarize'
    """
    t0 = time.perf_counter()
    p = payload.strip()
    if not p:
        raise HTTPException(status_code=400, detail="Payload (topic or concept) cannot be empty.")
    
    target_doc_id = resolve_target_doc_id(doc_id)

    # Input Guardrail Verification
    guard_result = check_input_guardrails(p)
    if not guard_result["safe"]:
        record_query(endpoint="/agent", latency_ms=(time.perf_counter() - t0) * 1000, blocked=True, doc_id=target_doc_id)
        return {
            "error": guard_result["reason"],
            "blocked": True,
            "topic": p,
            "questions": []
        }

    try:
        result = route_agent(
            action=action, 
            payload=p, 
            num_questions=num_questions, 
            doc_id=target_doc_id,
            difficulty=difficulty,
            timeframe=timeframe
        )
        record_query(endpoint=f"/agent/{action}", latency_ms=(time.perf_counter() - t0) * 1000, doc_id=target_doc_id)
        return result
    except Exception as e:
        record_query(endpoint=f"/agent/{action}", latency_ms=(time.perf_counter() - t0) * 1000, doc_id=target_doc_id, status_code=500)
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

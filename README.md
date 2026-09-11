# AI Study Assistant 🎓

An end-to-end, RAG-powered study assistant built for students and educators. Upload lecture slides, textbooks, or revision notes as PDFs, ask questions to get strictly grounded answers with source citations, and automatically generate practice multiple-choice quizzes using a tool-calling AI agent.

---

## 🌟 Problem & Solution

- **The Problem**: Students struggle to parse and retain dense information spread across large PDF notes, lecture slides, and textbooks, often wasting hours scanning pages or relying on hallucinating LLMs.
- **The Solution**: A fast Retrieval-Augmented Generation (RAG) system with anti-hallucination guardrails:
  - Ingests and semantically chunks course documents.
  - Stores high-dimensional vector embeddings in a persistent local ChromaDB store.
  - Retrieves top matching passages for grounded answering with exact source text citations.
  - Implements an autonomous agent router for interactive quiz generation (structured JSON), simplified explanations, and high-yield summarization.

---

## 🏗️ Architecture

```
                       ┌──────────────────────┐
                       │  React (Vite) UI     │
                       │  - Document Ingestion│
                       │  - Grounded Q&A      │
                       │  - Practice Quizzer  │
                       └──────────┬───────────┘
                                  │ REST API
                                  ▼
                       ┌──────────────────────┐
                       │   FastAPI Backend    │
                       └─────┬──────────┬─────┘
                             │          │
           Semantic Vector   │          │ Tool Calling & Reasoning
                             ▼          ▼
 ┌───────────────────────────────┐   ┌───────────────────────────┐
 │       RAG Engine              │   │     Groq LLM Engine       │
 │ - PyPDF Extractor             │   │ - Llama 3.1 8B Instant    │
 │ - Overlapping Chunker         │   │ - Grounded Prompt Guard   │
 │ - Sentence-Transformers       │   │ - Structured JSON Schema  │
 │ - Persistent ChromaDB         │   │   (Multiple-Choice Quiz)  │
 └───────────────────────────────┘   └───────────────────────────┘
```

---

## 🚀 Tech Stack

| Layer | Technology | Details |
|---|---|---|
| **Frontend** | React 18 + Vite | Custom responsive dark glassmorphism design, Lucide icons, Axios |
| **Backend** | FastAPI & Uvicorn | High-performance asynchronous REST API with CORS support |
| **Embeddings** | `sentence-transformers` (`all-MiniLM-L6-v2`) | Local, offline-capable, 0 rate limits, 384-dim dense vectors |
| **Vector DB** | ChromaDB | Persistent local embedded vector store |
| **LLM Inference** | Groq (`llama-3.1-8b-instant`) | Ultra-fast token generation, grounded temperature, JSON outputs |
| **Document Processing**| `pypdf` | Document text extraction and sliding-window chunking |
| **Testing / Eval** | Custom Evaluation Harness | Keyword recall, retrieval accuracy, and JSON test reports |

---

## 📦 Project Structure

```
ai-study-assistant/
├── backend/
│   ├── main.py              # FastAPI endpoints (/upload, /ask, /agent, /stats)
│   ├── rag.py               # Document ingestion, sliding-window chunking, ChromaDB
│   ├── llm.py               # Groq client wrapper with anti-hallucination prompt
│   ├── agent.py             # Agent router (interactive quiz, explain, summarize)
│   ├── requirements.txt     # Python dependencies
│   └── documents/           # Uploaded PDF documents
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # React app with Q&A, Quiz mode, and Study Tools
│   │   ├── index.css        # Responsive dark UI & animations
│   │   └── main.jsx
│   └── package.json
├── evaluation/
│   ├── evaluate.py          # Automated RAG relevance and keyword match tester
│   └── create_sample_data.py# Biology revision study notes generator
├── .env.example             # Template for API keys
├── .gitignore               # Ignored environments and vector cache
└── README.md
```

---

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Node.js 18+ and npm
- Free Groq API Key ([console.groq.com](https://console.groq.com))

### 2. Backend Setup
```bash
cd backend
python -m venv venv

# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

Create `.env` in the project root:
```ini
GROQ_API_KEY=gsk_your_groq_api_key_here
```

Start the FastAPI server:
```bash
uvicorn main:app --reload --port 8000
```
*API docs available at: `http://localhost:8000/docs`*

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
*Open `http://localhost:5173` in your browser.*

---

## 🧪 Running the Automated Evaluation

To benchmark retrieval accuracy and grounded answer generation against sample study material:
```bash
# Ensure backend virtualenv is activated
python evaluation/evaluate.py
```
This runs automated queries, evaluates keyword match rates, and outputs a detailed `evaluation_report.json`.

---

## 💼 Resume Feature Highlights

> **AI Study Assistant – RAG & Agentic Document Intelligence**
> - Architected an end-to-end full-stack RAG application for PDF study materials utilizing FastAPI, ChromaDB, and React (Vite).
> - Implemented an ingestion pipeline featuring PDF text extraction, sliding-window chunking with token overlap, and dense vector embeddings with `fastembed` (ONNX).
> - Designed anti-hallucination prompt guardrails restricting answers strictly to retrieved context, displaying citation source chunks in real time.
> - Built an autonomous tool-calling router agent delivering structured JSON practice quizzes with immediate student scoring and educational explanations.
> - Engineered production-hardening features: cross-encoder reranking for improved retrieval relevance, in-memory response caching, streaming token-by-token responses, and a quantitative evaluation harness measuring retrieval hit rate, answer relevance, and latency.

---

## 🔮 Future Improvements

- **User Authentication & Per-User History**: Separate ChromaDB collections per user with session management and login flow.
- **Persistent Conversation Memory**: Store chat history across sessions for contextual follow-up questions.
- **Multimodal Support**: Process images, diagrams, and tables from PDFs using vision models.
- **Docker Deployment**: Containerized deployment with `docker-compose` for one-command setup.
- **Observability Stack**: Structured logging, OpenTelemetry tracing, and Prometheus metrics.
- **Advanced Chunking**: Semantic paragraph-aware splitting instead of fixed word windows.
- **MCP Integration**: Model Context Protocol server for tool-calling interoperability.


# AI Study Assistant 🎓⚡

[![Python Version](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB.svg?logo=react&logoColor=black)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-8.3-646CFF.svg?logo=vite&logoColor=white)](https://vitejs.dev/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-orange.svg?logo=google-cloud&logoColor=white)](https://www.trychroma.com/)
[![Groq LPU](https://img.shields.io/badge/Groq-Ultra--Fast_Inference-f55036.svg)](https://groq.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

An end-to-end, production-grade **Retrieval-Augmented Generation (RAG)** platform designed for university students, researchers, and educators. Transform dense textbooks, lecture presentations, research papers, and handwritten or scanned notes into interactive knowledge bases.

Ask natural language questions with **document-scoped retrieval**, receive **zero-hallucination answers** with highlighted source citations, generate **adaptive multiple-choice quizzes**, flip through **interactive flashcard decks**, build **chronological study roadmaps**, and monitor retrieval health with a **real-time telemetry and observability engine**.

---

## 📑 Table of Contents

- [Key Highlights & Architecture](#-key-highlights--architecture)
- [Comprehensive Feature Suite](#-comprehensive-feature-suite)
  - [1. Document Ingestion & Multimodal OCR](#1-document-ingestion--multimodal-ocr)
  - [2. Scoped RAG & Retrieval Confidence](#2-scoped-rag--retrieval-confidence)
  - [3. Autonomous Agentic Study Tools](#3-autonomous-agentic-study-tools)
  - [4. Multi-Layer Guardrails & Security](#4-multi-layer-guardrails--security)
  - [5. System Observability & Telemetry](#5-system-observability--telemetry)
  - [6. Evaluation Harness & LLM-as-a-Judge](#6-evaluation-harness--llm-as-a-judge)
- [Tech Stack](#-tech-stack)
- [Project Directory Structure](#-project-directory-structure)
- [Getting Started](#-getting-started)
  - [Prerequisites](#prerequisites)
  - [Backend Setup](#backend-setup)
  - [Frontend Setup](#frontend-setup)
- [API Reference](#-api-reference)
- [Evaluation & Benchmarking](#-evaluation--benchmarking)
- [Contributing & License](#-license)

---

## 🌟 Key Highlights & Architecture

```
                                  ┌─────────────────────────────────────────┐
                                  │           React 19 (Vite) UI            │
                                  │  - Dark / Light Glassmorphism           │
                                  │  - Multi-file Drag & Drop               │
                                  │  - Interactive Flashcards & Roadmap     │
                                  │  - Real-Time Observability Modal        │
                                  └────────────────────┬────────────────────┘
                                                       │ REST & Streaming SSE
                                                       ▼
                                  ┌─────────────────────────────────────────┐
                                  │             FastAPI Backend             │
                                  │  - Input & Output Guardrails Validator  │
                                  │  - In-Memory LRU Query Cache            │
                                  │  - Observability Telemetry Tracker      │
                                  │  - Multi-Agent Orchestration Router     │
                                  └──────────┬───────────────────┬──────────┘
                                             │                   │
                  Document Ingestion & RAG   │                   │ Reasoning & Generation
                                             ▼                   ▼
┌──────────────────────────────────────────────────┐   ┌─────────────────────────────────────────┐
│              RAG & Multimodal Pipeline           │   │         Groq LPU Inference Engine       │
│  - Multi-Format Parser (.pdf, .docx, .pptx, .txt)│   │  - High-Speed LLM Inference             │
│  - OCR Fallback (PyTesseract + Poppler for scans)│   │  - Anti-Hallucination Grounded Prompt   │
│  - Sentence-Transformers (all-MiniLM-L6-v2)     │   │  - Strict JSON Structured Output        │
│  - Scoped Persistent ChromaDB Collections        │   │  - Cross-Encoder Re-ranking Engine      │
└──────────────────────────────────────────────────┘   └─────────────────────────────────────────┘
```

---

## 🚀 Comprehensive Feature Suite

### 1. Document Ingestion & Multimodal OCR
- **Multi-Format Support**: Ingest `.pdf`, `.docx` (Word), `.pptx` (PowerPoint presentations), `.txt`, and `.md` notes seamlessly.
- **Multimodal OCR Fallback**: Automatically activates Tesseract OCR (`pytesseract` + `pdf2image`) when PDF documents lack extractable text streams (scanned lecture handouts, photographed printouts, image-only slides).
- **Batch Processing**: Drag and drop or multi-select dozens of study documents simultaneously with file-size accounting and progress indicators.
- **Document Management**: Scope queries to a specific uploaded document or search globally across all uploaded materials; easily delete individual documents and purge their vector embeddings on demand.

### 2. Scoped RAG & Retrieval Confidence
- **Sliding-Window Chunking**: Splits dense technical documents into semantically coherent passages with 10% overlap to preserve cross-boundary context.
- **Dense Vector Embeddings**: Utilizes local `sentence-transformers` (`all-MiniLM-L6-v2`) generating 384-dimensional dense vectors with zero API rate limits.
- **Retrieval Confidence Indicator**: Real-time badge computing cosine distance metrics (`High`, `Medium`, `Low`) and similarity percentages so students immediately know how strongly their answer is grounded.
- **Citation Term Highlighting**: Automatically identifies and highlights exact matching query keywords inside the retrieved source chunks.
- **Conversational Memory**: Multi-turn chat context preservation allows intuitive follow-up questions (e.g., *"What about step 3?"* or *"Can you give an example of that?"*).

### 3. Autonomous Agentic Study Tools
- **Adaptive Practice Quizzer**: Generates structured multiple-choice quizzes with options, explanations, and selectable difficulty tiers (`easy`, `medium`, `hard`). Includes instant scoring and collapsible rationale cards.
- **Interactive Flashcard Decks**: Flip-to-reveal active recall flashcards with keyboard and click navigation for terms, definitions, and topic tags.
- **Chronological Study Roadmaps**: Produces phased, day-by-day revision milestones tailored to custom study timeframes (e.g., 2 days, 1 week, 1 month).
- **Deep Explanations & Summaries**: Beginner-friendly breakdowns with relatable analogies, plus bulleted high-yield review takeaways.
- **One-Click Study Deck Exports**: Export generated notes, study plans, flashcards, and quizzes to clean Markdown (`.md`) or CSV spreadsheets.

### 4. Multi-Layer Guardrails & Security
- **Input Guardrails**:
  - Prompt injection detection against jailbreaks, system instruction overrides, and roleplay hijacking.
  - Length bounding and sanitization on incoming student queries.
- **Output Guardrails**:
  - Automated inspection of generated answers to prevent accidental leakage of system prompts or meta-instructions.
  - Content boundary enforcement ensuring responses remain strictly educational and grounded.
- **Resilient Fallback Handling**: Enforces 30-second API timeouts and auto-recovers from external rate limits with student-friendly guidance.
- **Clean Table Formatting**: Eliminates raw `<br>` HTML artifacts inside generated Markdown tables using strict prompt directives and `rehype-raw` parsing.

### 5. System Observability & Telemetry
- **Live Observability Dashboard**: In-app modal displaying real-time operational statistics:
  - System uptime and total queries processed.
  - In-memory cache hit counts and cache hit rates.
  - Average and p95 retrieval/inference latency percentiles.
  - Breakdown of queries by document scope.
  - Chronological request event stream with status tags and latency metrics.

### 6. Evaluation Harness & LLM-as-a-Judge
- **16-Case Multi-Domain Benchmark**: Standardized benchmark testing queries across Biology, Intellectual Property Law, and Computer Science algorithms.
- **Quantitative Metrics Suite**:
  - Vector retrieval hit rate and confidence distribution.
  - Ground-truth keyword recall scoring.
  - 3-Dimensional LLM-as-a-Judge evaluation:
    - **Factual Grounding (1–5)**: Evaluates adherence to retrieved context without hallucinations.
    - **Completeness (1–5)**: Evaluates whether all parts of the question were answered.
    - **Clarity & Pedagogy (1–5)**: Evaluates explanation clarity and instructional value.
- **Persistent History Logging**: Automatically appends run metrics to `evaluation/benchmark_history.jsonl` to track performance regressions over time.

---

## 🛠️ Tech Stack

| Domain | Technology | Description |
| :--- | :--- | :--- |
| **Frontend Framework** | React 19 + Vite 8 | Ultra-fast client build, HMR, modular component architecture |
| **Styling & Theme** | Vanilla CSS (Dark/Light) | Glassmorphism, CSS variables, responsive mobile/desktop design |
| **Icons & UI** | Lucide React | Clean, modern feather icon set |
| **Markdown & Tables** | ReactMarkdown + remark-gfm + rehype-raw | Renders tables, bold tags, bullet points, and raw HTML breaks |
| **Backend API** | FastAPI + Uvicorn | Asynchronous Python REST framework with streaming SSE support |
| **Vector Database** | ChromaDB | Persistent local embedded vector database |
| **Embeddings** | Sentence-Transformers | Local `all-MiniLM-L6-v2` dense vector model (384-dimensional) |
| **LLM Inference** | Groq LPU | High-throughput cloud inference engine |
| **Document Parsers** | PyPDF, python-docx, python-pptx | Extraction across PDFs, Word documents, and slide presentations |
| **OCR Fallback** | PyTesseract & pdf2image | Optical Character Recognition for scanned images and handouts |
| **Caching** | In-Memory LRU Cache | Sub-millisecond response for repeated student queries |

---

## 📁 Project Directory Structure

```
AI-Study-Assist/
├── backend/
│   ├── main.py                  # FastAPI endpoints (/ask, /ask-stream, /agent, /documents, /observability)
│   ├── rag.py                   # Ingestion, multi-format parsing, OCR fallback, ChromaDB vector store
│   ├── agent.py                 # Multi-tool agent (quiz, flashcards, study_plan, explain, summarize)
│   ├── llm.py                   # Groq client wrapper, grounded system prompt, error handling
│   ├── guardrails.py            # Input injection checks and output content verification
│   ├── cache.py                 # LRU caching engine for query responses
│   ├── observability.py         # Telemetry tracker (latency percentiles, cache rates, event logs)
│   ├── requirements.txt         # Backend Python dependencies
│   └── documents/               # Storage directory for ingested study documents
├── frontend/
│   ├── src/
│   │   ├── App.jsx              # Main React application (Tabs, Document Manager, Telemetry modal)
│   │   ├── index.css            # Dark/light theme tokens, glassmorphism, responsive styles
│   │   └── main.jsx             # React DOM entry point
│   ├── package.json             # Frontend dependencies (React 19, Lucide, ReactMarkdown, rehype-raw)
│   └── vite.config.js           # Vite development and build configuration
├── evaluation/
│   ├── evaluate.py              # 16-case benchmark runner with LLM-as-a-judge scoring
│   ├── create_sample_data.py    # Generates realistic sample academic study materials
│   └── benchmark_history.jsonl  # Historical evaluation run metrics
├── .env.example                 # Environment configuration template
├── .gitignore                   # Excluded environments, build artifacts, and local vector stores
└── README.md                    # Project documentation
```

---

## ⚡ Getting Started

### Prerequisites
- **Python 3.10+** (Python 3.11 or 3.12 recommended)
- **Node.js 18+** and **npm**
- **Groq API Key**: Obtain a free API key at [console.groq.com](https://console.groq.com)
- *(Optional for OCR)*: **Tesseract-OCR** & **Poppler** if ingesting scanned image-only PDFs.

---

### Backend Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/royalvamsi/AI-Study-Assist.git
   cd AI-Study-Assist
   ```

2. **Set up a Python virtual environment**:
   ```bash
   cd backend
   python -m venv venv

   # On Windows (PowerShell):
   venv\Scripts\Activate.ps1
   # On Linux / macOS:
   source venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Create a `.env` file in the project root:
   ```env
   GROQ_API_KEY=gsk_your_groq_api_key_here
   ```

5. **Start the FastAPI backend server**:
   ```bash
   python -m uvicorn main:app --reload --port 8000
   ```
   *Swagger interactive documentation available at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)*

---

### Frontend Setup

1. **Open a new terminal window** and navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. **Install Node dependencies**:
   ```bash
   npm install
   ```

3. **Launch the development server**:
   ```bash
   npm run dev
   ```

4. **Access the application**:
   Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 📡 API Reference

### Document Operations
- `POST /upload`: Upload a single document (`.pdf`, `.docx`, `.pptx`, `.txt`, `.md`).
- `POST /upload-batch`: Upload multiple documents simultaneously.
- `GET /documents`: Retrieve all indexed documents, their IDs, and chunk counts.
- `DELETE /documents/{doc_id}`: Remove a document and purge all associated vector embeddings.

### RAG & Querying
- `POST /ask`: Synchronous grounded question-answering with conversation memory and confidence scoring.
- `POST /ask-stream`: Server-Sent Events (SSE) streaming answer delivery.
- `GET /stats`: Retrieve vector database chunk index metrics.

### Agent Tools
- `POST /agent`: Execute specialized study actions:
  - `action="quiz"`: Generates multiple-choice quiz JSON with parameterizable difficulty (`easy`, `medium`, `hard`).
  - `action="flashcards"`: Generates prompt/answer flashcard decks.
  - `action="study_plan"`: Generates day-by-day revision roadmap.
  - `action="explain"`: Generates beginner-friendly concept explanations.
  - `action="summarize"`: Generates high-yield study summaries.

### Observability
- `GET /observability`: Live latency percentiles, uptime, query counts, and event logs.

---

## 📊 Evaluation & Benchmarking

Run the automated 16-case benchmark to test retrieval accuracy, keyword recall, and LLM-as-a-judge scores:

```bash
# From the project root with backend venv activated:
python evaluation/evaluate.py
```

Sample Benchmark Output:
```text
======================================================================
EVALUATION HARNESS BENCHMARK SUMMARY
======================================================================
Total Test Cases:            16
Retrieval Hit Rate:          100%
Avg Keyword Recall:          84%
Avg LLM Judge Score:         4.65 / 5.0
Avg Query Latency:           1.42s
======================================================================
Detailed run results saved to: evaluation/evaluation_results.json
Appended run metrics to: evaluation/benchmark_history.jsonl
```

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.

---

**Built with ❤️ by [royalvamsi](https://github.com/royalvamsi)**

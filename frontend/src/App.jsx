import React, { useState, useEffect, useRef } from "react";
import axios from "axios";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { 
  BookOpen, 
  UploadCloud, 
  HelpCircle, 
  Award, 
  Sparkles, 
  FileText, 
  CheckCircle2, 
  AlertCircle,
  RefreshCw,
  Search,
  Check,
  X,
  Filter,
  Globe,
  Sun,
  Moon,
  Inbox,
  Copy,
  Trash2,
  ChevronDown,
  ChevronUp,
  Files,
  Download,
  RotateCw,
  Layers,
  Clock,
  MessageSquare,
  Activity
} from "lucide-react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState("qa"); // 'qa', 'quiz', 'flashcards', 'tools'
  const [files, setFiles] = useState([]);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [showDocManager, setShowDocManager] = useState(true);
  const [deletingDocId, setDeletingDocId] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null); // { success: bool, message: str, chunks: int }
  const [uploading, setUploading] = useState(false);
  const [dbStats, setDbStats] = useState({ total_chunks: 0 });

  // Telemetry & Observability State
  const [showTelemetryModal, setShowTelemetryModal] = useState(false);
  const [telemetryData, setTelemetryData] = useState(null);
  const [telemetryLoading, setTelemetryLoading] = useState(false);

  // Theme State
  const [theme, setTheme] = useState(() => localStorage.getItem("theme") || "dark");

  // Toast Notifications
  const [toasts, setToasts] = useState([]);

  // Auto-scroll ref
  const answerRef = useRef(null);

  // Document Scoping State
  const [documents, setDocuments] = useState([]);
  const [selectedDocId, setSelectedDocId] = useState("all");

  // Q&A State
  const [question, setQuestion] = useState("");
  const [qaLoading, setQaLoading] = useState(false);
  const [qaResult, setQaResult] = useState(null);
  const [chatHistory, setChatHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);

  // Quiz State
  const [quizTopic, setQuizTopic] = useState("");
  const [numQuestions, setNumQuestions] = useState(3);
  const [quizDifficulty, setQuizDifficulty] = useState("medium");
  const [quizLoading, setQuizLoading] = useState(false);
  const [quizData, setQuizData] = useState(null);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);

  // Flashcards State
  const [flashcardsTopic, setFlashcardsTopic] = useState("");
  const [flashcardsData, setFlashcardsData] = useState(null);
  const [flashcardsLoading, setFlashcardsLoading] = useState(false);
  const [currentCardIdx, setCurrentCardIdx] = useState(0);
  const [isCardFlipped, setIsCardFlipped] = useState(false);

  // Tools State (Explain / Summarize / Study Plan)
  const [toolAction, setToolAction] = useState("explain");
  const [toolTopic, setToolTopic] = useState("");
  const [studyTimeframe, setStudyTimeframe] = useState("1 week");
  const [toolLoading, setToolLoading] = useState(false);
  const [toolResult, setToolResult] = useState(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
  }, [theme]);

  const showToast = (message, type = "info", duration = 3500) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, duration);
  };

  const removeToast = (id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  const highlightMatchedTerms = (text, query) => {
    if (!text || !query) return text;
    const stopWords = new Set(["what", "when", "where", "which", "who", "whom", "this", "that", "from", "with", "have", "more", "does", "explain", "about", "your", "their", "there", "they", "some", "tell", "show", "give"]);
    const terms = query
      .toLowerCase()
      .split(/\s+/)
      .map((w) => w.replace(/[^a-z0-9]/g, ""))
      .filter((w) => w.length > 2 && !stopWords.has(w));
    if (terms.length === 0) return text;

    const regex = new RegExp(`(${terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
    const parts = text.split(regex);
    return parts.map((part, i) =>
      terms.some((t) => t.toLowerCase() === part.toLowerCase()) ? (
        <mark key={i} className="match-highlight">{part}</mark>
      ) : (
        part
      )
    );
  };

  useEffect(() => {
    fetchStats();
    fetchDocuments();
  }, []);

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${API_BASE}/stats`);
      setDbStats(res.data);
    } catch (err) {
      console.warn("Backend not yet connected:", err.message);
    }
  };

  const fetchDocuments = async () => {
    try {
      const res = await axios.get(`${API_BASE}/documents`);
      const docs = res.data.documents || [];
      setDocuments(docs);
    } catch (err) {
      console.warn("Could not fetch documents:", err.message);
    }
  };

  const fetchTelemetry = async () => {
    setTelemetryLoading(true);
    try {
      const res = await axios.get(`${API_BASE}/observability`);
      setTelemetryData(res.data);
    } catch (err) {
      console.warn("Could not fetch telemetry:", err.message);
    } finally {
      setTelemetryLoading(false);
    }
  };

  const getFileFormatBadge = (filename = "") => {
    const ext = filename.split(".").pop()?.toLowerCase();
    if (ext === "pdf") return { label: "PDF", color: "#f87171", bg: "rgba(239, 68, 68, 0.15)" };
    if (ext === "docx" || ext === "doc") return { label: "DOCX", color: "#60a5fa", bg: "rgba(59, 130, 246, 0.15)" };
    if (ext === "pptx" || ext === "ppt") return { label: "PPTX", color: "#fb923c", bg: "rgba(249, 115, 22, 0.15)" };
    if (ext === "txt") return { label: "TXT", color: "#34d399", bg: "rgba(16, 185, 129, 0.15)" };
    if (ext === "md") return { label: "MD", color: "#a78bfa", bg: "rgba(168, 85, 247, 0.15)" };
    return { label: ext?.toUpperCase() || "DOC", color: "#94a3b8", bg: "rgba(148, 163, 184, 0.15)" };
  };

  const handleFileUpload = async () => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setUploadProgress(15);
    setUploadStatus(null);

    try {
      if (files.length === 1) {
        const formData = new FormData();
        formData.append("file", files[0]);
        const res = await axios.post(`${API_BASE}/upload`, formData, {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (progressEvent) => {
            const percent = Math.round((progressEvent.loaded * 90) / (progressEvent.total || 1));
            setUploadProgress(percent);
          }
        });
        setUploadStatus({
          success: true,
          message: res.data.message || `Processed ${res.data.chunks_ingested} chunks!`,
          chunks: res.data.chunks_ingested,
          used_ocr: res.data.used_ocr
        });
        showToast(res.data.message || "Document indexed successfully!", "success");
        if (res.data.doc_id) {
          setSelectedDocId(res.data.doc_id);
        }
      } else {
        const formData = new FormData();
        files.forEach((f) => formData.append("files", f));
        const res = await axios.post(`${API_BASE}/upload-batch`, formData, {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress: (progressEvent) => {
            const percent = Math.round((progressEvent.loaded * 90) / (progressEvent.total || 1));
            setUploadProgress(percent);
          }
        });
        const succeeded = res.data.results?.filter((r) => r.success).length || 0;
        setUploadStatus({
          success: res.data.success,
          message: `Processed ${succeeded}/${files.length} documents (${res.data.total_chunks} total chunks)!`,
          chunks: res.data.total_chunks
        });
        showToast(`Batch upload: ${succeeded}/${files.length} documents indexed (${res.data.total_chunks} chunks)`, res.data.success ? "success" : "error");
        if (res.data.current_doc_id) {
          setSelectedDocId(res.data.current_doc_id);
        }
      }
      setUploadProgress(100);
      setFiles([]);
      await fetchStats();
      await fetchDocuments();
    } catch (err) {
      const errorMsg = err.response?.data?.detail || "Upload failed. Make sure backend is running.";
      setUploadStatus({
        success: false,
        message: errorMsg
      });
      showToast(errorMsg, "error");
    } finally {
      setUploading(false);
      setTimeout(() => setUploadProgress(0), 1200);
    }
  };

  const handleDeleteDocument = async (docId, filename) => {
    if (!window.confirm(`Delete "${filename}" and all its indexed chunks?`)) {
      return;
    }
    setDeletingDocId(docId);
    try {
      const res = await axios.delete(`${API_BASE}/documents/${docId}`);
      showToast(`Deleted "${filename}" (${res.data.chunks_deleted} chunks removed)`, "info");
      if (selectedDocId === docId) {
        setSelectedDocId(res.data.current_doc_id || "all");
      }
      await fetchStats();
      await fetchDocuments();
    } catch (err) {
      const errorMsg = err.response?.data?.detail || "Failed to delete document.";
      showToast(errorMsg, "error");
    } finally {
      setDeletingDocId(null);
    }
  };

  const handleAsk = async (e) => {
    e?.preventDefault();
    if (!question.trim()) return;
    const currentQ = question.trim();
    setQaLoading(true);
    const currentScope = selectedDocId;
    setQaResult({ answer: "", sources: [], scopeDoc: currentScope, confidence: "high", confidence_score: 0.85 });

    // Smooth scroll down to answer area
    setTimeout(() => {
      answerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);

    try {
      // Stream the answer token by token with scoped doc_id and conversation history
      const formData = new FormData();
      formData.append("question", currentQ);
      formData.append("doc_id", currentScope);
      if (chatHistory.length > 0) {
        formData.append("history", JSON.stringify(chatHistory.slice(-6)));
      }

      const response = await fetch(`${API_BASE}/ask-stream`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Server error: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullAnswer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const text = decoder.decode(value, { stream: true });
        fullAnswer += text;
        setQaResult((prev) => ({ ...prev, answer: fullAnswer, scopeDoc: currentScope }));
      }

      // Fetch sources and confidence metrics via sync endpoint
      let confidence = "high";
      let confidenceScore = 0.85;
      try {
        const srcForm = new FormData();
        srcForm.append("question", currentQ);
        srcForm.append("doc_id", currentScope);
        if (chatHistory.length > 0) {
          srcForm.append("history", JSON.stringify(chatHistory.slice(-6)));
        }
        const srcRes = await axios.post(`${API_BASE}/ask`, srcForm);
        confidence = srcRes.data.confidence || "high";
        confidenceScore = srcRes.data.confidence_score !== undefined ? srcRes.data.confidence_score : 0.85;

        setQaResult((prev) => ({
          ...prev,
          sources: srcRes.data.sources || [],
          cached: srcRes.data.cached,
          scopeDoc: currentScope,
          confidence,
          confidence_score: confidenceScore
        }));
      } catch {
        // Fallback gracefully
      }

      // Save to conversation history
      setChatHistory((prev) => [
        ...prev,
        { role: "user", content: currentQ },
        { role: "assistant", content: fullAnswer, confidence, confidence_score: confidenceScore }
      ]);
    } catch (err) {
      const errText = "Failed to connect to assistant: " + err.message;
      setQaResult({
        answer: errText,
        sources: [],
        scopeDoc: currentScope,
        confidence: "low",
        confidence_score: 0.0
      });
      showToast(errText, "error");
    } finally {
      setQaLoading(false);
    }
  };

  const handleGenerateQuiz = async () => {
    if (!quizTopic.trim()) return;
    setQuizLoading(true);
    setQuizData(null);
    setSelectedAnswers({});
    setQuizSubmitted(false);

    try {
      const formData = new FormData();
      formData.append("action", "quiz");
      formData.append("payload", quizTopic);
      formData.append("num_questions", numQuestions);
      formData.append("doc_id", selectedDocId);
      formData.append("difficulty", quizDifficulty);

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setQuizData(res.data);
      if (res.data?.error) {
        showToast(res.data.error, "error");
      } else {
        showToast(`Quiz generated (${quizDifficulty.toUpperCase()}) with ${res.data?.questions?.length || numQuestions} questions!`, "success");
      }
    } catch (err) {
      const errText = "Failed to generate quiz: " + (err.response?.data?.detail || err.message);
      setQuizData({
        error: errText,
        questions: []
      });
      showToast(errText, "error");
    } finally {
      setQuizLoading(false);
    }
  };

  const handleGenerateFlashcards = async () => {
    if (!flashcardsTopic.trim()) return;
    setFlashcardsLoading(true);
    setFlashcardsData(null);
    setCurrentCardIdx(0);
    setIsCardFlipped(false);

    try {
      const formData = new FormData();
      formData.append("action", "flashcards");
      formData.append("payload", flashcardsTopic);
      formData.append("num_questions", 5);
      formData.append("doc_id", selectedDocId);

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setFlashcardsData(res.data);
      if (res.data?.error) {
        showToast(res.data.error, "error");
      } else {
        const count = res.data?.flashcards?.length || 5;
        showToast(`Created ${count} interactive flashcards for "${flashcardsTopic}"!`, "success");
      }
    } catch (err) {
      const errText = "Failed to create flashcards: " + (err.response?.data?.detail || err.message);
      setFlashcardsData({ error: errText, flashcards: [] });
      showToast(errText, "error");
    } finally {
      setFlashcardsLoading(false);
    }
  };

  const handleSelectOption = (qId, option) => {
    if (quizSubmitted) return;
    setSelectedAnswers(prev => ({ ...prev, [qId]: option }));
  };

  const calculateQuizScore = () => {
    if (!quizData?.questions) return 0;
    let correct = 0;
    quizData.questions.forEach(q => {
      if (selectedAnswers[q.id] === q.answer) correct++;
    });
    return correct;
  };

  const handleExecuteTool = async () => {
    if (!toolTopic.trim()) return;
    setToolLoading(true);
    setToolResult(null);

    try {
      const formData = new FormData();
      formData.append("action", toolAction);
      formData.append("payload", toolTopic);
      formData.append("doc_id", selectedDocId);
      formData.append("timeframe", studyTimeframe);

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setToolResult(res.data);
      if (res.data?.error) {
        showToast(res.data.error, "error");
      } else {
        const actionName = toolAction === "explain" ? "Explanation" : toolAction === "study_plan" ? "Study Plan" : "Summary";
        showToast(`${actionName} generated successfully!`, "success");
      }
    } catch (err) {
      const errText = "Tool error: " + (err.response?.data?.detail || err.message);
      setToolResult({
        error: errText
      });
      showToast(errText, "error");
    } finally {
      setToolLoading(false);
    }
  };

  const exportQuizCSV = () => {
    if (!quizData?.questions || quizData.questions.length === 0) return;
    const header = "ID,Question,Option A,Option B,Option C,Option D,Correct Answer,Explanation\n";
    const rows = quizData.questions.map((q, idx) => {
      const opts = q.options || [];
      const escape = (t = "") => `"${String(t).replace(/"/g, '""')}"`;
      return [
        q.id || idx + 1,
        escape(q.question),
        escape(opts[0] || ""),
        escape(opts[1] || ""),
        escape(opts[2] || ""),
        escape(opts[3] || ""),
        escape(q.answer),
        escape(q.explanation || "")
      ].join(",");
    }).join("\n");

    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `quiz_${quizTopic.replace(/[^a-z0-9]/gi, "_") || "deck"}.csv`;
    link.click();
    URL.revokeObjectURL(url);
    showToast("Quiz exported as CSV!", "info");
  };

  const exportFlashcardsCSV = () => {
    if (!flashcardsData?.flashcards || flashcardsData.flashcards.length === 0) return;
    const header = "Front,Back,Concept\n";
    const rows = flashcardsData.flashcards.map((c) => {
      const escape = (t = "") => `"${String(t).replace(/"/g, '""')}"`;
      return [escape(c.front), escape(c.back), escape(c.concept || "")].join(",");
    }).join("\n");

    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `flashcards_${flashcardsTopic.replace(/[^a-z0-9]/gi, "_") || "deck"}.csv`;
    link.click();
    URL.revokeObjectURL(url);
    showToast("Flashcards exported as CSV!", "info");
  };

  const exportMarkdown = (filename, content) => {
    if (!content) return;
    const blob = new Blob([content], { type: "text/markdown;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `${filename}.md`;
    link.click();
    URL.revokeObjectURL(url);
    showToast("Notes exported as Markdown!", "info");
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <div className="brand">
          <div className="brand-icon">
            <BookOpen size={24} color="#fff" />
          </div>
          <div>
            <h1 className="brand-title">AI Study Assistant</h1>
            <p className="brand-subtitle">Grounded RAG & Tool-Calling Agent for Study Notes</p>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <button 
            className="secondary-btn"
            style={{ padding: "6px 11px", fontSize: "12px", display: "flex", alignItems: "center", gap: 6 }}
            onClick={() => { setShowTelemetryModal(true); fetchTelemetry(); }}
            title="System Observability & Latency Metrics"
          >
            <Activity size={14} color="#10b981" />
            <span>Metrics</span>
          </button>
          <button 
            className="theme-toggle-btn"
            onClick={() => setTheme((t) => (t === "dark" ? "light" : "dark"))}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <div className="status-badge">
            <div className="status-dot"></div>
            <span>{dbStats.total_chunks} Chunks Indexed</span>
          </div>
        </div>
      </header>

      {/* Upload Box */}
      <div className="glass-card">
        <div className="card-header">
          <div className="card-title">
            <UploadCloud size={18} color="#818cf8" />
            <span>Document Ingestion (PDF, Word, Slides, Text)</span>
          </div>
          {files.length > 0 && (
            <span style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
              {files.length} {files.length === 1 ? "file" : "files"} selected (
              {(files.reduce((acc, f) => acc + f.size, 0) / 1024).toFixed(1)} KB)
            </span>
          )}
        </div>

        <div 
          className="upload-dropzone" 
          onClick={() => document.getElementById("file-input").click()}
          onDragOver={(e) => { e.preventDefault(); e.stopPropagation(); }}
          onDrop={(e) => {
            e.preventDefault();
            e.stopPropagation();
            if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
              setFiles(Array.from(e.dataTransfer.files));
            }
          }}
        >
          <input
            id="file-input"
            type="file"
            multiple
            accept=".pdf,.docx,.pptx,.txt,.md"
            style={{ display: "none" }}
            onChange={(e) => {
              if (e.target.files && e.target.files.length > 0) {
                setFiles(Array.from(e.target.files));
              }
            }}
          />
          <Files size={36} className="upload-icon" />
          <p style={{ fontWeight: 500, marginBottom: 4 }}>
            {files.length === 0
              ? "Click or drag files here to index (.pdf, .docx, .pptx, .txt, .md)"
              : `${files.length} document${files.length > 1 ? "s" : ""} selected ready for ingestion`}
          </p>
          <p style={{ fontSize: "12px", color: "var(--text-muted)" }}>
            Select multiple files at once. Auto-extracted, chunked, and stored in vector DB.
          </p>

          {files.length > 0 && (
            <div className="selected-files-summary" onClick={(e) => e.stopPropagation()}>
              {files.map((f, i) => {
                const badge = getFileFormatBadge(f.name);
                return (
                  <span key={i} className="file-pill">
                    <span style={{ color: badge.color, fontWeight: 700, fontSize: "10px" }}>{badge.label}</span>
                    <span>{f.name}</span>
                    <button 
                      type="button"
                      style={{ background: "transparent", border: "none", color: "var(--text-muted)", cursor: "pointer", display: "flex" }}
                      onClick={() => setFiles((prev) => prev.filter((_, idx) => idx !== i))}
                      title="Remove file"
                    >
                      <X size={13} />
                    </button>
                  </span>
                );
              })}
            </div>
          )}
        </div>

        {uploading && (
          <div className="upload-progress-container">
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: "12px", marginBottom: "5px", color: "var(--text-secondary)" }}>
              <span>Parsing, chunking, and embedding documents...</span>
              <span>{uploadProgress}%</span>
            </div>
            <div className="upload-progress-bar">
              <div className="upload-progress-fill" style={{ width: `${uploadProgress}%` }}></div>
            </div>
          </div>
        )}

        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 16 }}>
          <div style={{ fontSize: "12px", color: "var(--text-muted)" }}>
            Supported formats: PDF (with OCR), DOCX, PPTX, TXT, MD
          </div>
          <button 
            className="primary-btn" 
            onClick={handleFileUpload} 
            disabled={files.length === 0 || uploading}
          >
            {uploading ? (
              <>
                <span className="spinner"></span>
                <span>Indexing {files.length} Document{files.length > 1 ? "s" : ""}...</span>
              </>
            ) : (
              <>
                <UploadCloud size={16} />
                <span>Ingest {files.length > 0 ? `${files.length} Document${files.length > 1 ? "s" : ""}` : "Documents"}</span>
              </>
            )}
          </button>
        </div>

        {uploadStatus && (
          <div className="file-info-badge" style={{ borderColor: uploadStatus.success ? "rgba(16, 185, 129, 0.4)" : "rgba(239, 68, 68, 0.4)" }}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {uploadStatus.success ? (
                <CheckCircle2 size={16} color="#10b981" />
              ) : (
                <AlertCircle size={16} color="#ef4444" />
              )}
              <span>{uploadStatus.message}</span>
            </div>
            {uploadStatus.used_ocr && (
              <span style={{
                padding: "3px 8px",
                borderRadius: "4px",
                background: "rgba(245, 158, 11, 0.2)",
                color: "#fbbf24",
                border: "1px solid rgba(245, 158, 11, 0.3)",
                fontSize: "11px",
                fontWeight: 600,
                whiteSpace: "nowrap"
              }}>
                OCR Active
              </span>
            )}
          </div>
        )}
      </div>

      {/* Document Scope Selector Bar */}
      <div className="scope-bar">
        <div className="scope-bar-left">
          <div className="scope-label">
            <Filter size={15} color="#818cf8" />
            <span>Retrieval Scope:</span>
          </div>
          <select
            className="scope-select"
            value={selectedDocId}
            onChange={(e) => setSelectedDocId(e.target.value)}
          >
            <option value="all">
              🌐 All Uploaded Documents ({dbStats.total_chunks} total chunks)
            </option>
            {documents.map((doc) => (
              <option key={doc.doc_id} value={doc.doc_id}>
                📄 {doc.filename} ({doc.chunks} chunks)
              </option>
            ))}
          </select>
          <button 
            className="secondary-btn" 
            style={{ padding: "7px 11px", fontSize: "12px" }}
            onClick={() => { fetchStats(); fetchDocuments(); }}
            title="Refresh document list"
          >
            <RefreshCw size={13} />
          </button>
        </div>

        <div className="scope-badge">
          <span className="scope-badge-dot"></span>
          <span>
            {selectedDocId === "all"
              ? `Searching Across All Documents (${documents.length})`
              : `Scoped to: ${documents.find((d) => d.doc_id === selectedDocId)?.filename || selectedDocId}`}
          </span>
        </div>
      </div>

      {/* Document Manager Accordion / List */}
      {documents.length > 0 && (
        <div className="doc-manager-container">
          <div 
            className="doc-manager-header"
            onClick={() => setShowDocManager((prev) => !prev)}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Files size={15} color="#818cf8" />
              <span>Manage Uploaded Documents ({documents.length})</span>
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
              <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                {showDocManager ? "Collapse" : "Expand"}
              </span>
              {showDocManager ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
            </div>
          </div>

          {showDocManager && (
            <div className="doc-list">
              {documents.map((doc) => {
                const badge = getFileFormatBadge(doc.filename);
                const isSelected = selectedDocId === doc.doc_id;
                const isDeleting = deletingDocId === doc.doc_id;
                return (
                  <div key={doc.doc_id} className="doc-row">
                    <div className="doc-row-left">
                      <span style={{
                        padding: "2px 7px",
                        borderRadius: "4px",
                        background: badge.bg,
                        color: badge.color,
                        fontWeight: 700,
                        fontSize: "11px",
                        letterSpacing: "0.5px"
                      }}>
                        {badge.label}
                      </span>
                      <span className="doc-row-name" title={doc.filename}>
                        {doc.filename}
                      </span>
                    </div>

                    <div className="doc-row-meta">
                      <span className="doc-chunk-pill">
                        {doc.chunks} chunks
                      </span>
                      <button
                        className="secondary-btn"
                        style={{
                          padding: "4px 9px",
                          fontSize: "11px",
                          borderColor: isSelected ? "var(--accent-purple)" : "var(--border-color)",
                          color: isSelected ? "var(--accent-purple)" : "var(--text-secondary)"
                        }}
                        onClick={() => setSelectedDocId(doc.doc_id)}
                      >
                        {isSelected ? "Active Scope" : "Scope"}
                      </button>
                      <button
                        className="doc-del-btn"
                        onClick={() => handleDeleteDocument(doc.doc_id, doc.filename)}
                        disabled={isDeleting}
                        title={`Delete ${doc.filename}`}
                      >
                        {isDeleting ? <span className="spinner" style={{ width: 12, height: 12 }}></span> : <Trash2 size={15} />}
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="tabs-nav">
        <button 
          className={`tab-btn ${activeTab === "qa" ? "active" : ""}`}
          onClick={() => setActiveTab("qa")}
        >
          <HelpCircle size={16} />
          <span>Grounded Q&A</span>
        </button>

        <button 
          className={`tab-btn ${activeTab === "quiz" ? "active" : ""}`}
          onClick={() => setActiveTab("quiz")}
        >
          <Award size={16} />
          <span>Practice Quiz</span>
        </button>

        <button 
          className={`tab-btn ${activeTab === "flashcards" ? "active" : ""}`}
          onClick={() => setActiveTab("flashcards")}
        >
          <Layers size={16} />
          <span>Flashcard Decks</span>
        </button>

        <button 
          className={`tab-btn ${activeTab === "tools" ? "active" : ""}`}
          onClick={() => setActiveTab("tools")}
        >
          <Sparkles size={16} />
          <span>Study Tools & Roadmap</span>
        </button>
      </div>

      {/* Tab 1: Q&A */}
      {activeTab === "qa" && (
        <div className="glass-card">
          <div className="card-header">
            <div className="card-title">
              <HelpCircle size={18} color="#3b82f6" />
              <span>Ask Your Study Materials</span>
            </div>
            <span className="scope-response-tag">
              <Filter size={11} />
              <span>
                {selectedDocId === "all"
                  ? "All Documents"
                  : (documents.find((d) => d.doc_id === selectedDocId)?.filename || selectedDocId)}
              </span>
            </span>
          </div>

          <form onSubmit={handleAsk} style={{ display: "flex", gap: 10 }}>
            <input
              type="text"
              className="text-input"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  handleAsk(e);
                }
              }}
              placeholder="e.g. What are the key elements of intellectual property? (Press Enter to ask)"
            />
            <button 
              type="submit" 
              className="primary-btn" 
              disabled={!question.trim() || qaLoading}
            >
              {qaLoading ? <span className="spinner"></span> : <Search size={16} />}
              <span>Ask</span>
            </button>
          </form>

          {/* Loading Skeleton */}
          {qaLoading && (!qaResult || !qaResult.answer) && (
            <div className="answer-box" style={{ marginTop: 20 }} ref={answerRef}>
              <div className="skeleton-box skeleton-line" style={{ width: "32%", height: 16, marginBottom: 16 }}></div>
              <div className="skeleton-box skeleton-line" style={{ width: "96%" }}></div>
              <div className="skeleton-box skeleton-line" style={{ width: "88%" }}></div>
              <div className="skeleton-box skeleton-line" style={{ width: "78%" }}></div>
              <div className="skeleton-box skeleton-line" style={{ width: "62%" }}></div>
            </div>
          )}

          {/* Friendly Empty State */}
          {dbStats.total_chunks === 0 && !qaLoading && !qaResult && (
            <div className="empty-state-card">
              <div className="empty-state-icon">
                <Inbox size={26} />
              </div>
              <div className="empty-state-title">No Study Documents Ingested Yet</div>
              <div className="empty-state-subtitle">
                Upload your lecture slides, syllabus, or notes above (.pdf, .docx, .pptx, .txt). Your questions will be grounded strictly in your materials.
              </div>
            </div>
          )}

          {qaResult && qaResult.answer && (
            <div className="answer-box" ref={answerRef}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ fontWeight: 600, color: "var(--accent-blue)", fontSize: "13px" }}>
                    AI TUTOR RESPONSE
                  </span>
                  {qaResult.confidence && (
                    <span className={`confidence-pill confidence-${qaResult.confidence}`}>
                      <span>●</span>
                      <span>
                        Grounded: {qaResult.confidence.toUpperCase()}
                        {qaResult.confidence_score !== undefined ? ` (${Math.round(qaResult.confidence_score * 100)}%)` : ""}
                      </span>
                    </span>
                  )}
                </div>
                <span className="scope-response-tag">
                  <Filter size={11} />
                  <span>
                    {qaResult.scopeDoc === "all"
                      ? "All Documents"
                      : (documents.find((d) => d.doc_id === qaResult.scopeDoc)?.filename || qaResult.scopeDoc)}
                  </span>
                </span>
              </div>
              <div className="markdown-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {qaResult.answer}
                </ReactMarkdown>
              </div>

              {/* Action Buttons: Copy, Regenerate, and Export */}
              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8, marginTop: 14, paddingTop: 10, borderTop: "1px solid var(--border-color)" }}>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => {
                    navigator.clipboard.writeText(qaResult.answer);
                    showToast("Answer copied to clipboard!", "info");
                  }}
                  title="Copy answer"
                >
                  <Copy size={13} />
                  <span>Copy</span>
                </button>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => exportMarkdown(`answer_${Date.now()}`, `# Question: ${question}\n\n${qaResult.answer}`)}
                  title="Export this answer as Markdown"
                >
                  <Download size={13} />
                  <span>Export</span>
                </button>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={(e) => handleAsk(e)}
                  disabled={qaLoading}
                  title="Regenerate this response"
                >
                  <RefreshCw size={13} className={qaLoading ? "spinner" : ""} />
                  <span>Regenerate</span>
                </button>
              </div>

              {qaResult.sources && qaResult.sources.length > 0 && (
                <div className="sources-container">
                  <span style={{ fontSize: "11px", fontWeight: 700, color: "var(--text-muted)" }}>
                    RETRIEVED CITATION SOURCES ({qaResult.sources.length})
                  </span>
                  {qaResult.sources.map((src, i) => (
                    <div key={i} className="source-card">
                      <span className="source-tag">Source Chunk #{i + 1}</span>
                      <p>"{highlightMatchedTerms(src.slice(0, 240), question)}..."</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Conversation Memory Drawer */}
          {chatHistory.length > 0 && (
            <div style={{ marginTop: 16, paddingTop: 14, borderTop: "1px solid var(--border-color)" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <button 
                  type="button" 
                  className="secondary-btn" 
                  style={{ padding: "5px 10px", fontSize: "12px" }}
                  onClick={() => setShowHistory(!showHistory)}
                >
                  <MessageSquare size={13} />
                  <span>{showHistory ? "Hide Follow-up History" : `Show Conversation Thread (${Math.floor(chatHistory.length / 2)} turns)`}</span>
                </button>
                <button 
                  type="button" 
                  className="secondary-btn" 
                  style={{ padding: "5px 10px", fontSize: "11px", color: "var(--text-muted)" }}
                  onClick={() => { setChatHistory([]); showToast("Conversation history cleared", "info"); }}
                >
                  Clear History
                </button>
              </div>

              {showHistory && (
                <div className="conversation-thread">
                  {chatHistory.map((turn, i) => (
                    <div key={i} className={`chat-turn chat-turn-${turn.role}`}>
                      <div style={{ fontSize: "11px", fontWeight: 700, marginBottom: 4, textTransform: "uppercase", display: "flex", justifyContent: "space-between" }}>
                        <span>{turn.role === "user" ? "👤 Student" : "🤖 Study Tutor"}</span>
                        {turn.confidence && (
                          <span style={{ fontSize: "10px", color: turn.confidence === "high" ? "#10b981" : "#f59e0b" }}>
                            {turn.confidence.toUpperCase()}
                          </span>
                        )}
                      </div>
                      <div style={{ whiteSpace: "pre-line" }}>{turn.content}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Quiz Agent */}
      {activeTab === "quiz" && (
        <div className="glass-card">
          <div className="card-header">
            <div className="card-title">
              <Award size={18} color="#a855f7" />
              <span>Generate Practice Quiz (Structured JSON Agent)</span>
            </div>
            <span className="scope-response-tag">
              <Filter size={11} />
              <span>
                {selectedDocId === "all"
                  ? "All Documents"
                  : (documents.find((d) => d.doc_id === selectedDocId)?.filename || selectedDocId)}
              </span>
            </span>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 16, alignItems: "center" }}>
            <input
              type="text"
              className="text-input"
              style={{ flex: "1 1 240px" }}
              value={quizTopic}
              onChange={(e) => setQuizTopic(e.target.value)}
              placeholder="Enter topic from your notes (e.g. Patent requirements and infringements)..."
            />
            <select
              className="text-input"
              style={{ width: "100px" }}
              value={numQuestions}
              onChange={(e) => setNumQuestions(Number(e.target.value))}
            >
              <option value={2}>2 Qs</option>
              <option value={3}>3 Qs</option>
              <option value={5}>5 Qs</option>
            </select>

            <div className="difficulty-selector">
              <button 
                type="button"
                className={`diff-btn ${quizDifficulty === "easy" ? "active-easy" : ""}`}
                onClick={() => setQuizDifficulty("easy")}
              >
                Easy
              </button>
              <button 
                type="button"
                className={`diff-btn ${quizDifficulty === "medium" ? "active-medium" : ""}`}
                onClick={() => setQuizDifficulty("medium")}
              >
                Medium
              </button>
              <button 
                type="button"
                className={`diff-btn ${quizDifficulty === "hard" ? "active-hard" : ""}`}
                onClick={() => setQuizDifficulty("hard")}
              >
                Hard
              </button>
            </div>

            <button 
              className="primary-btn"
              onClick={handleGenerateQuiz}
              disabled={!quizTopic.trim() || quizLoading}
            >
              {quizLoading ? <span className="spinner"></span> : <Sparkles size={16} />}
              <span>Generate Quiz</span>
            </button>
          </div>

          {quizData?.error && (
            <div className="file-info-badge" style={{ borderColor: "rgba(239, 68, 68, 0.4)", color: "#f87171" }}>
              <AlertCircle size={16} />
              <span>{quizData.error}</span>
            </div>
          )}

          {quizData?.questions && quizData.questions.length > 0 && (
            <div>
              {quizSubmitted && (
                <div className="score-banner">
                  <h3>Quiz Result ({quizDifficulty.toUpperCase()})</h3>
                  <p style={{ fontSize: "22px", fontWeight: 700, margin: "8px 0" }}>
                    {calculateQuizScore()} / {quizData.questions.length} Correct
                  </p>
                  <p style={{ fontSize: "13px", color: "var(--text-secondary)" }}>
                    Review the explanations below to reinforce your learning!
                  </p>
                </div>
              )}

              {quizData.questions.map((q, idx) => (
                <div key={q.id || idx} className="quiz-card">
                  <div className="quiz-question-title">
                    Question {idx + 1}: {q.question}
                  </div>
                  <div className="quiz-options">
                    {q.options?.map((opt, optIdx) => {
                      const isSelected = selectedAnswers[q.id] === opt;
                      const isCorrect = q.answer === opt;
                      let btnClass = "quiz-option-btn";
                      if (quizSubmitted) {
                        if (isCorrect) btnClass += " correct";
                        else if (isSelected && !isCorrect) btnClass += " incorrect";
                      } else if (isSelected) {
                        btnClass += " correct";
                      }

                      return (
                        <button
                          key={optIdx}
                          className={btnClass}
                          onClick={() => handleSelectOption(q.id, opt)}
                          disabled={quizSubmitted}
                        >
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <span>{opt}</span>
                            {quizSubmitted && isCorrect && <Check size={16} />}
                            {quizSubmitted && isSelected && !isCorrect && <X size={16} />}
                          </div>
                        </button>
                      );
                    })}
                  </div>

                  {quizSubmitted && q.explanation && (
                    <div className="quiz-explanation">
                      <strong>Explanation:</strong> {q.explanation}
                    </div>
                  )}
                </div>
              ))}

              <div style={{ marginTop: 20, display: "flex", justifyContent: "flex-end", gap: 10 }}>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={exportQuizCSV}
                  title="Download quiz as CSV"
                >
                  <Download size={14} />
                  <span>Export CSV</span>
                </button>
                {!quizSubmitted ? (
                  <button 
                    className="primary-btn"
                    onClick={() => setQuizSubmitted(true)}
                    disabled={Object.keys(selectedAnswers).length === 0}
                  >
                    Submit Quiz
                  </button>
                ) : (
                  <button 
                    className="secondary-btn"
                    onClick={() => {
                      setSelectedAnswers({});
                      setQuizSubmitted(false);
                    }}
                  >
                    <RefreshCw size={14} />
                    <span>Retry Quiz</span>
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Tab 3: Interactive Flashcards */}
      {activeTab === "flashcards" && (
        <div className="glass-card">
          <div className="card-header">
            <div className="card-title">
              <Layers size={18} color="#6366f1" />
              <span>Interactive Flashcard Decks</span>
            </div>
            <span className="scope-response-tag">
              <Filter size={11} />
              <span>
                {selectedDocId === "all"
                  ? "All Documents"
                  : (documents.find((d) => d.doc_id === selectedDocId)?.filename || selectedDocId)}
              </span>
            </span>
          </div>

          <div style={{ display: "flex", gap: 10, marginBottom: 16 }}>
            <input
              type="text"
              className="text-input"
              value={flashcardsTopic}
              onChange={(e) => setFlashcardsTopic(e.target.value)}
              placeholder="Enter topic for flashcards (e.g. Copyright doctrines or Patent criteria)..."
            />
            <button
              className="primary-btn"
              onClick={handleGenerateFlashcards}
              disabled={!flashcardsTopic.trim() || flashcardsLoading}
            >
              {flashcardsLoading ? <span className="spinner"></span> : <Sparkles size={16} />}
              <span>Create Deck</span>
            </button>
          </div>

          {flashcardsData?.error && (
            <div className="file-info-badge" style={{ borderColor: "rgba(239, 68, 68, 0.4)", color: "#f87171" }}>
              <AlertCircle size={16} />
              <span>{flashcardsData.error}</span>
            </div>
          )}

          {flashcardsData?.flashcards && flashcardsData.flashcards.length > 0 && (
            <div className="flashcards-container">
              {(() => {
                const card = flashcardsData.flashcards[currentCardIdx];
                return (
                  <>
                    <div 
                      className={`flashcard-box ${isCardFlipped ? "flashcard-back-style" : ""}`}
                      onClick={() => setIsCardFlipped(!isCardFlipped)}
                      title="Click anywhere on card to flip"
                    >
                      <div className="flashcard-top">
                        <span className="flashcard-tag">
                          {card.concept || "Concept"}
                        </span>
                        <span className="flashcard-hint">
                          <RotateCw size={12} />
                          <span>{isCardFlipped ? "Answer / Back" : "Prompt / Front"} (Click to flip)</span>
                        </span>
                      </div>

                      <div className="flashcard-content">
                        {isCardFlipped ? card.back : card.front}
                      </div>

                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 16 }}>
                        <span style={{ fontSize: "12px", color: "var(--text-muted)" }}>
                          Card {currentCardIdx + 1} of {flashcardsData.flashcards.length}
                        </span>
                        <span style={{ fontSize: "11px", color: "var(--accent-purple)", fontWeight: 600 }}>
                          {isCardFlipped ? "Flip to Question" : "Flip to Answer"}
                        </span>
                      </div>
                    </div>

                    {/* Flashcard Navigation */}
                    <div className="flashcard-nav">
                      <button
                        className="secondary-btn"
                        disabled={currentCardIdx === 0}
                        onClick={() => {
                          setCurrentCardIdx((idx) => Math.max(0, idx - 1));
                          setIsCardFlipped(false);
                        }}
                      >
                        Previous
                      </button>

                      <div style={{ display: "flex", gap: 8 }}>
                        <button
                          className="secondary-btn"
                          onClick={() => setIsCardFlipped((f) => !f)}
                        >
                          <RotateCw size={13} />
                          <span>Flip Card</span>
                        </button>
                        <button
                          className="secondary-btn"
                          onClick={exportFlashcardsCSV}
                          title="Export flashcards as CSV"
                        >
                          <Download size={13} />
                          <span>Export CSV</span>
                        </button>
                      </div>

                      <button
                        className="secondary-btn"
                        disabled={currentCardIdx === flashcardsData.flashcards.length - 1}
                        onClick={() => {
                          setCurrentCardIdx((idx) => Math.min(flashcardsData.flashcards.length - 1, idx + 1));
                          setIsCardFlipped(false);
                        }}
                      >
                        Next
                      </button>
                    </div>
                  </>
                );
              })()}
            </div>
          )}
        </div>
      )}

      {/* Tab 4: Tools (Explain, Summarize, Study Plan) */}
      {activeTab === "tools" && (
        <div className="glass-card">
          <div className="card-header">
            <div className="card-title">
              <Sparkles size={18} color="#ec4899" />
              <span>Study Tools & Roadmap Agent</span>
            </div>
            <span className="scope-response-tag">
              <Filter size={11} />
              <span>
                {selectedDocId === "all"
                  ? "All Documents"
                  : (documents.find((d) => d.doc_id === selectedDocId)?.filename || selectedDocId)}
              </span>
            </span>
          </div>

          <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 16, alignItems: "center" }}>
            <select
              className="text-input"
              style={{ width: "210px" }}
              value={toolAction}
              onChange={(e) => setToolAction(e.target.value)}
            >
              <option value="explain">Explain Simply</option>
              <option value="summarize">Summarize Key Points</option>
              <option value="study_plan">Generate Study Roadmap</option>
            </select>

            <input
              type="text"
              className="text-input"
              style={{ flex: "1 1 200px" }}
              value={toolTopic}
              onChange={(e) => setToolTopic(e.target.value)}
              placeholder={toolAction === "study_plan" ? "Topic for revision plan (e.g. Unit 1 IPR)..." : "Topic or concept..."}
            />

            {toolAction === "study_plan" && (
              <select
                className="text-input"
                style={{ width: "130px" }}
                value={studyTimeframe}
                onChange={(e) => setStudyTimeframe(e.target.value)}
              >
                <option value="3 days">3 Days</option>
                <option value="1 week">1 Week</option>
                <option value="2 weeks">2 Weeks</option>
                <option value="1 month">1 Month</option>
              </select>
            )}

            <button
              className="primary-btn"
              onClick={handleExecuteTool}
              disabled={!toolTopic.trim() || toolLoading}
            >
              {toolLoading ? <span className="spinner"></span> : <Sparkles size={16} />}
              <span>{toolAction === "study_plan" ? "Build Roadmap" : "Run Action"}</span>
            </button>
          </div>

          {toolResult && (
            <div className="answer-box">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <div style={{ fontWeight: 600, color: "var(--accent-purple)", fontSize: "13px" }}>
                  {toolAction.toUpperCase()} RESULT
                </div>
                <button
                  className="secondary-btn"
                  style={{ padding: "4px 9px", fontSize: "11px" }}
                  onClick={() => exportMarkdown(`${toolAction}_${Date.now()}`, `# ${toolTopic}\n\n${toolResult.plan || toolResult.explanation || toolResult.summary}`)}
                >
                  <Download size={12} />
                  <span>Export Notes</span>
                </button>
              </div>
              <div className="markdown-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {toolResult.plan || toolResult.explanation || toolResult.summary || toolResult.error}
                </ReactMarkdown>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Telemetry & Observability Modal */}
      {showTelemetryModal && (
        <div className="modal-overlay" onClick={() => setShowTelemetryModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Activity size={18} color="#10b981" />
                <h3 style={{ margin: 0, fontSize: "16px", fontWeight: 700 }}>System Observability & Telemetry</h3>
              </div>
              <button 
                type="button" 
                className="doc-del-btn" 
                onClick={() => setShowTelemetryModal(false)}
                title="Close"
              >
                <X size={18} />
              </button>
            </div>

            {telemetryLoading && !telemetryData ? (
              <div style={{ textAlign: "center", padding: "30px 0" }}>
                <span className="spinner"></span>
                <p style={{ marginTop: 10, fontSize: "13px", color: "var(--text-secondary)" }}>Fetching system metrics...</p>
              </div>
            ) : telemetryData ? (
              <div>
                <div className="metrics-grid">
                  <div className="metric-card">
                    <div className="metric-label">Total Queries</div>
                    <div className="metric-val">{telemetryData.total_queries}</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Cache Hit Rate</div>
                    <div className="metric-val">{telemetryData.cache_hit_rate_pct}%</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Avg Latency</div>
                    <div className="metric-val">{telemetryData.avg_latency_ms} ms</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">P95 Latency</div>
                    <div className="metric-val">{telemetryData.p95_latency_ms} ms</div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Blocked Queries</div>
                    <div className="metric-val" style={{ color: telemetryData.blocked_queries > 0 ? "#ef4444" : "var(--text-primary)" }}>
                      {telemetryData.blocked_queries}
                    </div>
                  </div>
                  <div className="metric-card">
                    <div className="metric-label">Server Uptime</div>
                    <div className="metric-val">
                      {Math.floor(telemetryData.uptime_seconds / 60)}m {Math.floor(telemetryData.uptime_seconds % 60)}s
                    </div>
                  </div>
                </div>

                <div style={{ marginTop: 18 }}>
                  <h4 style={{ fontSize: "12px", fontWeight: 700, textTransform: "uppercase", marginBottom: 8, color: "var(--text-secondary)", letterSpacing: "0.5px" }}>
                    Recent Query Telemetry (Last {telemetryData.recent_events?.length || 0})
                  </h4>
                  {telemetryData.recent_events && telemetryData.recent_events.length > 0 ? (
                    <div style={{ maxHeight: "170px", overflowY: "auto", border: "1px solid var(--border-color)", borderRadius: "var(--radius-sm)" }}>
                      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "12px" }}>
                        <thead>
                          <tr style={{ borderBottom: "1px solid var(--border-color)", background: "rgba(255, 255, 255, 0.04)" }}>
                            <th style={{ padding: "6px 10px", textAlign: "left" }}>Endpoint</th>
                            <th style={{ padding: "6px 10px", textAlign: "left" }}>Latency</th>
                            <th style={{ padding: "6px 10px", textAlign: "left" }}>Status</th>
                            <th style={{ padding: "6px 10px", textAlign: "left" }}>Scope</th>
                          </tr>
                        </thead>
                        <tbody>
                          {telemetryData.recent_events.slice().reverse().map((ev, i) => (
                            <tr key={i} style={{ borderBottom: "1px solid var(--border-color)" }}>
                              <td style={{ padding: "6px 10px", fontFamily: "monospace" }}>{ev.endpoint}</td>
                              <td style={{ padding: "6px 10px" }}>{ev.latency_ms} ms</td>
                              <td style={{ padding: "6px 10px" }}>
                                {ev.blocked ? (
                                  <span style={{ color: "#ef4444", fontWeight: 600 }}>Blocked</span>
                                ) : ev.cache_hit ? (
                                  <span style={{ color: "#10b981", fontWeight: 600 }}>Cache Hit</span>
                                ) : (
                                  <span style={{ color: "var(--text-secondary)" }}>Executed</span>
                                )}
                              </td>
                              <td style={{ padding: "6px 10px", color: "var(--text-muted)" }}>{ev.scope}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <p style={{ fontSize: "12px", color: "var(--text-muted)" }}>No queries recorded yet this session.</p>
                  )}
                </div>

                <div style={{ marginTop: 18, display: "flex", justifyContent: "flex-end" }}>
                  <button className="secondary-btn" onClick={fetchTelemetry}>
                    <RefreshCw size={13} className={telemetryLoading ? "spinner" : ""} />
                    <span>Refresh Metrics</span>
                  </button>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}

      {/* Floating Toast Notification Container */}
      <div className="toast-container">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`}>
            <span>{t.message}</span>
            <button className="toast-close-btn" onClick={() => removeToast(t.id)}>
              <X size={14} />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}

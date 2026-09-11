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
  Copy
} from "lucide-react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState("qa"); // 'qa', 'quiz', 'tools'
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null); // { success: bool, message: str, chunks: int }
  const [uploading, setUploading] = useState(false);
  const [dbStats, setDbStats] = useState({ total_chunks: 0 });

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

  // Quiz State
  const [quizTopic, setQuizTopic] = useState("");
  const [numQuestions, setNumQuestions] = useState(3);
  const [quizLoading, setQuizLoading] = useState(false);
  const [quizData, setQuizData] = useState(null);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);

  // Tools State (Explain / Summarize)
  const [toolAction, setToolAction] = useState("explain");
  const [toolTopic, setToolTopic] = useState("");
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

  const handleFileUpload = async () => {
    if (!file) return;
    setUploading(true);
    setUploadStatus(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await axios.post(`${API_BASE}/upload`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      setUploadStatus({
        success: true,
        message: res.data.message || `Processed ${res.data.chunks_ingested} chunks!`,
        chunks: res.data.chunks_ingested,
        used_ocr: res.data.used_ocr
      });
      showToast(res.data.message || "Document uploaded and indexed successfully!", "success");
      await fetchStats();
      await fetchDocuments();
      if (res.data.doc_id) {
        setSelectedDocId(res.data.doc_id);
      }
    } catch (err) {
      const errorMsg = err.response?.data?.detail || "Upload failed. Make sure backend is running.";
      setUploadStatus({
        success: false,
        message: errorMsg
      });
      showToast(errorMsg, "error");
    } finally {
      setUploading(false);
    }
  };

  const handleAsk = async (e) => {
    e?.preventDefault();
    if (!question.trim()) return;
    setQaLoading(true);
    const currentScope = selectedDocId;
    setQaResult({ answer: "", sources: [], scopeDoc: currentScope });

    // Smooth scroll down to answer area
    setTimeout(() => {
      answerRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 100);

    try {
      // Stream the answer token by token with scoped doc_id
      const formData = new FormData();
      formData.append("question", question);
      formData.append("doc_id", currentScope);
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

      // Fetch sources via the sync endpoint with doc_id (from cache, should be fast)
      try {
        const srcForm = new FormData();
        srcForm.append("question", question);
        srcForm.append("doc_id", currentScope);
        const srcRes = await axios.post(`${API_BASE}/ask`, srcForm);
        setQaResult((prev) => ({
          ...prev,
          sources: srcRes.data.sources || [],
          cached: srcRes.data.cached,
          scopeDoc: currentScope,
        }));
      } catch {
        // Sources are optional — streaming answer already displayed
      }
    } catch (err) {
      const errText = "Failed to connect to assistant: " + err.message;
      setQaResult({
        answer: errText,
        sources: [],
        scopeDoc: currentScope,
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

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setQuizData(res.data);
      if (res.data?.error) {
        showToast(res.data.error, "error");
      } else {
        showToast(`Quiz generated with ${res.data?.questions?.length || numQuestions} questions!`, "success");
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

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setToolResult(res.data);
      if (res.data?.error) {
        showToast(res.data.error, "error");
      } else {
        showToast(`${toolAction === "explain" ? "Explanation" : "Summary"} generated!`, "success");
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

        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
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
            <span>Document Ingestion (PDF)</span>
          </div>
          {file && (
            <span style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
              {(file.size / 1024).toFixed(1)} KB
            </span>
          )}
        </div>

        <div className="upload-dropzone" onClick={() => document.getElementById("pdf-input").click()}>
          <input
            id="pdf-input"
            type="file"
            accept=".pdf"
            style={{ display: "none" }}
            onChange={(e) => setFile(e.target.files[0])}
          />
          <FileText size={36} className="upload-icon" />
          <p style={{ fontWeight: 500, marginBottom: 4 }}>
            {file ? file.name : "Click to select a study PDF or notes"}
          </p>
          <p style={{ fontSize: "12px", color: "var(--text-muted)" }}>
            Automatically parsed, chunked, and embedded into local ChromaDB
          </p>
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", marginTop: 16 }}>
          <button 
            className="primary-btn" 
            onClick={handleFileUpload} 
            disabled={!file || uploading}
          >
            {uploading ? (
              <>
                <span className="spinner"></span>
                <span>Embedding Chunks...</span>
              </>
            ) : (
              <>
                <UploadCloud size={16} />
                <span>Ingest Document</span>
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
          <span>Quiz Generator (Agent)</span>
        </button>

        <button 
          className={`tab-btn ${activeTab === "tools" ? "active" : ""}`}
          onClick={() => setActiveTab("tools")}
        >
          <Sparkles size={16} />
          <span>Study Tools (Explain / Summarize)</span>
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
              placeholder="e.g. What is the main function of the mitochondria in cells? (Press Enter to ask)"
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
                Upload your lecture slides, syllabus, or PDF notes above. Your questions will be grounded strictly in your materials.
              </div>
            </div>
          )}

          {qaResult && qaResult.answer && (
            <div className="answer-box" ref={answerRef}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
                <div style={{ fontWeight: 600, color: "var(--accent-blue)", fontSize: "13px" }}>
                  AI TUTOR RESPONSE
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

              {/* Action Buttons: Copy & Regenerate */}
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

          <div style={{ display: "flex", gap: 10, marginBottom: 16 }}>
            <input
              type="text"
              className="text-input"
              value={quizTopic}
              onChange={(e) => setQuizTopic(e.target.value)}
              placeholder="Enter topic from your notes (e.g. Osmosis & Cell Organelles)..."
            />
            <select
              className="text-input"
              style={{ width: "120px" }}
              value={numQuestions}
              onChange={(e) => setNumQuestions(Number(e.target.value))}
            >
              <option value={2}>2 Qs</option>
              <option value={3}>3 Qs</option>
              <option value={5}>5 Qs</option>
            </select>
            <button 
              className="primary-btn"
              onClick={handleGenerateQuiz}
              disabled={!quizTopic.trim() || quizLoading}
            >
              {quizLoading ? <span className="spinner"></span> : <Sparkles size={16} />}
              <span>Generate</span>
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
                  <h3>Quiz Result</h3>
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

      {/* Tab 3: Tools (Explain & Summarize) */}
      {activeTab === "tools" && (
        <div className="glass-card">
          <div className="card-header">
            <div className="card-title">
              <Sparkles size={18} color="#ec4899" />
              <span>Agent Study Actions</span>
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
            <select
              className="text-input"
              style={{ width: "200px" }}
              value={toolAction}
              onChange={(e) => setToolAction(e.target.value)}
            >
              <option value="explain">Explain Simply</option>
              <option value="summarize">Summarize Key Points</option>
            </select>

            <input
              type="text"
              className="text-input"
              value={toolTopic}
              onChange={(e) => setToolTopic(e.target.value)}
              placeholder="Topic or concept to process..."
            />

            <button
              className="primary-btn"
              onClick={handleExecuteTool}
              disabled={!toolTopic.trim() || toolLoading}
            >
              {toolLoading ? <span className="spinner"></span> : <Sparkles size={16} />}
              <span>Run Action</span>
            </button>
          </div>

          {toolResult && (
            <div className="answer-box">
              <div style={{ fontWeight: 600, color: "var(--accent-purple)", marginBottom: 8, fontSize: "13px" }}>
                {toolAction.toUpperCase()} RESULT
              </div>
              <div className="markdown-content">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {toolResult.explanation || toolResult.summary || toolResult.error}
                </ReactMarkdown>
              </div>
            </div>
          )}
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

import React, { useState, useEffect } from "react";
import axios from "axios";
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
  X
} from "lucide-react";

const API_BASE = "http://localhost:8000";

export default function App() {
  const [activeTab, setActiveTab] = useState("qa"); // 'qa', 'quiz', 'tools'
  const [file, setFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState(null); // { success: bool, message: str, chunks: int }
  const [uploading, setUploading] = useState(false);
  const [dbStats, setDbStats] = useState({ total_chunks: 0 });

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
    fetchStats();
  }, []);

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${API_BASE}/stats`);
      setDbStats(res.data);
    } catch (err) {
      console.warn("Backend not yet connected:", err.message);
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
        chunks: res.data.chunks_ingested
      });
      fetchStats();
    } catch (err) {
      setUploadStatus({
        success: false,
        message: err.response?.data?.detail || "Upload failed. Make sure backend is running."
      });
    } finally {
      setUploading(false);
    }
  };

  const handleAsk = async (e) => {
    e?.preventDefault();
    if (!question.trim()) return;
    setQaLoading(true);
    setQaResult({ answer: "", sources: [] });

    try {
      // Stream the answer token by token
      const formData = new FormData();
      formData.append("question", question);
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
        setQaResult((prev) => ({ ...prev, answer: fullAnswer }));
      }

      // Fetch sources via the sync endpoint (from cache, should be fast)
      try {
        const srcForm = new FormData();
        srcForm.append("question", question);
        const srcRes = await axios.post(`${API_BASE}/ask`, srcForm);
        setQaResult((prev) => ({
          ...prev,
          sources: srcRes.data.sources || [],
          cached: srcRes.data.cached,
        }));
      } catch {
        // Sources are optional — streaming answer already displayed
      }
    } catch (err) {
      setQaResult({
        answer: "Failed to connect to assistant: " + err.message,
        sources: [],
      });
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

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setQuizData(res.data);
    } catch (err) {
      setQuizData({
        error: "Failed to generate quiz: " + (err.response?.data?.detail || err.message),
        questions: []
      });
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

      const res = await axios.post(`${API_BASE}/agent`, formData);
      setToolResult(res.data);
    } catch (err) {
      setToolResult({
        error: "Tool error: " + (err.response?.data?.detail || err.message)
      });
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

        <div className="status-badge">
          <div className="status-dot"></div>
          <span>{dbStats.total_chunks} Chunks Indexed</span>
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
          </div>
        )}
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
          </div>

          <form onSubmit={handleAsk} style={{ display: "flex", gap: 10 }}>
            <input
              type="text"
              className="text-input"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g. What is the main function of the mitochondria in cells?"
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

          {qaResult && (
            <div className="answer-box">
              <div style={{ fontWeight: 600, color: "var(--accent-blue)", marginBottom: 8, fontSize: "13px" }}>
                AI TUTOR RESPONSE
              </div>
              <p style={{ whiteSpace: "pre-line" }}>{qaResult.answer}</p>

              {qaResult.sources && qaResult.sources.length > 0 && (
                <div className="sources-container">
                  <span style={{ fontSize: "11px", fontWeight: 700, color: "var(--text-muted)" }}>
                    RETRIEVED CITATION SOURCES ({qaResult.sources.length})
                  </span>
                  {qaResult.sources.map((src, i) => (
                    <div key={i} className="source-card">
                      <span className="source-tag">Source Chunk #{i + 1}</span>
                      <p>"{src.slice(0, 220)}..."</p>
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
              <p style={{ whiteSpace: "pre-line" }}>
                {toolResult.explanation || toolResult.summary || toolResult.error}
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

"use client";

import { useEffect, useState, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ChevronLeft,
  BookOpen,
  MessageSquare,
  Tag,
  Send,
  Loader2,
  Calendar,
  Layers,
  Database,
  ExternalLink,
  Cpu,
} from "lucide-react";
import { papersApi } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { PaperDetail, PaperStatus } from "@/types";

export default function PaperDetailPage() {
  const params = useParams<{ id: string; paperId: string }>();
  const router = useRouter();
  const projectId = params.id;
  const paperId = params.paperId;

  const [paper, setPaper] = useState<PaperDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"summary" | "chat" | "metadata">("summary");

  // Chat State
  const [messages, setMessages] = useState<Array<{ sender: "user" | "ai"; text: string }>>([
    {
      sender: "ai",
      text: "Hello! Ask me any question about the methodology, results, or findings in this paper, and I will answer based on its text.",
    },
  ]);
  const [inputValue, setInputValue] = useState("");
  const [isSending, setIsSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const fetchPaperDetails = async () => {
    try {
      setIsLoading(true);
      const data = await papersApi.get(projectId, paperId);
      setPaper(data);
      setError(null);
    } catch (err: any) {
      setError(err?.message || "Failed to load paper details.");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchPaperDetails();
  }, [projectId, paperId]);

  // Scroll chat to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inputValue.trim() || isSending) return;

    const userMessage = inputValue.trim();
    setInputValue("");
    setMessages((prev) => [...prev, { sender: "user", text: userMessage }]);
    setIsSending(true);

    // Placeholder for streamed AI response
    setMessages((prev) => [...prev, { sender: "ai", text: "" }]);

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"}/projects/${projectId}/papers/${paperId}/chat`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: userMessage }),
        }
      );

      if (!response.ok) {
        throw new Error(`HTTP error ${response.status}`);
      }

      if (!response.body) {
        throw new Error("No response body received");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let done = false;
      let streamedText = "";

      while (!done) {
        const { value, done: doneReading } = await reader.read();
        done = doneReading;
        const chunk = decoder.decode(value, { stream: !done });
        streamedText += chunk;

        // Update the last message (which is the AI response) in state
        setMessages((prev) => {
          const updated = [...prev];
          if (updated.length > 0) {
            updated[updated.length - 1] = { sender: "ai", text: streamedText };
          }
          return updated;
        });
      }
    } catch (err: any) {
      console.error(err);
      setMessages((prev) => {
        const updated = [...prev];
        if (updated.length > 0) {
          updated[updated.length - 1] = {
            sender: "ai",
            text: `Error communicating with model: ${err.message || "Unknown error"}.`,
          };
        }
        return updated;
      });
    } finally {
      setIsSending(false);
    }
  };

  if (isLoading) {
    return (
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          height: "60vh",
          gap: 12,
        }}
      >
        <Loader2 size={24} color="var(--accent)" style={{ animation: "spin 1s linear infinite" }} />
        <span style={{ color: "var(--text-secondary)", fontSize: 15 }}>Analyzing paper details...</span>
        <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
      </div>
    );
  }

  if (error || !paper) {
    return (
      <div style={{ textAlign: "center", paddingTop: 80 }}>
        <p style={{ color: "var(--danger)", marginBottom: 16 }}>{error || "Paper not found."}</p>
        <Link href={`/projects/${projectId}`} style={{ color: "var(--accent)", textDecoration: "none", fontSize: 14 }}>
          ← Back to Project
        </Link>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: 1100, margin: "0 auto", paddingBottom: 40 }}>
      {/* Breadcrumb */}
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 24 }}>
        <Link
          href="/"
          style={{
            fontSize: 13,
            color: "var(--text-muted)",
            textDecoration: "none",
            transition: "color 0.15s",
          }}
        >
          Dashboard
        </Link>
        <span style={{ color: "var(--border-hover)", fontSize: 13 }}>/</span>
        <Link
          href={`/projects/${projectId}`}
          style={{
            fontSize: 13,
            color: "var(--text-muted)",
            textDecoration: "none",
            transition: "color 0.15s",
          }}
        >
          Project Details
        </Link>
        <span style={{ color: "var(--border-hover)", fontSize: 13 }}>/</span>
        <span style={{ fontSize: 13, color: "var(--text-secondary)", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: 200 }}>
          {paper.title || "Paper details"}
        </span>
      </div>

      {/* Paper Header */}
      <div
        className="card"
        style={{
          padding: "24px 28px",
          marginBottom: 24,
        }}
      >
        <h1
          className="font-display"
          style={{ fontSize: 22, fontWeight: 800, color: "var(--text-primary)", marginBottom: 12, lineHeight: 1.4 }}
        >
          {paper.title || paper.pdf_path.split("/").pop()}
        </h1>

        <div style={{ display: "flex", flexWrap: "wrap", gap: "12px 24px", alignItems: "center" }}>
          {paper.authors && paper.authors.length > 0 && (
            <div style={{ fontSize: 13, color: "var(--text-secondary)" }}>
              <strong style={{ color: "var(--text-primary)", fontWeight: 500 }}>Authors:</strong> {paper.authors.join(", ")}
            </div>
          )}
          
          <div style={{ display: "flex", gap: 16, fontSize: 12, color: "var(--text-muted)" }}>
            {paper.year && (
              <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
                <Calendar size={13} /> {paper.year}
              </span>
            )}
            {(paper.journal || paper.conference) && (
              <span style={{ display: "flex", alignItems: "center", gap: 4 }}>
                <Layers size={13} /> {paper.journal || paper.conference}
              </span>
            )}
            {paper.doi && (
              <a
                href={`https://doi.org/${paper.doi}`}
                target="_blank"
                rel="noreferrer"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 4,
                  color: "var(--accent)",
                  textDecoration: "none",
                }}
              >
                DOI: {paper.doi} <ExternalLink size={10} />
              </a>
            )}
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div
        style={{
          display: "flex",
          borderBottom: "1px solid var(--border)",
          gap: 4,
          marginBottom: 24,
        }}
      >
        {[
          { id: "summary", label: "Structured Summary", icon: BookOpen },
          { id: "chat", label: "Paper Chat AI", icon: MessageSquare },
          { id: "metadata", label: "Key Concepts", icon: Tag },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "12px 18px",
                background: "transparent",
                border: "none",
                borderBottom: isActive ? "2px solid var(--accent)" : "2px solid transparent",
                color: isActive ? "var(--accent)" : "var(--text-muted)",
                fontWeight: 600,
                fontSize: 14,
                cursor: "pointer",
                transition: "all 0.15s ease",
              }}
            >
              <Icon size={16} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      <div>
        {/* --- SUMMARY TAB --- */}
        {activeTab === "summary" && (
          <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 20 }}>
            {!paper.summary ? (
              <div
                style={{
                  padding: 48,
                  textAlign: "center",
                  border: "1px dashed var(--border)",
                  borderRadius: 12,
                }}
              >
                <BookOpen size={32} color="var(--text-muted)" style={{ margin: "0 auto 12px" }} />
                <p style={{ color: "var(--text-secondary)", fontSize: 14 }}>No summary generated yet.</p>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(480px, 1fr))", gap: 20 }}>
                {/* Problem Statement */}
                <div className="card-item blue">
                  <div className="card-header-tag blue">Problem Statement</div>
                  <p className="card-content">{paper.summary.problem}</p>
                </div>

                {/* Methodology */}
                <div className="card-item purple">
                  <div className="card-header-tag purple">Proposed Methodology</div>
                  <p className="card-content">{paper.summary.methodology}</p>
                </div>

                {/* Datasets */}
                <div className="card-item emerald">
                  <div className="card-header-tag emerald">Datasets Used</div>
                  <p className="card-content">{paper.summary.dataset}</p>
                </div>

                {/* Main Results */}
                <div className="card-item orange">
                  <div className="card-header-tag orange">Main Results</div>
                  <p className="card-content">{paper.summary.results}</p>
                </div>

                {/* Limitations */}
                <div className="card-item rose">
                  <div className="card-header-tag rose">Limitations</div>
                  <p className="card-content">{paper.summary.limitations}</p>
                </div>

                {/* Future Work */}
                <div className="card-item indigo">
                  <div className="card-header-tag indigo">Future Directions</div>
                  <p className="card-content">{paper.summary.future_work}</p>
                </div>
              </div>
            )}
          </div>
        )}

        {/* --- CHAT TAB --- */}
        {activeTab === "chat" && (
          <div
            className="card"
            style={{
              height: 520,
              display: "flex",
              flexDirection: "column",
              overflow: "hidden",
            }}
          >
            {/* Messages Area */}
            <div
              style={{
                flex: 1,
                padding: "20px 24px",
                overflowY: "auto",
                display: "flex",
                flexDirection: "column",
                gap: 16,
              }}
            >
              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  style={{
                    display: "flex",
                    justifyContent: msg.sender === "user" ? "flex-end" : "flex-start",
                  }}
                >
                  <div
                    style={{
                      maxWidth: "75%",
                      padding: "12px 16px",
                      borderRadius: 14,
                      borderBottomRightRadius: msg.sender === "user" ? 2 : 14,
                      borderBottomLeftRadius: msg.sender === "ai" ? 2 : 14,
                      background: msg.sender === "user" ? "var(--accent)" : "rgba(15,23,42,0.04)",
                      border: msg.sender === "user" ? "none" : "1px solid var(--border)",
                      color: msg.sender === "user" ? "#ffffff" : "var(--text-primary)",
                      fontSize: 14,
                      lineHeight: 1.5,
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {msg.text}
                  </div>
                </div>
              ))}
              {isSending && messages[messages.length - 1]?.text === "" && (
                <div style={{ display: "flex", gap: 6, color: "var(--text-muted)", fontSize: 13, alignItems: "center" }}>
                  <Loader2 size={13} style={{ animation: "spin 1s linear infinite" }} />
                  Thinking...
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            {/* Input Form */}
            <form
              onSubmit={handleSendMessage}
              style={{
                padding: "14px 20px",
                borderTop: "1px solid var(--border)",
                background: "var(--bg-sidebar-hover)",
                display: "flex",
                gap: 12,
              }}
            >
              <input
                className="input"
                type="text"
                placeholder="Ask about methodology, results, details..."
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                disabled={isSending}
                style={{
                  flex: 1,
                  background: "#ffffff",
                }}
              />
              <button
                className="btn-primary"
                type="submit"
                disabled={!inputValue.trim() || isSending}
                style={{
                  padding: 0,
                  width: 42,
                  height: 40,
                  justifyContent: "center",
                  borderRadius: 10,
                  cursor: !inputValue.trim() || isSending ? "not-allowed" : "pointer",
                  opacity: !inputValue.trim() || isSending ? 0.5 : 1,
                }}
              >
                <Send size={15} />
              </button>
            </form>
          </div>
        )}

        {/* --- METADATA TAB --- */}
        {activeTab === "metadata" && (
          <div
            className="card"
            style={{
              padding: "24px 28px",
            }}
          >
            <h3 style={{ fontSize: 15, fontWeight: 700, color: "var(--text-primary)", marginBottom: 16 }}>
              Extracted Research Concepts
            </h3>

            {!paper.metadata ? (
              <div style={{ color: "var(--text-muted)", fontSize: 14 }}>
                No metadata concepts extracted for this paper.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
                {/* Methods / Algorithms */}
                <div>
                  <h4 style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, color: "var(--text-secondary)", marginBottom: 10 }}>
                    <Cpu size={14} color="var(--accent)" />
                    Methods & Methodologies
                  </h4>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {paper.metadata.methods && paper.metadata.methods.length > 0 ? (
                      paper.metadata.methods.map((method) => (
                        <span key={method} className="concept-badge blue">{method}</span>
                      ))
                    ) : (
                      <span style={{ fontSize: 12, color: "var(--text-muted)" }}>None extracted</span>
                    )}
                  </div>
                </div>

                {/* Datasets */}
                <div>
                  <h4 style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, color: "var(--text-secondary)", marginBottom: 10 }}>
                    <Database size={14} color="var(--accent)" />
                    Datasets Identified
                  </h4>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {paper.metadata.datasets && paper.metadata.datasets.length > 0 ? (
                      paper.metadata.datasets.map((dataset) => (
                        <span key={dataset} className="concept-badge emerald">{dataset}</span>
                      ))
                    ) : (
                      <span style={{ fontSize: 12, color: "var(--text-muted)" }}>None extracted</span>
                    )}
                  </div>
                </div>

                {/* Keywords */}
                <div>
                  <h4 style={{ display: "flex", alignItems: "center", gap: 8, fontSize: 13, color: "var(--text-secondary)", marginBottom: 10 }}>
                    <Tag size={14} color="var(--accent)" />
                    Research Keywords
                  </h4>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                    {paper.metadata.keywords && paper.metadata.keywords.length > 0 ? (
                      paper.metadata.keywords.map((keyword) => (
                        <span key={keyword} className="concept-badge purple">{keyword}</span>
                      ))
                    ) : (
                      <span style={{ fontSize: 12, color: "var(--text-muted)" }}>None extracted</span>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      <style>{`
        .card-item {
          background: var(--bg-card);
          border: 1px solid var(--border);
          border-radius: 20px;
          padding: 20px 24px;
          box-shadow: var(--shadow-card);
          transition: all 0.25s ease;
        }
        .card-item:hover {
          border-color: var(--border-hover);
          box-shadow: var(--shadow-hover);
          transform: translateY(-2px);
        }
        .card-item.blue { border-left: 4px solid #1d4ed8; }
        .card-item.purple { border-left: 4px solid #7c3aed; }
        .card-item.emerald { border-left: 4px solid #059669; }
        .card-item.orange { border-left: 4px solid #d97706; }
        .card-item.rose { border-left: 4px solid #dc2626; }
        .card-item.indigo { border-left: 4px solid #4f46e5; }

        .card-header-tag {
          font-size: 11px;
          text-transform: uppercase;
          font-weight: 700;
          letter-spacing: 0.05em;
          margin-bottom: 8px;
        }
        .card-header-tag.blue { color: #1d4ed8; }
        .card-header-tag.purple { color: #7c3aed; }
        .card-header-tag.emerald { color: #059669; }
        .card-header-tag.orange { color: #d97706; }
        .card-header-tag.rose { color: #dc2626; }
        .card-header-tag.indigo { color: #4f46e5; }

        .card-content {
          font-size: 14px;
          color: var(--text-secondary);
          line-height: 1.6;
        }

        .concept-badge {
          padding: 6px 12px;
          border-radius: 8px;
          font-size: 12px;
          font-weight: 600;
          border: 1px solid transparent;
        }
        .concept-badge.blue {
          background: #eff6ff;
          border-color: #bfdbfe;
          color: #1d4ed8;
        }
        .concept-badge.emerald {
          background: #ecfdf5;
          border-color: #a7f3d0;
          color: #059669;
        }
        .concept-badge.purple {
          background: #f5f3ff;
          border-color: #ddd6fe;
          color: #7c3aed;
        }
      `}</style>
    </div>
  );
}

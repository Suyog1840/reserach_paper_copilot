"use client";

import { useEffect, useState, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ChevronLeft,
  FileText,
  Upload,
  Hash,
  ChevronDown,
  ChevronUp,
  Loader2,
  MessageSquare,
  BookOpen,
  Compass,
  Copy,
  Check,
  Send,
  RefreshCw,
  Sparkles,
} from "lucide-react";
import { useProjectStore } from "@/stores/useProjectStore";
import { usePaperStore } from "@/stores/usePaperStore";
import { UploadDropzone } from "@/components/papers/UploadDropzone";
import { PapersTable } from "@/components/papers/PapersTable";
import { analysisApi, papersApi } from "@/lib/api";
import type { GapAnalysis, LiteratureReview, ArxivDiscoveredPaper } from "@/types";

export default function ProjectDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { activeProject, fetchProject, isLoading: projectLoading } = useProjectStore();
  const { papers, fetchPapers, isLoading: papersLoading } = usePaperStore();
  const [showUpload, setShowUpload] = useState(true);

  // Tab State
  const [activeWorkspaceTab, setActiveWorkspaceTab] = useState<"papers" | "discover" | "chat" | "gaps" | "review">("papers");

  // Chat State
  const [chatMessages, setChatMessages] = useState<Array<{ sender: "user" | "ai"; text: string }>>([
    {
      sender: "ai",
      text: "Hello! Ask me any question about the papers in this project, and I will answer by synthesizing information across all ready documents.",
    },
  ]);
  const [chatInput, setChatInput] = useState("");
  const [chatSending, setChatSending] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  // Gaps State
  const [gapData, setGapData] = useState<GapAnalysis | null>(null);
  const [gapsLoading, setGapsLoading] = useState(false);

  // Review State
  const [reviewData, setReviewData] = useState<LiteratureReview | null>(null);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [copySuccess, setCopySuccess] = useState(false);

  // Discovery State
  const [discoverTopic, setDiscoverTopic] = useState("");
  const [candidatePapers, setCandidatePapers] = useState<ArxivDiscoveredPaper[]>([]);
  const [activePapers, setActivePapers] = useState<ArxivDiscoveredPaper[]>([]);
  const [discoveryLoading, setDiscoveryLoading] = useState(false);
  const [importingLoading, setImportingLoading] = useState(false);
  const [nextCandidateIndex, setNextCandidateIndex] = useState(10);
  const [expandedPaperIdx, setExpandedPaperIdx] = useState<number | null>(null);

  const projectId = params.id;

  useEffect(() => {
    if (activeProject?.topic && !discoverTopic) {
      setDiscoverTopic(activeProject.topic);
    }
  }, [activeProject, discoverTopic]);

  useEffect(() => {
    fetchProject(projectId);
    fetchPapers(projectId);
  }, [projectId, fetchProject, fetchPapers]);

  // Scroll chat to bottom
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatMessages]);

  const isLoading = projectLoading && !activeProject;

  // --- ACTIONS ---

  const handleSendChatMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim() || chatSending) return;

    const userMessage = chatInput.trim();
    setChatInput("");
    setChatMessages((prev) => [...prev, { sender: "user", text: userMessage }]);
    setChatSending(true);

    // Placeholder for streamed AI response
    setChatMessages((prev) => [...prev, { sender: "ai", text: "" }]);

    try {
      const response = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"}/projects/${projectId}/chat`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: userMessage }),
        }
      );

      if (!response.ok) throw new Error(`HTTP error ${response.status}`);
      if (!response.body) throw new Error("No response body received");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let done = false;
      let streamedText = "";

      while (!done) {
        const { value, done: doneReading } = await reader.read();
        done = doneReading;
        const chunk = decoder.decode(value, { stream: !done });
        streamedText += chunk;

        setChatMessages((prev) => {
          const updated = [...prev];
          if (updated.length > 0) {
            updated[updated.length - 1] = { sender: "ai", text: streamedText };
          }
          return updated;
        });
      }
    } catch (err: any) {
      console.error(err);
      setChatMessages((prev) => {
        const updated = [...prev];
        if (updated.length > 0) {
          updated[updated.length - 1] = {
            sender: "ai",
            text: `Error synthesizing answer: ${err.message || "Unknown error"}.`,
          };
        }
        return updated;
      });
    } finally {
      setChatSending(false);
    }
  };

  const fetchGaps = async () => {
    if (gapData) return;
    try {
      setGapsLoading(true);
      const data = await analysisApi.getGapAnalysis(projectId);
      setGapData(data);
    } catch (err) {
      // Not generated yet — safe to ignore
      setGapData(null);
    } finally {
      setGapsLoading(false);
    }
  };

  const generateGaps = async () => {
    try {
      setGapsLoading(true);
      const data = await analysisApi.generateGapAnalysis(projectId);
      setGapData(data);
    } catch (err: any) {
      alert(`Failed to analyze research gaps: ${err.message || "Unknown error"}`);
    } finally {
      setGapsLoading(false);
    }
  };

  const fetchReview = async () => {
    if (reviewData) return;
    try {
      setReviewLoading(true);
      const data = await analysisApi.getLiteratureReview(projectId);
      setReviewData(data);
    } catch (err) {
      setReviewData(null);
    } finally {
      setReviewLoading(false);
    }
  };

  const generateReview = async () => {
    try {
      setReviewLoading(true);
      const data = await analysisApi.generateLiteratureReview(projectId);
      setReviewData(data);
    } catch (err: any) {
      alert(`Failed to generate literature review: ${err.message || "Unknown error"}`);
    } finally {
      setReviewLoading(false);
    }
  };

  const copyReviewToClipboard = () => {
    if (!reviewData) return;
    const plainText = reviewData.sections
      .map((sec) => `## ${sec.heading}\n\n${sec.markdown_content}`)
      .join("\n\n");
    
    navigator.clipboard.writeText(`# ${reviewData.title}\n\n${plainText}`);
    setCopySuccess(true);
    setTimeout(() => setCopySuccess(false), 2000);
  };

  const searchArxiv = async (topicToSearch: string) => {
    const q = topicToSearch.trim();
    if (!q) return;
    try {
      setDiscoveryLoading(true);
      const results = await papersApi.discover(projectId, q);
      setCandidatePapers(results);
      setActivePapers(results.slice(0, 10));
      setNextCandidateIndex(10);
    } catch (err: any) {
      alert(`Failed to search arXiv: ${err.message || "Unknown error"}`);
    } finally {
      setDiscoveryLoading(false);
    }
  };

  const handleSwapPaper = (idx: number) => {
    if (candidatePapers.length <= activePapers.length) {
      alert("No additional candidate papers found to swap with. Try searching for a broader topic.");
      return;
    }
    // Ensure nextCandidateIndex stays in range (skip indices < activePapers.length if needed)
    let nextIdx = nextCandidateIndex;
    if (nextIdx < activePapers.length) nextIdx = activePapers.length;
    if (nextIdx >= candidatePapers.length) {
      alert("All alternate candidates have already been used.");
      return;
    }
    const paperToSwapIn = candidatePapers[nextIdx];
    
    setActivePapers((prev) => {
      const updated = [...prev];
      updated[idx] = paperToSwapIn;
      return updated;
    });

    setNextCandidateIndex(nextIdx + 1);
  };

  const handleImportDiscovery = async () => {
    if (activePapers.length === 0) return;
    try {
      setImportingLoading(true);
      await papersApi.importArxiv(projectId, activePapers);
      await fetchPapers(projectId);
      setActiveWorkspaceTab("papers");
    } catch (err: any) {
      alert(`Failed to import papers: ${err.message || "Unknown error"}`);
    } finally {
      setImportingLoading(false);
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
        <span style={{ color: "var(--text-secondary)", fontSize: 15 }}>Loading project...</span>
        <style>{`@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }`}</style>
      </div>
    );
  }

  if (!activeProject && !projectLoading) {
    return (
      <div style={{ textAlign: "center", paddingTop: 80 }}>
        <p style={{ color: "var(--text-secondary)", marginBottom: 16 }}>Project not found.</p>
        <Link href="/" style={{ color: "var(--accent)", textDecoration: "none", fontSize: 14 }}>
          ← Back to Dashboard
        </Link>
      </div>
    );
  }

  const project = activeProject;

  return (
    <div style={{ maxWidth: 1100 }}>
      {/* Breadcrumb */}
      <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 28 }}>
        <Link
          href="/"
          style={{
            display: "flex",
            alignItems: "center",
            gap: 4,
            fontSize: 13,
            color: "var(--text-muted)",
            textDecoration: "none",
            transition: "color 0.15s",
          }}
        >
          <ChevronLeft size={14} />
          Dashboard
        </Link>
        <span style={{ color: "var(--border-hover)", fontSize: 13 }}>/</span>
        <span style={{ fontSize: 13, color: "var(--text-secondary)" }}>
          {project?.title}
        </span>
      </div>

      {/* Project Header */}
      <div
        className="card"
        style={{
          padding: "28px 32px",
          marginBottom: 28,
          position: "relative",
          overflow: "hidden",
        }}
      >
        <div style={{ display: "flex", alignItems: "flex-start", gap: 16 }}>
          <div
            style={{
              width: 48,
              height: 48,
              background: "var(--accent-muted)",
              border: "1px solid var(--border-sidebar-active)",
              borderRadius: 12,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
            }}
          >
            <FileText size={22} color="var(--accent)" />
          </div>
          <div style={{ flex: 1 }}>
            <h1
              className="font-display"
              style={{ fontSize: 24, fontWeight: 800, color: "var(--text-primary)", marginBottom: 6 }}
            >
              {project?.title}
            </h1>
            <p style={{ fontSize: 14, color: "var(--text-secondary)", lineHeight: 1.6, maxWidth: 600 }}>
              {project?.topic}
            </p>
          </div>

          {/* Stats chips */}
          <div style={{ display: "flex", gap: 10, flexShrink: 0 }}>
            <div
              style={{
                padding: "8px 14px",
                background: "var(--accent-muted)",
                border: "1px solid var(--border-sidebar-active)",
                borderRadius: 8,
                textAlign: "center",
              }}
            >
              <p style={{ fontSize: 22, fontWeight: 700, color: "var(--accent)", lineHeight: 1 }}>
                {papers.length}
              </p>
              <p style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>Papers</p>
            </div>
            <div
              style={{
                padding: "8px 14px",
                background: "#ecfdf5",
                border: "1px solid #a7f3d0",
                borderRadius: 8,
                textAlign: "center",
              }}
            >
              <p style={{ fontSize: 22, fontWeight: 700, color: "#059669", lineHeight: 1 }}>
                {papers.filter((p) => p.status === "ready").length}
              </p>
              <p style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>Ready</p>
            </div>
          </div>
        </div>
      </div>

      {/* Tab Navigation */}
      <div
        style={{
          display: "flex",
          borderBottom: "1px solid var(--border)",
          gap: 4,
          marginBottom: 28,
        }}
      >
        {[
          { id: "papers", label: "Papers", icon: FileText },
          { id: "discover", label: "Auto Discovery", icon: Sparkles },
          { id: "chat", label: "Workspace Chat", icon: MessageSquare },
          { id: "gaps", label: "Research Gaps", icon: Compass },
          { id: "review", label: "Literature Review", icon: BookOpen },
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeWorkspaceTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => {
                setActiveWorkspaceTab(tab.id as any);
                if (tab.id === "gaps") fetchGaps();
                if (tab.id === "review") fetchReview();
                if (tab.id === "discover" && activePapers.length === 0 && (project?.topic || project?.title)) {
                  searchArxiv(project.topic || project.title);
                }
              }}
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
              {tab.id === "papers" && papers.length > 0 && (
                <span
                  style={{
                    padding: "2px 6px",
                    background: isActive ? "var(--accent-muted)" : "var(--border)",
                    borderRadius: 999,
                    fontSize: 10,
                    fontWeight: 600,
                    color: isActive ? "var(--accent)" : "var(--text-muted)",
                    marginLeft: 4,
                  }}
                >
                  {papers.length}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* --- TAB CONTENT --- */}

      {/* 1. PAPERS WORKSPACE */}
      {activeWorkspaceTab === "papers" && (
        <>
          {/* Upload section */}
          <div
            className="card"
            style={{
              marginBottom: 20,
              overflow: "hidden",
            }}
          >
            <button
              onClick={() => setShowUpload((v) => !v)}
              style={{
                width: "100%",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                padding: "16px 24px",
                background: "transparent",
                border: "none",
                cursor: "pointer",
                color: "var(--text-primary)",
              }}
              id="toggle-upload-btn"
            >
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                <Upload size={16} color="var(--accent)" />
                <span style={{ fontSize: 14, fontWeight: 600 }}>Upload Papers</span>
              </div>
              {showUpload ? (
                <ChevronUp size={16} color="var(--text-muted)" />
              ) : (
                <ChevronDown size={16} color="var(--text-muted)" />
              )}
            </button>
            {showUpload && (
              <div style={{ padding: "0 24px 24px" }}>
                <UploadDropzone
                  projectId={projectId}
                  onUploaded={() => fetchPapers(projectId)}
                />
              </div>
            )}
          </div>

          {/* Papers Table */}
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 14 }}>
              <Hash size={16} color="var(--text-muted)" />
              <h2 style={{ fontSize: 15, fontWeight: 600, color: "var(--text-primary)" }}>Papers</h2>
            </div>
            {papersLoading && papers.length === 0 ? (
              <div
                style={{
                  height: 120,
                  background: "var(--bg-card)",
                  border: "1px solid var(--border)",
                  borderRadius: 12,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 10,
                }}
              >
                <Loader2 size={18} color="var(--text-muted)" style={{ animation: "spin 1s linear infinite" }} />
                <span style={{ fontSize: 14, color: "var(--text-muted)" }}>Loading papers...</span>
              </div>
            ) : (
              <PapersTable projectId={projectId} papers={papers} />
            )}
          </div>
        </>
      )}

      {/* 2. WORKSPACE CHAT (CROSS-PAPER RAG) */}
      {activeWorkspaceTab === "chat" && (
        <div
          className="card"
          style={{
            height: 580,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
          }}
        >
          {/* Header info */}
          <div style={{ padding: "14px 24px", borderBottom: "1px solid var(--border)", background: "var(--bg-sidebar-hover)" }}>
            <span style={{ fontSize: 12, fontWeight: 500, color: "var(--text-muted)" }}>
              Retrieves and synthesizes findings across {papers.filter(p => p.status === "ready").length} ready papers in this workspace.
            </span>
          </div>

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
            {chatMessages.map((msg, idx) => (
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
                    background: msg.sender === "user" ? "var(--accent)" : "var(--bg-sidebar-hover)",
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
            {chatSending && chatMessages[chatMessages.length - 1]?.text === "" && (
              <div style={{ display: "flex", gap: 6, color: "var(--text-muted)", fontSize: 13, alignItems: "center" }}>
                <Loader2 size={13} style={{ animation: "spin 1s linear infinite" }} />
                Synthesizing answers across papers...
              </div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Input Form */}
          <form
            onSubmit={handleSendChatMessage}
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
              placeholder="Ask a question comparing methodologies, datasets, or results..."
              value={chatInput}
              onChange={(e) => setChatInput(e.target.value)}
              disabled={chatSending}
              style={{
                flex: 1,
                background: "#ffffff",
              }}
            />
            <button
              className="btn-primary"
              type="submit"
              disabled={!chatInput.trim() || chatSending}
              style={{
                padding: 0,
                width: 42,
                height: 40,
                justifyContent: "center",
                borderRadius: 10,
                cursor: !chatInput.trim() || chatSending ? "not-allowed" : "pointer",
                opacity: !chatInput.trim() || chatSending ? 0.5 : 1,
              }}
            >
              <Send size={15} />
            </button>
          </form>
        </div>
      )}

      {/* 3. RESEARCH GAPS ANALYSIS */}
      {activeWorkspaceTab === "gaps" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* Action Row */}
          {gapData && (
            <div style={{ display: "flex", justifyContent: "flex-end" }}>
              <button
                className="btn-ghost"
                onClick={generateGaps}
                disabled={gapsLoading}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "8px 16px" }}
              >
                {gapsLoading ? (
                  <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} />
                ) : (
                  <RefreshCw size={14} />
                )}
                Regenerate Gaps Analysis
              </button>
            </div>
          )}

          {gapsLoading && !gapData ? (
            <div
              className="card"
              style={{
                padding: "80px 24px",
                textAlign: "center",
              }}
            >
              <Loader2 size={36} color="var(--accent)" style={{ animation: "spin 1s linear infinite", margin: "0 auto 16px" }} />
              <h3 style={{ fontSize: 18, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                Running Cross-Paper Analysis
              </h3>
              <p style={{ fontSize: 14, color: "var(--text-secondary)", maxWidth: 420, margin: "0 auto" }}>
                Comparing methodologies, limitations, and future directions to synthesize open research challenges. This may take a few seconds...
              </p>
            </div>
          ) : !gapData ? (
            <div
              className="card"
              style={{
                padding: "80px 24px",
                textAlign: "center",
              }}
            >
              <div
                style={{
                  width: 64,
                  height: 64,
                  background: "var(--accent-muted)",
                  border: "1px solid var(--border-sidebar-active)",
                  borderRadius: 16,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  margin: "0 auto 20px",
                }}
              >
                <Compass size={28} color="var(--accent)" />
              </div>
              <h3 style={{ fontSize: 20, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                Identify Research Gaps
              </h3>
              <p style={{ fontSize: 14, color: "var(--text-secondary)", marginBottom: 24, maxWidth: 450, margin: "0 auto 24px" }}>
                Compare methodologies, datasets, limitations, and future directions cited across all ready papers to identify unexplored open directions.
              </p>
              <button
                className="btn-primary"
                onClick={generateGaps}
                disabled={papers.filter(p => p.status === "ready").length === 0}
                style={{ margin: "0 auto" }}
              >
                <Sparkles size={16} />
                Analyze Research Gaps
              </button>
              {papers.filter(p => p.status === "ready").length === 0 && (
                <p style={{ fontSize: 12, color: "var(--status-failed)", marginTop: 12 }}>
                  ⚠ You need to upload at least one paper that is processed (Ready) to run analysis.
                </p>
              )}
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
              {/* Trends Cards */}
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
                <div className="card-item blue">
                  <div className="card-header-tag blue">Methodology Trends</div>
                  <p className="card-content">{gapData.methodology_trends}</p>
                </div>
                <div className="card-item emerald">
                  <div className="card-header-tag emerald">Dataset Trends</div>
                  <p className="card-content">{gapData.dataset_trends}</p>
                </div>
              </div>

              {/* Identified Gaps */}
              <div>
                <h3 style={{ fontSize: 16, fontWeight: 700, color: "var(--text-primary)", marginBottom: 16 }}>
                  Identified Research Gaps
                </h3>
                <div style={{ display: "grid", gridTemplateColumns: "1fr", gap: 16 }}>
                  {gapData.gaps.map((gap, idx) => (
                    <div key={idx} className="card-item rose">
                      <div className="card-header-tag rose" style={{ fontSize: 12, fontWeight: 700 }}>Gap {idx + 1}: {gap.title}</div>
                      <p style={{ fontSize: 14, color: "var(--text-primary)", fontWeight: 500, marginTop: 4 }}>
                        {gap.description}
                      </p>
                      {gap.evidence && (
                        <div style={{ marginTop: 12, padding: "10px 14px", background: "var(--bg-base)", borderRadius: 8, fontSize: 13, color: "var(--text-secondary)" }}>
                          <strong style={{ color: "var(--text-primary)", fontWeight: 600 }}>Evidence in papers:</strong> {gap.evidence}
                        </div>
                      )}
                    </div>
                  ))}
                  {gapData.gaps.length === 0 && (
                    <p style={{ fontSize: 14, color: "var(--text-muted)", textAlign: "center", padding: 20 }}>
                      No specific research gaps identified by the model.
                    </p>
                  )}
                </div>
              </div>

              {/* Future Directions */}
              {gapData.unexplored_directions.length > 0 && (
                <div className="card-item purple">
                  <div className="card-header-tag purple">Recommended Future Directions</div>
                  <ul style={{ paddingLeft: 18, marginTop: 8, display: "flex", flexDirection: "column", gap: 8 }}>
                    {gapData.unexplored_directions.map((dir, idx) => (
                      <li key={idx} style={{ fontSize: 14, color: "var(--text-secondary)" }}>
                        {dir}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* 4. LITERATURE REVIEW SYNTHESIS */}
      {activeWorkspaceTab === "review" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* Action Row */}
          {reviewData && (
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 12 }}>
              <button
                className="btn-ghost"
                onClick={copyReviewToClipboard}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "8px 16px" }}
              >
                {copySuccess ? <Check size={14} color="#059669" /> : <Copy size={14} />}
                {copySuccess ? "Copied!" : "Copy Review"}
              </button>
              <button
                className="btn-ghost"
                onClick={generateReview}
                disabled={reviewLoading}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "8px 16px" }}
              >
                {reviewLoading ? (
                  <Loader2 size={14} style={{ animation: "spin 1s linear infinite" }} />
                ) : (
                  <RefreshCw size={14} />
                )}
                Regenerate Review
              </button>
            </div>
          )}

          {reviewLoading && !reviewData ? (
            <div
              className="card"
              style={{
                padding: "80px 24px",
                textAlign: "center",
              }}
            >
              <Loader2 size={36} color="var(--accent)" style={{ animation: "spin 1s linear infinite", margin: "0 auto 16px" }} />
              <h3 style={{ fontSize: 18, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                Synthesizing Literature Review
              </h3>
              <p style={{ fontSize: 14, color: "var(--text-secondary)", maxWidth: 420, margin: "0 auto" }}>
                Grouping findings, comparing methodologies, and drafting structured sections using Gemini. This may take a few seconds...
              </p>
            </div>
          ) : !reviewData ? (
            <div
              className="card"
              style={{
                padding: "80px 24px",
                textAlign: "center",
              }}
            >
              <div
                style={{
                  width: 64,
                  height: 64,
                  background: "var(--accent-muted)",
                  border: "1px solid var(--border-sidebar-active)",
                  borderRadius: 16,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  margin: "0 auto 20px",
                }}
              >
                <BookOpen size={28} color="var(--accent)" />
              </div>
              <h3 style={{ fontSize: 20, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                Synthesize Literature Review
              </h3>
              <p style={{ fontSize: 14, color: "var(--text-secondary)", marginBottom: 24, maxWidth: 450, margin: "0 auto 24px" }}>
                Generate a cohesive, publication-grade academic literature review summarizing and synthesizing methodologies and key results across all papers in this project.
              </p>
              <button
                className="btn-primary"
                onClick={generateReview}
                disabled={papers.filter(p => p.status === "ready").length === 0}
                style={{ margin: "0 auto" }}
              >
                <Sparkles size={16} />
                Synthesize Review
              </button>
              {papers.filter(p => p.status === "ready").length === 0 && (
                <p style={{ fontSize: 12, color: "var(--status-failed)", marginTop: 12 }}>
                  ⚠ You need to upload at least one paper that is processed (Ready) to generate a review.
                </p>
              )}
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
              <div className="card" style={{ padding: "28px 32px" }}>
                <h2 className="font-display" style={{ fontSize: 20, fontWeight: 800, color: "var(--text-primary)", marginBottom: 24, textAlign: "center" }}>
                  {reviewData.title}
                </h2>
                <div style={{ display: "flex", flexDirection: "column", gap: 28 }}>
                  {reviewData.sections.map((sec, idx) => (
                    <div key={idx}>
                      <h3 style={{ fontSize: 15, fontWeight: 700, color: "var(--accent)", marginBottom: 10 }}>
                        {sec.heading}
                      </h3>
                      <p style={{ fontSize: 14, color: "var(--text-secondary)", lineHeight: 1.7, whiteSpace: "pre-wrap" }}>
                        {sec.markdown_content}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 5. AUTO DISCOVERY WORKSPACE */}
      {activeWorkspaceTab === "discover" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
          {/* Search Card */}
          <div className="card" style={{ padding: "24px 32px" }}>
            <h2 className="font-display" style={{ fontSize: 18, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
              arXiv Auto Discovery
            </h2>
            <p style={{ fontSize: 13, color: "var(--text-secondary)", marginBottom: 20 }}>
              Search the arXiv repository to automatically discover, compare, and ingest relevant papers for your research topic.
            </p>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                searchArxiv(discoverTopic);
              }}
              style={{ display: "flex", gap: 12 }}
            >
              <input
                className="input"
                type="text"
                placeholder="Enter a topic or keywords (e.g. transformer models for climate forecasting)..."
                value={discoverTopic}
                onChange={(e) => setDiscoverTopic(e.target.value)}
                disabled={discoveryLoading || importingLoading}
                style={{ flex: 1, background: "#ffffff" }}
              />
              <button
                className="btn-primary"
                type="submit"
                disabled={discoveryLoading || importingLoading || !discoverTopic.trim()}
                style={{ display: "flex", alignItems: "center", gap: 8, padding: "0 24px", height: "40px" }}
              >
                {discoveryLoading ? (
                  <Loader2 size={16} style={{ animation: "spin 1s linear infinite" }} />
                ) : (
                  <Compass size={16} />
                )}
                Search arXiv
              </button>
            </form>
          </div>

          {/* Results List */}
          {discoveryLoading ? (
            <div className="card" style={{ padding: "80px 24px", textAlign: "center" }}>
              <Loader2 size={36} color="var(--accent)" style={{ animation: "spin 1s linear infinite", margin: "0 auto 16px" }} />
              <h3 style={{ fontSize: 16, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                Querying arXiv Repository...
              </h3>
              <p style={{ fontSize: 14, color: "var(--text-secondary)" }}>
                Fetching the most relevant research papers matching your query.
              </p>
            </div>
          ) : activePapers.length > 0 ? (
            <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
              {/* Header Action Bar */}
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                <span style={{ fontSize: 13, color: "var(--text-secondary)", fontWeight: 500 }}>
                  Found {candidatePapers.length} papers. Displaying 10 selected candidates.
                </span>
                <button
                  className="btn-primary"
                  onClick={handleImportDiscovery}
                  disabled={importingLoading}
                  style={{ display: "flex", alignItems: "center", gap: 8 }}
                >
                  {importingLoading ? (
                    <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} />
                  ) : (
                    <Upload size={15} />
                  )}
                  {importingLoading ? "Ingesting Papers..." : "Ingest Selected Papers"}
                </button>
              </div>

              {/* Papers Grid */}
              <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                {activePapers.map((paper, idx) => {
                  const isExpanded = expandedPaperIdx === idx;
                  return (
                    <div
                      key={idx}
                      className="card"
                      style={{
                        padding: "20px 24px",
                        position: "relative",
                        border: "1px solid var(--border)",
                        background: "var(--bg-card)",
                        borderRadius: 12,
                        transition: "box-shadow 0.15s ease",
                      }}
                    >
                      {/* Top Row: Title, Year, Action */}
                      <div style={{ display: "flex", justifyContent: "space-between", gap: 16, alignItems: "flex-start" }}>
                        <div style={{ flex: 1 }}>
                          <h3
                            style={{
                              fontSize: 15,
                              fontWeight: 700,
                              color: "var(--text-primary)",
                              lineHeight: 1.4,
                              cursor: "pointer",
                            }}
                            onClick={() => setExpandedPaperIdx(isExpanded ? null : idx)}
                          >
                            {idx + 1}. {paper.title}
                          </h3>
                          <p style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 6 }}>
                            {paper.authors.join(", ")} {paper.year ? `• ${paper.year}` : ""}
                          </p>
                        </div>

                        {/* Control buttons */}
                        <div style={{ display: "flex", gap: 8, flexShrink: 0 }}>
                          <button
                            className="btn-ghost"
                            onClick={() => handleSwapPaper(idx)}
                            style={{
                              fontSize: 12,
                              padding: "6px 12px",
                              display: "flex",
                              alignItems: "center",
                              gap: 6,
                              borderColor: "var(--border)",
                              borderRadius: 8,
                            }}
                            title="Swap this paper with another search result"
                          >
                            <RefreshCw size={13} />
                            Swap Paper
                          </button>
                          <button
                            className="btn-ghost"
                            onClick={() => setExpandedPaperIdx(isExpanded ? null : idx)}
                            style={{ padding: "6px 10px", borderRadius: 8 }}
                          >
                            {isExpanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                          </button>
                        </div>
                      </div>

                      {/* Abstract / Summary */}
                      {isExpanded ? (
                        <div
                          style={{
                            marginTop: 14,
                            paddingTop: 14,
                            borderTop: "1px solid var(--border)",
                            fontSize: 13,
                            color: "var(--text-secondary)",
                            lineHeight: 1.6,
                          }}
                        >
                          <strong style={{ color: "var(--text-primary)" }}>Abstract:</strong> {paper.summary}
                        </div>
                      ) : (
                        <div
                          onClick={() => setExpandedPaperIdx(idx)}
                          style={{
                            marginTop: 10,
                            fontSize: 13,
                            color: "var(--text-muted)",
                            lineHeight: 1.5,
                            cursor: "pointer",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            display: "-webkit-box",
                            WebkitLineClamp: 2,
                            WebkitBoxOrient: "vertical",
                          }}
                        >
                          {paper.summary}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            <div
              className="card"
              style={{
                padding: "60px 24px",
                textAlign: "center",
              }}
            >
              <div
                style={{
                  width: 56,
                  height: 56,
                  background: "var(--accent-muted)",
                  borderRadius: 14,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                  margin: "0 auto 16px",
                }}
              >
                <Compass size={24} color="var(--accent)" />
              </div>
              <h3 style={{ fontSize: 16, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}>
                No Papers Discovered Yet
              </h3>
              <p style={{ fontSize: 13, color: "var(--text-secondary)", maxWidth: 380, margin: "0 auto" }}>
                Enter your research topic in the search bar above to fetch and rotate papers from arXiv automatically.
              </p>
            </div>
          )}
        </div>
      )}

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}

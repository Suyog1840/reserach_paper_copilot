"use client";

import { useEffect } from "react";
import Link from "next/link";
import { FileText, RefreshCw, Trash2, ExternalLink } from "lucide-react";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { usePaperStore } from "@/stores/usePaperStore";
import { formatDate } from "@/lib/utils";
import type { Paper } from "@/types";

interface Props {
  projectId: string;
  papers: Paper[];
}

export function PapersTable({ projectId, papers }: Props) {
  const { deletePaper, refreshPaperStatus } = usePaperStore();

  // Auto-refresh status for papers that are processing
  useEffect(() => {
    const processingPapers = papers.filter(
      (p) => p.status === "uploaded" || p.status === "processing",
    );
    if (processingPapers.length === 0) return;

    const interval = setInterval(() => {
      processingPapers.forEach((p) => {
        refreshPaperStatus(projectId, p.id);
      });
    }, 3000);

    return () => clearInterval(interval);
  }, [papers, projectId, refreshPaperStatus]);

  if (papers.length === 0) {
    return (
      <div
        className="card"
        style={{
          padding: "48px 24px",
          textAlign: "center",
        }}
      >
        <FileText size={32} color="var(--text-muted)" style={{ margin: "0 auto 12px" }} />
        <p style={{ fontSize: 15, color: "var(--text-secondary)", fontWeight: 500 }}>
          No papers yet
        </p>
        <p style={{ fontSize: 13, color: "var(--text-muted)", marginTop: 4 }}>
          Upload PDFs above to get started
        </p>
      </div>
    );
  }

  return (
    <div
      className="card"
      style={{
        overflow: "hidden",
      }}
    >
      <table className="data-table">
        <thead>
          <tr>
            <th>Paper</th>
            <th>Authors</th>
            <th>Year</th>
            <th>Journal</th>
            <th>Status</th>
            <th>Added</th>
            <th style={{ width: 80 }}></th>
          </tr>
        </thead>
        <tbody>
          {papers.map((paper) => (
            <tr key={paper.id}>
              {/* Title */}
              <td style={{ maxWidth: 260 }}>
                <div style={{ display: "flex", alignItems: "flex-start", gap: 10 }}>
                  <FileText
                    size={14}
                    color="var(--accent)"
                    style={{ flexShrink: 0, marginTop: 1 }}
                  />
                  {paper.status === "ready" ? (
                    <Link
                      href={`/projects/${projectId}/papers/${paper.id}`}
                      style={{
                        color: "var(--accent)",
                        fontWeight: 600,
                        textDecoration: "none",
                        display: "-webkit-box",
                        WebkitLineClamp: 2,
                        WebkitBoxOrient: "vertical",
                        overflow: "hidden",
                      }}
                      className="hover-underline"
                    >
                      {paper.title ?? paper.pdf_path.split("/").pop() ?? "Untitled"}
                    </Link>
                  ) : (
                    <span
                      style={{
                        color: "var(--text-primary)",
                        fontWeight: 500,
                        display: "-webkit-box",
                        WebkitLineClamp: 2,
                        WebkitBoxOrient: "vertical",
                        overflow: "hidden",
                      }}
                    >
                      {paper.title ?? paper.pdf_path.split("/").pop() ?? "Untitled"}
                    </span>
                  )}
                </div>
              </td>

              {/* Authors */}
              <td style={{ maxWidth: 160 }}>
                <span
                  style={{
                    display: "-webkit-box",
                    WebkitLineClamp: 1,
                    WebkitBoxOrient: "vertical",
                    overflow: "hidden",
                    fontSize: 13,
                  }}
                >
                  {paper.authors?.join(", ") ?? "—"}
                </span>
              </td>

              {/* Year */}
              <td style={{ fontSize: 13 }}>{paper.year ?? "—"}</td>

              {/* Journal */}
              <td style={{ fontSize: 13, maxWidth: 140 }}>
                <span
                  style={{
                    display: "-webkit-box",
                    WebkitLineClamp: 1,
                    WebkitBoxOrient: "vertical",
                    overflow: "hidden",
                  }}
                >
                  {paper.journal ?? paper.conference ?? "—"}
                </span>
              </td>

              {/* Status */}
              <td>
                <StatusBadge status={paper.status} />
              </td>

              {/* Added */}
              <td style={{ fontSize: 12, color: "var(--text-muted)", whiteSpace: "nowrap" }}>
                {formatDate(paper.created_at)}
              </td>

              {/* Actions */}
              <td>
                <div style={{ display: "flex", gap: 4 }}>
                  {(paper.status === "uploaded" || paper.status === "processing") && (
                    <button
                      onClick={() => refreshPaperStatus(projectId, paper.id)}
                      title="Refresh status"
                      style={{
                        background: "transparent",
                        border: "none",
                        cursor: "pointer",
                        color: "var(--text-muted)",
                        padding: 6,
                        borderRadius: 6,
                      }}
                    >
                      <RefreshCw size={13} />
                    </button>
                  )}
                  <button
                    onClick={() => {
                      if (confirm("Delete this paper?")) {
                        deletePaper(projectId, paper.id);
                      }
                    }}
                    title="Delete paper"
                    style={{
                      background: "transparent",
                      border: "none",
                      cursor: "pointer",
                      color: "var(--text-muted)",
                      padding: 6,
                      borderRadius: 6,
                    }}
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

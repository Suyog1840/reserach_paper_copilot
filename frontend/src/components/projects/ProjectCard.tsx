"use client";

import Link from "next/link";
import { FileText, Calendar, ArrowRight, Trash2 } from "lucide-react";
import { formatRelativeTime } from "@/lib/utils";
import type { ProjectListItem } from "@/types";

interface Props {
  project: ProjectListItem;
  onDelete?: (id: string) => void;
}

export function ProjectCard({ project, onDelete }: Props) {
  return (
    <div
      className="card"
      style={{ padding: "24px", position: "relative", overflow: "hidden" }}
    >
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 12 }}>
        <h3
          className="font-display"
          style={{
            fontSize: 16,
            fontWeight: 700,
            color: "var(--text-primary)",
            lineHeight: 1.3,
            flex: 1,
            marginRight: 8,
          }}
        >
          {project.title}
        </h3>
        {onDelete && (
          <button
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              if (confirm(`Delete "${project.title}"? This cannot be undone.`)) {
                onDelete(project.id);
              }
            }}
            style={{
              background: "transparent",
              border: "none",
              cursor: "pointer",
              color: "var(--text-muted)",
              padding: 4,
              borderRadius: 6,
              transition: "color 0.15s ease",
              flexShrink: 0,
            }}
            title="Delete project"
          >
            <Trash2 size={14} />
          </button>
        )}
      </div>

      {/* Topic */}
      <p
        style={{
          fontSize: 13,
          color: "var(--text-secondary)",
          lineHeight: 1.5,
          marginBottom: 20,
          display: "-webkit-box",
          WebkitLineClamp: 2,
          WebkitBoxOrient: "vertical",
          overflow: "hidden",
        }}
      >
        {project.topic}
      </p>

      {/* Meta */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <FileText size={13} color="var(--text-muted)" />
            <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
              {project.paper_count} paper{project.paper_count !== 1 ? "s" : ""}
            </span>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <Calendar size={13} color="var(--text-muted)" />
            <span style={{ fontSize: 12, color: "var(--text-muted)" }}>
              {formatRelativeTime(project.created_at)}
            </span>
          </div>
        </div>

        <Link
          href={`/projects/${project.id}`}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 4,
            fontSize: 12,
            fontWeight: 500,
            color: "var(--accent)",
            textDecoration: "none",
            transition: "gap 0.15s ease",
          }}
        >
          Open <ArrowRight size={13} />
        </Link>
      </div>
    </div>
  );
}

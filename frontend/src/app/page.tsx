"use client";

import { useEffect, useState } from "react";
import { Plus, Search, Beaker, ArrowUpRight, BookOpen } from "lucide-react";
import { useProjectStore } from "@/stores/useProjectStore";
import { ProjectCard } from "@/components/projects/ProjectCard";
import { CreateProjectModal } from "@/components/projects/CreateProjectModal";
import { useRouter } from "next/navigation";
import type { Project } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const { projects, isLoading, error, fetchProjects, deleteProject } = useProjectStore();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const filteredProjects = projects.filter(
    (p) =>
      p.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      p.topic.toLowerCase().includes(searchQuery.toLowerCase()),
  );

  const handleCreated = (project: Project) => {
    setShowCreateModal(false);
    router.push(`/projects/${project.id}`);
  };

  return (
    <div style={{ maxWidth: 1100 }}>
      {/* Header */}
      <div style={{ marginBottom: 40 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 8 }}>
          <h1
            className="font-display"
            style={{ fontSize: 36, fontWeight: 800, lineHeight: 1.1, color: "var(--text-primary)" }}
          >
            Research <span style={{ color: "var(--accent)" }}>Copilot</span>
          </h1>
          <span
            style={{
              padding: "4px 10px",
              background: "var(--accent-muted)",
              border: "1px solid var(--border-sidebar-active)",
              borderRadius: 999,
              fontSize: 11,
              fontWeight: 600,
              color: "var(--accent)",
              letterSpacing: "0.04em",
            }}
          >
            BETA
          </span>
        </div>
        <p style={{ fontSize: 16, color: "var(--text-secondary)", maxWidth: 520 }}>
          Your AI-powered research workspace. Upload papers, extract insights,
          identify gaps, and generate literature reviews.
        </p>
      </div>

      {/* Stats row */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 16,
          marginBottom: 40,
        }}
      >
        {[
          {
            label: "Projects",
            value: projects.length,
            icon: Beaker,
            color: "var(--accent)",
            bg: "var(--accent-muted)",
            borderColor: "var(--border-sidebar-active)",
          },
          {
            label: "Papers",
            value: projects.reduce((acc, p) => acc + p.paper_count, 0),
            icon: BookOpen,
            color: "#059669",
            bg: "#ecfdf5",
            borderColor: "#a7f3d0",
          },
          {
            label: "Ready",
            value: projects.filter((p) => p.paper_count > 0).length,
            icon: ArrowUpRight,
            color: "#d97706",
            bg: "#fffbeb",
            borderColor: "#fde68a",
          },
        ].map(({ label, value, icon: Icon, color, bg, borderColor }) => (
          <div
            key={label}
            className="card"
            style={{
              padding: "20px 24px",
              display: "flex",
              alignItems: "center",
              gap: 16,
            }}
          >
            <div
              style={{
                width: 40,
                height: 40,
                borderRadius: 10,
                background: bg,
                border: `1px solid ${borderColor}`,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0,
              }}
            >
              <Icon size={18} color={color} />
            </div>
            <div>
              <p style={{ fontSize: 26, fontWeight: 700, color: "var(--text-primary)", lineHeight: 1.1 }}>
                {value}
              </p>
              <p style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 2 }}>{label}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Toolbar */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          marginBottom: 20,
          gap: 12,
        }}
      >
        <div style={{ position: "relative", flex: 1, maxWidth: 360 }}>
          <Search
            size={15}
            color="var(--text-muted)"
            style={{ position: "absolute", left: 12, top: "50%", transform: "translateY(-50%)" }}
          />
          <input
            className="input"
            type="text"
            placeholder="Search projects..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{ paddingLeft: 36 }}
            id="search-projects"
          />
        </div>

        <button
          className="btn-primary"
          onClick={() => setShowCreateModal(true)}
          id="create-project-btn"
        >
          <Plus size={16} />
          New Project
        </button>
      </div>

      {/* Project grid */}
      {isLoading && projects.length === 0 ? (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))",
            gap: 16,
          }}
        >
          {[1, 2, 3].map((i) => (
            <div
              key={i}
              style={{
                height: 160,
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: 12,
                animation: "pulse 1.5s ease infinite",
                opacity: 0.6,
              }}
            />
          ))}
        </div>
      ) : filteredProjects.length === 0 ? (
        <div
          style={{
            padding: "80px 24px",
            textAlign: "center",
            background: "var(--bg-card)",
            border: "1px dashed var(--border-hover)",
            borderRadius: 16,
          }}
        >
          {/* Decorative icon */}
          <div
            style={{
              width: 64,
              height: 64,
              background: "var(--accent-muted)",
              border: "1px solid rgba(99,102,241,0.25)",
              borderRadius: 16,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              margin: "0 auto 20px",
            }}
          >
            <Beaker size={28} color="var(--accent)" />
          </div>
          <h3
            className="font-display"
            style={{ fontSize: 20, fontWeight: 700, color: "var(--text-primary)", marginBottom: 8 }}
          >
            {searchQuery ? "No projects match your search" : "Start your first project"}
          </h3>
          <p style={{ fontSize: 14, color: "var(--text-secondary)", marginBottom: 24, maxWidth: 380, margin: "0 auto 24px" }}>
            {searchQuery
              ? "Try a different search term"
              : "Create a research workspace and upload your papers to unlock AI-powered analysis."}
          </p>
          {!searchQuery && (
            <button
              className="btn-primary"
              onClick={() => setShowCreateModal(true)}
              style={{ margin: "0 auto" }}
            >
              <Plus size={16} />
              Create Your First Project
            </button>
          )}
        </div>
      ) : (
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))",
            gap: 16,
          }}
        >
          {filteredProjects.map((project) => (
            <ProjectCard
              key={project.id}
              project={project}
              onDelete={deleteProject}
            />
          ))}
        </div>
      )}

      {/* Errors */}
      {error && (
        <div
          style={{
            marginTop: 20,
            padding: "12px 16px",
            background: "rgba(239,68,68,0.08)",
            border: "1px solid rgba(239,68,68,0.20)",
            borderRadius: 8,
            color: "#f87171",
            fontSize: 13,
          }}
        >
          ⚠ {error} — Make sure the backend is running on port 8000.
        </div>
      )}

      {/* Create modal */}
      {showCreateModal && (
        <CreateProjectModal
          onClose={() => setShowCreateModal(false)}
          onCreated={handleCreated}
        />
      )}

      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 0.6; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  );
}

"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, FlaskConical, BookOpen, Settings } from "lucide-react";

const navItems = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  // Future phases will add nav items here:
  // { href: "/projects", label: "Projects", icon: FolderOpen },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div style={{ marginBottom: "32px", padding: "0 8px" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <div
            style={{
              width: 32,
              height: 32,
              background: "var(--accent)",
              borderRadius: 8,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              flexShrink: 0,
            }}
          >
            <FlaskConical size={18} color="white" />
          </div>
          <div>
            <p
              className="font-display"
              style={{ fontSize: 14, fontWeight: 700, color: "var(--text-sidebar-primary)", lineHeight: 1.2 }}
            >
              Research
            </p>
            <p
              className="gradient-text font-display"
              style={{ fontSize: 14, fontWeight: 700, lineHeight: 1.2 }}
            >
              Copilot
            </p>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav style={{ flex: 1 }}>
        <p
          style={{
            fontSize: 10,
            fontWeight: 600,
            textTransform: "uppercase",
            letterSpacing: "0.08em",
            color: "var(--text-sidebar-muted)",
            padding: "0 12px",
            marginBottom: 10,
          }}
        >
          Navigation
        </p>
        {navItems.map(({ href, label, icon: Icon }) => {
          const isActive = pathname === href;
          return (
            <Link
              key={href}
              href={href}
              className={`sidebar-link ${isActive ? "active" : ""}`}
              style={{
                display: "flex",
                alignItems: "center",
                gap: "10px",
                padding: "10px 14px",
                borderRadius: "12px",
                marginBottom: "4px",
                fontSize: "14px",
                fontWeight: isActive ? 600 : 500,
                color: isActive ? "var(--accent)" : "var(--text-sidebar-secondary)",
                background: isActive ? "var(--bg-sidebar-active)" : "transparent",
                border: isActive ? "1px solid var(--border-sidebar-active)" : "1px solid transparent",
                textDecoration: "none",
                transition: "all 0.2s ease",
              }}
            >
              <Icon
                size={16}
                color={isActive ? "var(--accent)" : "var(--text-sidebar-muted)"}
              />
              {label}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div
        style={{
          padding: "12px 8px 0",
          borderTop: "1px solid var(--border-sidebar)",
          display: "flex",
          alignItems: "center",
          gap: 8,
        }}
      >
        <BookOpen size={14} color="var(--text-sidebar-muted)" />
        <span style={{ fontSize: 12, color: "var(--text-sidebar-muted)" }}>Phase 1 — MVP</span>
      </div>
    </aside>
  );
}

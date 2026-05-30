import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/layout/Sidebar";
import { AppProviders } from "@/components/layout/AppProviders";

export const metadata: Metadata = {
  title: {
    default: "Research Copilot",
    template: "%s | Research Copilot",
  },
  description:
    "AI-powered multi-agent research assistant. Analyze papers, identify gaps, and generate literature reviews.",
  keywords: ["research", "AI", "literature review", "paper analysis", "research gaps"],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
      </head>
      <body>
        <AppProviders>
          <div style={{ display: "flex", minHeight: "100vh", position: "relative", backgroundColor: "var(--bg-base)" }}>
            <Sidebar />
            <main className="main-content" style={{ flex: 1, position: "relative", zIndex: 1 }}>
              {children}
            </main>
          </div>
        </AppProviders>
      </body>
    </html>
  );
}

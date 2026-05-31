/**
 * Shared TypeScript types for the Research Copilot frontend.
 * Mirrors the Pydantic schemas from the backend API.
 */

// ── Project ───────────────────────────────────────────────────────────────────

export interface Project {
  id: string;
  title: string;
  topic: string;
  created_at: string;
  updated_at: string;
  paper_count: number;
}

export interface ProjectListItem {
  id: string;
  title: string;
  topic: string;
  created_at: string;
  paper_count: number;
}

export interface CreateProjectPayload {
  title: string;
  topic: string;
}

// ── Paper ─────────────────────────────────────────────────────────────────────

export type PaperStatus = "uploaded" | "processing" | "ready" | "failed";

export interface Paper {
  id: string;
  project_id: string;
  title: string | null;
  authors: string[] | null;
  year: number | null;
  journal: string | null;
  conference: string | null;
  doi: string | null;
  pdf_path: string;
  status: PaperStatus;
  created_at: string;
}

export interface PaperMetadata {
  id: string;
  paper_id: string;
  datasets: string[] | null;
  methods: string[] | null;
  keywords: string[] | null;
}

export interface Summary {
  id: string;
  paper_id: string;
  problem: string | null;
  methodology: string | null;
  dataset: string | null;
  results: string | null;
  limitations: string | null;
  future_work: string | null;
  generated_at: string;
}

export interface PaperDetail extends Paper {
  metadata: PaperMetadata | null;
  summary: Summary | null;
}

export interface PaperStatusResponse {
  paper_id: string;
  status: PaperStatus;
}

// ── API Errors ────────────────────────────────────────────────────────────────

export interface ApiError {
  error: string;
  detail: string | null;
  path: string;
}

// ── Analysis & Synthesis ──────────────────────────────────────────────────────

export interface GapItem {
  title: string;
  description: string;
  evidence: string;
}

export interface GapAnalysis {
  project_id: string;
  methodology_trends: string;
  dataset_trends: string;
  gaps: GapItem[];
  unexplored_directions: string[];
  generated_at: string;
}

export interface ReviewSection {
  heading: string;
  markdown_content: string;
}

export interface LiteratureReview {
  project_id: string;
  title: string;
  sections: ReviewSection[];
  generated_at: string;
}

export interface ArxivDiscoveredPaper {
  arxiv_id: string;
  title: string;
  summary: string;
  authors: string[];
  year: number | null;
  pdf_url: string;
}


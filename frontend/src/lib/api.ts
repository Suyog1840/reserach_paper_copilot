/**
 * Typed API client for the Research Copilot backend.
 *
 * All methods are async and throw ApiClientError on non-2xx responses.
 * This is the single place to change if the base URL or auth headers change.
 */
import type {
  ApiError,
  CreateProjectPayload,
  Paper,
  PaperDetail,
  PaperStatusResponse,
  Project,
  ProjectListItem,
  GapAnalysis,
  LiteratureReview,
  ArxivDiscoveredPaper,
} from "@/types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// ── Error ──────────────────────────────────────────────────────────────────────

export class ApiClientError extends Error {
  public readonly status: number;
  public readonly apiError: ApiError | null;

  constructor(status: number, message: string, apiError: ApiError | null = null) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.apiError = apiError;
  }
}

// ── Internal fetch helper ──────────────────────────────────────────────────────

async function request<T>(
  path: string,
  init?: RequestInit,
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...init?.headers },
    ...init,
  });

  if (!res.ok) {
    let apiError: ApiError | null = null;
    try {
      apiError = (await res.json()) as ApiError;
    } catch {
      // non-JSON error body
    }
    throw new ApiClientError(
      res.status,
      apiError?.error ?? `HTTP ${res.status}`,
      apiError,
    );
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

// ── Projects ───────────────────────────────────────────────────────────────────

export const projectsApi = {
  list: (): Promise<ProjectListItem[]> => request("/projects"),

  get: (id: string): Promise<Project> => request(`/projects/${id}`),

  create: (payload: CreateProjectPayload): Promise<Project> =>
    request("/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  update: (
    id: string,
    payload: Partial<CreateProjectPayload>,
  ): Promise<Project> =>
    request(`/projects/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  delete: (id: string): Promise<void> =>
    request(`/projects/${id}`, { method: "DELETE" }),
};

// ── Papers ─────────────────────────────────────────────────────────────────────

export const papersApi = {
  list: (projectId: string): Promise<Paper[]> =>
    request(`/projects/${projectId}/papers`),

  get: (projectId: string, paperId: string): Promise<PaperDetail> =>
    request(`/projects/${projectId}/papers/${paperId}`),

  getStatus: (
    projectId: string,
    paperId: string,
  ): Promise<PaperStatusResponse> =>
    request(`/projects/${projectId}/papers/${paperId}/status`),

  upload: async (projectId: string, files: File[]): Promise<Paper[]> => {
    const formData = new FormData();
    files.forEach((f) => formData.append("files", f));

    const url = `${API_BASE}/projects/${projectId}/papers`;
    const res = await fetch(url, { method: "POST", body: formData });

    if (!res.ok) {
      let apiError: ApiError | null = null;
      try {
        apiError = (await res.json()) as ApiError;
      } catch {}
      throw new ApiClientError(
        res.status,
        apiError?.error ?? `HTTP ${res.status}`,
        apiError,
      );
    }
    return res.json() as Promise<Paper[]>;
  },

  delete: (projectId: string, paperId: string): Promise<void> =>
    request(`/projects/${projectId}/papers/${paperId}`, { method: "DELETE" }),

  discover: (projectId: string, topic: string): Promise<ArxivDiscoveredPaper[]> =>
    request(`/projects/${projectId}/papers/discover?topic=${encodeURIComponent(topic)}`),

  importArxiv: (
    projectId: string,
    papers: ArxivDiscoveredPaper[],
  ): Promise<Paper[]> =>
    request(`/projects/${projectId}/papers/import-arxiv`, {
      method: "POST",
      body: JSON.stringify({ papers }),
    }),
};

// ── Analysis & Synthesis ──────────────────────────────────────────────────────

export const analysisApi = {
  getGapAnalysis: (projectId: string): Promise<GapAnalysis> =>
    request(`/projects/${projectId}/gap-analysis`),

  generateGapAnalysis: (projectId: string): Promise<GapAnalysis> =>
    request(`/projects/${projectId}/gap-analysis`, { method: "POST" }),

  getLiteratureReview: (projectId: string): Promise<LiteratureReview> =>
    request(`/projects/${projectId}/literature-review`),

  generateLiteratureReview: (projectId: string): Promise<LiteratureReview> =>
    request(`/projects/${projectId}/literature-review`, { method: "POST" }),
};

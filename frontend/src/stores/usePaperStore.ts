/**
 * Zustand store for paper state within a project.
 */
import { create } from "zustand";
import { papersApi } from "@/lib/api";
import type { Paper } from "@/types";

interface PaperState {
  papers: Paper[];
  isLoading: boolean;
  isUploading: boolean;
  error: string | null;

  // Actions
  fetchPapers: (projectId: string) => Promise<void>;
  uploadPapers: (projectId: string, files: File[]) => Promise<void>;
  deletePaper: (projectId: string, paperId: string) => Promise<void>;
  refreshPaperStatus: (projectId: string, paperId: string) => Promise<void>;
  clearError: () => void;
}

export const usePaperStore = create<PaperState>((set, get) => ({
  papers: [],
  isLoading: false,
  isUploading: false,
  error: null,

  fetchPapers: async (projectId: string) => {
    set({ isLoading: true, error: null });
    try {
      const papers = await papersApi.list(projectId);
      set({ papers, isLoading: false });
    } catch (err) {
      set({ error: String(err), isLoading: false });
    }
  },

  uploadPapers: async (projectId: string, files: File[]) => {
    set({ isUploading: true, error: null });
    try {
      const newPapers = await papersApi.upload(projectId, files);
      set((state) => ({
        papers: [...state.papers, ...newPapers],
        isUploading: false,
      }));
    } catch (err) {
      set({ error: String(err), isUploading: false });
      throw err;
    }
  },

  deletePaper: async (projectId: string, paperId: string) => {
    await papersApi.delete(projectId, paperId);
    set((state) => ({
      papers: state.papers.filter((p) => p.id !== paperId),
    }));
  },

  refreshPaperStatus: async (projectId: string, paperId: string) => {
    try {
      const { status } = await papersApi.getStatus(projectId, paperId);
      set((state) => ({
        papers: state.papers.map((p) =>
          p.id === paperId ? { ...p, status } : p,
        ),
      }));
    } catch {
      // Silently fail status refresh
    }
  },

  clearError: () => set({ error: null }),
}));

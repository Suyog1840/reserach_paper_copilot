/**
 * Zustand store for project state.
 * Manages the list of projects and the currently active project.
 */
import { create } from "zustand";
import { projectsApi } from "@/lib/api";
import type { CreateProjectPayload, Project, ProjectListItem } from "@/types";

interface ProjectState {
  projects: ProjectListItem[];
  activeProject: Project | null;
  isLoading: boolean;
  error: string | null;

  // Actions
  fetchProjects: () => Promise<void>;
  fetchProject: (id: string) => Promise<void>;
  createProject: (payload: CreateProjectPayload) => Promise<Project>;
  deleteProject: (id: string) => Promise<void>;
  clearError: () => void;
}

export const useProjectStore = create<ProjectState>((set, get) => ({
  projects: [],
  activeProject: null,
  isLoading: false,
  error: null,

  fetchProjects: async () => {
    set({ isLoading: true, error: null });
    try {
      const projects = await projectsApi.list();
      set({ projects, isLoading: false });
    } catch (err) {
      set({ error: String(err), isLoading: false });
    }
  },

  fetchProject: async (id: string) => {
    set({ isLoading: true, error: null });
    try {
      const project = await projectsApi.get(id);
      set({ activeProject: project, isLoading: false });
    } catch (err) {
      set({ error: String(err), isLoading: false });
    }
  },

  createProject: async (payload: CreateProjectPayload): Promise<Project> => {
    const project = await projectsApi.create(payload);
    // Optimistically prepend to list
    const listItem = {
      id: project.id,
      title: project.title,
      topic: project.topic,
      created_at: project.created_at,
      paper_count: 0,
    };
    set((state) => ({ projects: [listItem, ...state.projects] }));
    return project;
  },

  deleteProject: async (id: string) => {
    await projectsApi.delete(id);
    set((state) => ({
      projects: state.projects.filter((p) => p.id !== id),
      activeProject:
        state.activeProject?.id === id ? null : state.activeProject,
    }));
  },

  clearError: () => set({ error: null }),
}));

import { create } from 'zustand';
import * as api from '../api';

const useStore = create((set, get) => ({
  // Auth
  user: null,
  token: localStorage.getItem('token'),
  isAuthenticated: !!localStorage.getItem('token'),

  login: async (email, password) => {
    const { data } = await api.login({ email, password });
    localStorage.setItem('token', data.access_token);
    set({ user: data.user, token: data.access_token, isAuthenticated: true });
  },

  register: async (username, email, password) => {
    await api.register({ username, email, password });
    await get().login(email, password);
  },

  logout: () => {
    localStorage.removeItem('token');
    set({ user: null, token: null, isAuthenticated: false });
  },

  fetchUser: async () => {
    try {
      const { data } = await api.getMe();
      set({ user: data, isAuthenticated: true });
    } catch {
      get().logout();
    }
  },

  // Gallery
  images: [],
  galleryMeta: { total: 0, page: 1, total_pages: 0 },
  galleryLoading: false,

  fetchGallery: async (params = {}) => {
    set({ galleryLoading: true });
    try {
      const { data } = await api.getGallery(params);
      set({ images: data.images, galleryMeta: { total: data.total, page: data.page, total_pages: data.total_pages } });
    } finally {
      set({ galleryLoading: false });
    }
  },

  // Generation
  generating: false,
  generatedImages: [],

  generate: async (payload) => {
    set({ generating: true, generatedImages: [] });
    try {
      const { data } = await api.generateImage(payload);
      set({ generatedImages: data.images });
      return data.images;
    } finally {
      set({ generating: false });
    }
  },

  // Collections
  collections: [],
  fetchCollections: async () => {
    const { data } = await api.getCollections();
    set({ collections: data });
  },

  // Templates
  templates: [],
  fetchTemplates: async () => {
    const { data } = await api.getTemplates();
    set({ templates: data });
  },

  // Styles
  styles: [],
  fetchStyles: async () => {
    const { data } = await api.getStyles();
    set({ styles: data });
  },

  // Stats
  stats: null,
  fetchStats: async () => {
    const { data } = await api.getStats();
    set({ stats: data });
  },

  // UI
  sidebarOpen: true,
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
  selectedImages: [],
  toggleSelect: (id) => set((s) => ({
    selectedImages: s.selectedImages.includes(id)
      ? s.selectedImages.filter((i) => i !== id)
      : [...s.selectedImages, id],
  })),
  clearSelection: () => set({ selectedImages: [] }),
}));

export default useStore;

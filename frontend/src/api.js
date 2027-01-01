import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

// Auth
export const register = (data) => api.post('/auth/register', data);
export const login = (data) => api.post('/auth/login', data);
export const getMe = () => api.get('/auth/me');

// Generation
export const generateImage = (data) => api.post('/generate', data);
export const createVariation = (data) => api.post('/generate/variation', data);
export const inpaintImage = (data) => api.post('/generate/inpaint', data);
export const upscaleImage = (data) => api.post('/generate/upscale', data);

// Editing
export const editImage = (imageId, data) => api.post(`/images/${imageId}/edit`, data);
export const getEditHistory = (imageId) => api.get(`/images/${imageId}/history`);
export const getImageLineage = (imageId) => api.get(`/images/${imageId}/lineage`);

// Upload
export const uploadImage = (formData) => api.post('/upload', formData, {
  headers: { 'Content-Type': 'multipart/form-data' },
});

// Gallery
export const getGallery = (params) => api.get('/gallery', { params });
export const getImage = (id) => api.get(`/images/${id}`);
export const toggleFavorite = (id) => api.post(`/images/${id}/favorite`);
export const togglePublic = (id) => api.post(`/images/${id}/public`);
export const updateTags = (id, tags) => api.put(`/images/${id}/tags`, tags);
export const deleteImage = (id) => api.delete(`/images/${id}`);

// Batch
export const batchDelete = (ids) => api.post('/images/batch/delete', { image_ids: ids });
export const batchFavorite = (ids, fav) => api.post('/images/batch/favorite', { image_ids: ids, is_favorite: fav });
export const batchTag = (ids, tags) => api.post('/images/batch/tag', { image_ids: ids, tags });

// Collections
export const createCollection = (data) => api.post('/collections', data);
export const getCollections = () => api.get('/collections');
export const getCollection = (id) => api.get(`/collections/${id}`);
export const addToCollection = (id, imageIds) => api.post(`/collections/${id}/images`, { image_ids: imageIds });
export const removeFromCollection = (id, imageIds) => api.delete(`/collections/${id}/images`, { data: { image_ids: imageIds } });
export const deleteCollection = (id) => api.delete(`/collections/${id}`);

// Templates
export const saveTemplate = (data) => api.post('/templates', data);
export const getTemplates = () => api.get('/templates');
export const useTemplate = (id) => api.post(`/templates/${id}/use`);
export const deleteTemplate = (id) => api.delete(`/templates/${id}`);

// Styles
export const getStyles = () => api.get('/styles');
export const createStyle = (data) => api.post('/styles', data);
export const deleteStyle = (id) => api.delete(`/styles/${id}`);

// Prompt
export const enhancePrompt = (data) => api.post('/prompt/enhance', data);

// Stats & Jobs
export const getStats = () => api.get('/stats');
export const getJobs = (params) => api.get('/jobs', { params });
export const getJob = (id) => api.get(`/jobs/${id}`);

// Health
export const healthCheck = () => api.get('/health');

export default api;

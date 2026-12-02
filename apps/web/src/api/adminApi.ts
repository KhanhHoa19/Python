import { apiDelete, apiGet, apiGetBlob, apiPost, apiPut } from './client.ts';
import { AdminBook, AdminCategory, AdminUsers, AdminVoices, Pronunciation, SystemStats, CategoryInput } from '../types/admin.ts';
import { Voice } from '../types/voice.ts';

export const listSystemBooks = () => apiGet<AdminBook[]>('/admin/books');
export const setBookPublic = (bookId: number, isPublic: boolean) => apiPut<AdminBook>(`/admin/books/${bookId}/public`, { is_public: isPublic });

export const listAdminCategories = () => apiGet<AdminCategory[]>('/admin/categories');
export const createCategory = (input: CategoryInput) => apiPost<AdminCategory>('/admin/categories', input);
export const updateCategory = (id: number, input: CategoryInput) => apiPut<AdminCategory>(`/admin/categories/${id}`, input);
export const deleteCategory = (id: number) => apiDelete(`/admin/categories/${id}`);

export const listSystemVoices = () => apiGet<AdminVoices>('/admin/voices');
export const setVoicePublic = (voiceId: string, isPublic: boolean) => apiPut<Voice>(`/admin/voices/${encodeURIComponent(voiceId)}/public`, { is_public: isPublic });
export const setDefaultVoice = (voiceId: string) => apiPut<AdminVoices>('/admin/default-voice', { voice_id: voiceId });

export const listUsers = () => apiGet<AdminUsers>('/admin/users');

/** A message on every other account's bell. Returns how many accounts got it. */
export const sendAnnouncement = (title: string, body: string) => apiPost<{ sent: number }>('/admin/announcements', { title, body });

export const fetchSystemStats = (days: number) => apiGet<SystemStats>('/admin/stats', { days });
/** The report as a file, fetched with the sign-in token (a plain link could not carry it). */
export const downloadSystemStats = (days: number, format: 'xlsx' | 'csv') => apiGetBlob('/admin/stats/export', { days, format });

export const listPronunciations = () => apiGet<Pronunciation[]>('/admin/pronunciations');
export const addPronunciation = (word: string, spoken: string) => apiPost<Pronunciation>('/admin/pronunciations', { word, spoken });
export const deletePronunciation = (id: number) => apiDelete(`/admin/pronunciations/${id}`);

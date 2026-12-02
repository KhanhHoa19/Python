import { apiDelete, apiGet, apiPatch, apiPost, apiPut } from './client.ts';
import { AuditEntry, Collection, CollectionDetail, Goals, Reviews, SearchResult } from '../types/extras.ts';

export const searchInBook = (bookId: number, q: string) => apiGet<SearchResult>(`/books/${bookId}/search`, { q, limit: 30 });

export const fetchGoals = () => apiGet<Goals>('/goals');
export const setDailyGoal = (goalMinutes: number) => apiPut<Goals>('/goals', { goal_minutes: goalMinutes });

export const fetchReviews = (bookId: number) => apiGet<Reviews>(`/books/${bookId}/reviews`);
export const saveReview = (bookId: number, rating: number, comment: string) => apiPut<void>(`/books/${bookId}/review`, { rating, comment });
export const deleteMyReview = (bookId: number) => apiDelete(`/books/${bookId}/review`);
/** Administrators only: remove somebody's review. */
export const removeReview = (bookId: number, userId: number) => apiDelete(`/books/${bookId}/reviews/${userId}`);

export const listCollections = (bookId?: number) => apiGet<Collection[]>('/collections', { book_id: bookId });
export const getCollection = (id: number) => apiGet<CollectionDetail>(`/collections/${id}`);
export const createCollection = (name: string, description: string) => apiPost<Collection>('/collections', { name, description });
export const updateCollection = (id: number, changes: { name?: string; description?: string }) => apiPatch<Collection>(`/collections/${id}`, changes);
export const deleteCollection = (id: number) => apiDelete(`/collections/${id}`);
export const addToCollection = (id: number, bookId: number) => apiPut<void>(`/collections/${id}/books/${bookId}`, {});
export const removeFromCollection = (id: number, bookId: number) => apiDelete(`/collections/${id}/books/${bookId}`);

export const listAudit = () => apiGet<AuditEntry[]>('/admin/audit');

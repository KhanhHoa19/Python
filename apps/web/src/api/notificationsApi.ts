import { apiGet, apiPost } from './client.ts';
import { Notifications } from '../types/notification.ts';

export async function fetchNotifications(): Promise<Notifications> {
  return apiGet<Notifications>('/notifications');
}

/** Mark some (or, without ids, all) notifications as read. */
export async function markNotificationsRead(ids?: number[]): Promise<void> {
  await apiPost('/notifications/read', { ids: ids ?? null });
}

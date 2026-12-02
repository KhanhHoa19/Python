import { parseIso } from './format.ts';

/** "vừa xong", "5 phút trước", "3 giờ trước", "2 ngày trước", then the date. */
export function timeAgo(value: string | null | undefined, now: Date = new Date()): string {
  const date = parseIso(value);
  if (!date) return '';
  const minutes = Math.floor((now.getTime() - date.getTime()) / 60000);
  if (minutes < 1) return 'vừa xong';
  if (minutes < 60) return `${minutes} phút trước`;
  if (minutes < 60 * 24) return `${Math.floor(minutes / 60)} giờ trước`;
  if (minutes < 60 * 24 * 7) return `${Math.floor(minutes / (60 * 24))} ngày trước`;
  return `${date.getDate()}/${date.getMonth() + 1}/${date.getFullYear()}`;
}

/** The number on the badge: 99+ instead of a long figure; nothing at zero. */
export function badgeText(unread: number): string {
  return unread <= 0 ? '' : unread > 99 ? '99+' : String(unread);
}

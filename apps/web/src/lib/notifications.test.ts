import { describe, expect, it } from 'vitest';
import { badgeText, timeAgo } from './notifications.ts';

describe('notifications', () => {
  const now = new Date('2026-12-01T12:00:00Z');
  it('says how long ago', () => {
    expect(timeAgo('2026-12-01T11:59:40', now)).toBe('vừa xong');
    expect(timeAgo('2026-12-01T11:55:00', now)).toBe('5 phút trước');
    expect(timeAgo('2026-12-01T09:00:00', now)).toBe('3 giờ trước');
    expect(timeAgo('2026-11-29T12:00:00', now)).toBe('2 ngày trước');
    expect(timeAgo('2026-10-01T12:00:00', now)).toBe('1/10/2026');
    expect(timeAgo(null, now)).toBe('');
  });
  it('shows the badge only when there is something unread', () => {
    expect(badgeText(0)).toBe('');
    expect(badgeText(7)).toBe('7');
    expect(badgeText(250)).toBe('99+');
  });
});

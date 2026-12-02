import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Bell, BookPlus, Headphones, Library, Megaphone, RefreshCw, Trophy } from 'lucide-react';
import { fetchNotifications, markNotificationsRead } from '../../api/notificationsApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { badgeText, timeAgo } from '../../lib/notifications.ts';
import { AppNotification, Notifications } from '../../types/notification.ts';

const POLL_MS = 60_000;
const ICONS: Record<AppNotification['kind'], React.ReactNode> = {
  new_book: <BookPlus size={16} />,
  new_chapter: <Library size={16} />,
  book_update: <RefreshCw size={16} />,
  resume: <Headphones size={16} />,
  system: <Megaphone size={16} />,
  goal: <Trophy size={16} />,
};

/** S14 – Chuông thông báo: red number of unread news about followed books and authors; click to drop the list down. */
export const NotificationBell: React.FC = () => {
  const { openBook } = useApp();
  const [data, setData] = useState<Notifications>({ unread: 0, items: [] });
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  const load = useCallback(async () => {
    try {
      setData(await fetchNotifications());
    } catch {
      // the bell is optional: a failed poll keeps what it showed
    }
  }, []);

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => { if (!document.hidden) void load(); }, POLL_MS);
    return () => window.clearInterval(timer);
  }, [load]);

  useEffect(() => {
    if (!open) return;
    const away = (event: MouseEvent) => { if (!box.current?.contains(event.target as Node)) setOpen(false); };
    const escape = (event: KeyboardEvent) => { if (event.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', away);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('mousedown', away);
      document.removeEventListener('keydown', escape);
    };
  }, [open]);

  const toggle = () => {
    if (!open) void load();
    setOpen(!open);
  };

  const readAll = async () => {
    await markNotificationsRead().catch(() => undefined);
    await load();
  };

  const choose = async (item: AppNotification) => {
    setOpen(false);
    if (!item.is_read) await markNotificationsRead([item.id]).catch(() => undefined);
    if (item.book_id !== null) openBook(item.book_id);
    void load();
  };

  const badge = badgeText(data.unread);
  return (
    <div className="bell" ref={box}>
      <button className="bell-button" onClick={toggle} aria-label={data.unread ? `Thông báo, ${data.unread} chưa đọc` : 'Thông báo'} aria-expanded={open} aria-haspopup="true">
        <Bell size={20} />
        {badge && <span className="bell-badge" aria-hidden="true">{badge}</span>}
      </button>
      {open && (
        <div className="bell-menu" role="region" aria-label="Thông báo">
          <div className="bell-head">
            <strong>Thông báo</strong>
            <button className="link-btn" onClick={() => void readAll()} disabled={data.unread === 0}>Đánh dấu tất cả đã đọc</button>
          </div>
          {data.items.length === 0 ? (
            <p className="bell-empty">Chưa có thông báo. Bấm “Theo dõi” ở trang chi tiết một tác phẩm hoặc tác giả để nhận tin mới.</p>
          ) : (
            <ul className="bell-list">
              {data.items.map((item) => (
                <li key={item.id}>
                  <button className={`bell-item ${item.is_read ? '' : 'unread'}`} onClick={() => void choose(item)}>
                    <span className="bell-icon">{ICONS[item.kind]}</span>
                    <span className="bell-text">
                      <span className="bell-title">{item.title}</span>
                      <span className="bell-body">{item.body}</span>
                      <span className="muted">{timeAgo(item.created_at)}</span>
                    </span>
                    {!item.is_read && <span className="bell-dot" aria-label="Chưa đọc" />}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
};

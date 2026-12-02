import React, { useState } from 'react';
import { Megaphone } from 'lucide-react';
import { sendAnnouncement } from '../../api/adminApi.ts';
import { useApp } from '../../context/AppContext.tsx';

/** Quản trị › Thông báo: one message on every other account's bell (maintenance, news). */
export const AnnouncementPanel: React.FC = () => {
  const { toast, showError } = useApp();
  const [title, setTitle] = useState('');
  const [body, setBody] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      const { sent } = await sendAnnouncement(title.trim(), body.trim());
      toast(`Đã gửi thông báo đến ${sent} tài khoản.`);
      setTitle('');
      setBody('');
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không gửi được thông báo.');
    }
    setBusy(false);
  };

  return (
    <form className="detail-section" onSubmit={submit} aria-label="Gửi thông báo hệ thống">
      <h2><Megaphone size={18} /> Gửi thông báo hệ thống</h2>
      <p className="muted">Hiện trên chuông của mọi tài khoản khác (ví dụ: bảo trì tối nay). Thông báo sách mới, chương mới và giọng đọc mới được gửi tự động.</p>
      <div className="form-group">
        <label htmlFor="announce-title">Tiêu đề</label>
        <input id="announce-title" value={title} maxLength={100} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div className="form-group">
        <label htmlFor="announce-body">Nội dung (không bắt buộc)</label>
        <textarea id="announce-body" rows={3} maxLength={400} value={body} onChange={(e) => setBody(e.target.value)} />
      </div>
      <div><button type="submit" className="btn-primary" disabled={busy || !title.trim()}>Gửi đến mọi người</button></div>
    </form>
  );
};

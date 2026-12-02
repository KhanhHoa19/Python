import React, { useEffect, useState } from 'react';
import { Star, Trash2 } from 'lucide-react';
import { deleteMyReview, fetchReviews, removeReview, saveReview } from '../../api/extrasApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { formatDateTime } from '../../lib/format.ts';

export const Stars: React.FC<{ value: number; size?: number }> = ({ value, size = 14 }) => (
  <span className="stars" role="img" aria-label={`${value} trên 5 sao`}>
    {[1, 2, 3, 4, 5].map((n) => <Star key={n} size={size} className={n <= Math.round(value) ? 'on' : ''} />)}
  </span>
);

/** Đánh giá & nhận xét: stars with an optional comment from readers; an administrator reads them and removes the unfit. */
export const ReviewsSection: React.FC<{ bookId: number; active: boolean; onChanged: () => void }> = ({ bookId, active, onChanged }) => {
  const { user, toast, showError } = useApp();
  const isAdmin = user.role === 'admin';
  const reviews = useAsyncData(() => fetchReviews(bookId), [bookId], active);
  const data = reviews.data;
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setRating(data?.mine?.rating ?? 0);
    setComment(data?.mine?.comment ?? '');
  }, [data?.mine?.rating, data?.mine?.comment]);

  const run = async (work: () => Promise<unknown>, message: string) => {
    setBusy(true);
    try {
      await work();
      toast(message);
      reviews.reload();
      onChanged();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không thực hiện được.');
    }
    setBusy(false);
  };

  if (!data) return null;
  return (
    <section className="detail-section" aria-label="Đánh giá và nhận xét">
      <h2>Đánh giá & nhận xét {data.average !== null && <span className="muted"><Stars value={data.average} /> {data.average} ({data.count})</span>}</h2>
      {!isAdmin && (
        <form className="review-form" onSubmit={(e) => { e.preventDefault(); void run(() => saveReview(bookId, rating, comment), 'Đã lưu đánh giá.'); }}>
          <div className="star-input" role="radiogroup" aria-label="Chọn số sao">
            {[1, 2, 3, 4, 5].map((n) => (
              <button type="button" key={n} role="radio" aria-checked={rating === n} aria-label={`${n} sao`} className={n <= rating ? 'on' : ''} onClick={() => setRating(n)}><Star size={22} /></button>
            ))}
          </div>
          <textarea aria-label="Nhận xét" rows={2} maxLength={1000} placeholder="Nhận xét của bạn (không bắt buộc)" value={comment} onChange={(e) => setComment(e.target.value)} />
          <div className="detail-actions">
            <button type="submit" className="btn-primary small" disabled={busy || rating === 0}>{data.mine ? 'Cập nhật' : 'Gửi đánh giá'}</button>
            {data.mine && <button type="button" className="btn-ghost small" disabled={busy} onClick={() => void run(() => deleteMyReview(bookId), 'Đã xóa đánh giá.')}>Xóa đánh giá của tôi</button>}
          </div>
        </form>
      )}
      {data.items.length === 0 ? <p className="muted">Chưa có đánh giá nào.</p> : (
        <ul className="review-list">
          {data.items.map((r) => (
            <li key={r.user_id} className="review-item">
              <div><strong>{r.user_name}</strong> <Stars value={r.rating} /> <span className="muted">{formatDateTime(r.updated_at)}</span></div>
              {r.comment && <p>{r.comment}</p>}
              {isAdmin && <button className="btn-danger small" aria-label={`Xóa nhận xét của ${r.user_name}`} disabled={busy} onClick={() => void run(() => removeReview(bookId, r.user_id), 'Đã xóa nhận xét.')}><Trash2 size={14} /></button>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
};

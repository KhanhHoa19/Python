import React from 'react';
import { Check, Plus, Sparkles } from 'lucide-react';
import { formatNumber } from '../../lib/format.ts';
import { formatDuration } from '../../lib/recommend.ts';
import { BookWithProgress } from '../../types/book.ts';
import { BookCover } from './BookCover.tsx';
import { Stars } from './ReviewsSection.tsx';

interface ExploreCardProps {
  book: BookWithProgress;
  /** Gợi Ý: why this book is suggested, and how long it takes this reader. */
  reasons?: string[];
  minutes?: number;
  busy: boolean;
  onAdd: () => void;
  /** Open the book's detail page (the cover, the title and the main button all do). */
  onOpen: () => void;
}

/** A public book in "Khám phá": add it to the shelf, or open it straight away. */
export const ExploreCard: React.FC<ExploreCardProps> = ({ book, busy, onAdd, onOpen, reasons, minutes }) => {
  const author = book.author && book.author !== 'Unknown' ? book.author : '';
  return (
    <article className="book-card">
      <div className="cover-wrap"><button className="cover-link" onClick={onOpen} aria-label={`Xem chi tiết ${book.title}`}><BookCover title={book.title} url={book.cover_url} /></button></div>
      <div className="book-card-body">
        {book.category && <span className="category-chip">{book.category.name}</span>}
        <h3 className="book-card-title" title={book.title}><button className="title-link" onClick={onOpen}>{book.title}</button></h3>
        <p className="book-card-author">{author || 'Sách hệ thống'}</p>
        {!!book.rating_count && <p className="book-card-meta"><Stars value={book.rating_average ?? 0} size={12} /> {book.rating_average} ({book.rating_count})</p>}
        <p className="book-card-meta">{formatNumber(book.total_chapters)} chương · {formatNumber(book.total_words)} từ{minutes ? ` · ${formatDuration(minutes)}` : ''}</p>
        {reasons && reasons.length > 0 && (
          <ul className="reason-list" aria-label="Lý do gợi ý">
            {reasons.map((r) => <li key={r}><Sparkles size={12} aria-hidden="true" /> {r}</li>)}
          </ul>
        )}
        <div className="card-actions">
          <button className="btn-primary" onClick={onOpen}>Xem chi tiết</button>
          {book.on_shelf ? (
            <span className="shelf-state" title="Đã có trong kệ của bạn"><Check size={15} /> Trong kệ</span>
          ) : (
            <button className="btn-secondary small" onClick={onAdd} disabled={busy}><Plus size={15} /> Thêm vào kệ</button>
          )}
        </div>
      </div>
    </article>
  );
};

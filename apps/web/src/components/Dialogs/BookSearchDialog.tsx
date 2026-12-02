import React, { useEffect, useState } from 'react';
import { searchInBook } from '../../api/extrasApi.ts';
import { useDebounced } from '../../hooks/useDebounced.ts';
import { SearchHit, SearchResult } from '../../types/extras.ts';
import { Modal } from '../common/Modal.tsx';

interface BookSearchDialogProps {
  bookId: number;
  onPick: (hit: SearchHit) => void;
  onClose: () => void;
}

/** Tìm trong sách: type a word, see the sentences that contain it (accents ignored), pick one to listen from there. */
export const BookSearchDialog: React.FC<BookSearchDialogProps> = ({ bookId, onPick, onClose }) => {
  const [query, setQuery] = useState('');
  const typed = useDebounced(query.trim(), 300);
  const [result, setResult] = useState<SearchResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (typed.length < 2) {
      setResult(null);
      return;
    }
    let alive = true;
    setError(null);
    searchInBook(bookId, typed).then((found) => alive && setResult(found)).catch((err) => alive && setError(err instanceof Error ? err.message : 'Không tìm được.'));
    return () => { alive = false; };
  }, [bookId, typed]);

  return (
    <Modal title="Tìm trong sách" onClose={onClose} width={620}>
      <div className="modal-form">
        <input aria-label="Từ cần tìm" placeholder="Gõ từ hoặc cụm từ (không cần dấu)…" value={query} onChange={(e) => setQuery(e.target.value)} autoFocus />
        {error && <p className="status-text error" role="alert">{error}</p>}
        {typed.length < 2 && <p className="muted">Gõ ít nhất 2 ký tự.</p>}
        {result && result.hits.length === 0 && <p className="muted">Không có câu nào chứa “{result.query}”.</p>}
        {result && result.hits.length > 0 && (
          <>
            <ul className="chapter-list" aria-label="Kết quả tìm kiếm">
              {result.hits.map((hit) => (
                <li key={hit.sentence_index}>
                  <button className="chapter-item" onClick={() => { onPick(hit); onClose(); }}>
                    <span className="chapter-title">{hit.text}</span>
                    <span className="chapter-meta">{hit.chapter_title} · câu {hit.sentence_index + 1}</span>
                  </button>
                </li>
              ))}
            </ul>
            {result.has_more && <p className="muted">Còn nhiều kết quả nữa. Gõ cụ thể hơn để thu hẹp.</p>}
          </>
        )}
      </div>
    </Modal>
  );
};

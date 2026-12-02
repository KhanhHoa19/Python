import React, { useRef, useState } from 'react';
import { addChapter } from '../../api/booksApi.ts';
import { Book } from '../../types/book.ts';
import { Modal } from '../common/Modal.tsx';

interface AddChapterDialogProps {
  book: Book;
  onClose: () => void;
  onAdded: (title: string) => void;
}

/** S13 – Thêm chương: the text of a file becomes a new last chapter; followers of the book are told. */
export const AddChapterDialog: React.FC<AddChapterDialogProps> = ({ book, onClose, onAdded }) => {
  const [title, setTitle] = useState('');
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) return setError('Hãy chọn tệp nội dung chương.');
    setBusy(true);
    setError(null);
    try {
      const added = await addChapter(book.id, file, title.trim() || undefined);
      onAdded(added.title);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thêm được chương.');
      setBusy(false);
    }
  };

  return (
    <Modal title={`Thêm chương – ${book.title}`} onClose={busy ? () => undefined : onClose} width={460}>
      <form className="modal-form" onSubmit={submit}>
        <div className="form-group">
          <label htmlFor="chapter-title">Tên chương (không bắt buộc)</label>
          <input id="chapter-title" value={title} maxLength={255} onChange={(e) => setTitle(e.target.value)} placeholder={`Chương ${book.total_chapters + 1}`} autoFocus />
        </div>
        <div className="form-group">
          <label htmlFor="chapter-file">Tệp nội dung (.txt, .md, .pdf, .docx)</label>
          <input id="chapter-file" ref={fileRef} type="file" accept=".txt,.md,.pdf,.docx" onChange={(e) => (setFile(e.target.files?.[0] ?? null), setError(null))} />
        </div>
        {error && <p className="status-text error" role="alert">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={busy}>Hủy</button>
          <button type="submit" className="btn-primary" disabled={busy || !file}>Thêm chương</button>
        </div>
      </form>
    </Modal>
  );
};

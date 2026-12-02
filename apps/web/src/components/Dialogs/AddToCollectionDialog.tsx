import React, { useState } from 'react';
import { Check, Plus } from 'lucide-react';
import { addToCollection, createCollection, listCollections, removeFromCollection } from '../../api/extrasApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { Modal } from '../common/Modal.tsx';
import { canEditCollection } from '../../pages/CollectionsPage.tsx';

/** Thêm vào bộ sưu tập: tick the collections that should hold this book, or start a new one. */
export const AddToCollectionDialog: React.FC<{ bookId: number; title: string; onClose: () => void }> = ({ bookId, title, onClose }) => {
  const { user, toast, showError } = useApp();
  const isAdmin = user.role === 'admin';
  const collections = useAsyncData(() => listCollections(bookId), [bookId]);
  const [name, setName] = useState('');
  const mine = (collections.data ?? []).filter((c) => canEditCollection(c, isAdmin));

  const run = async (work: () => Promise<unknown>, message?: string) => {
    try {
      await work();
      if (message) toast(message);
      collections.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không thực hiện được.');
    }
  };

  return (
    <Modal title={`Thêm vào bộ sưu tập – ${title}`} onClose={onClose} width={460}>
      <div className="modal-form">
        {mine.length === 0 && <p className="muted">Bạn chưa có bộ sưu tập nào. Tạo bộ sưu tập đầu tiên ở dưới.</p>}
        <ul className="chapter-list" aria-label="Bộ sưu tập">
          {mine.map((c) => (
            <li key={c.id}>
              <button className={`chapter-item ${c.has_book ? 'current' : ''}`} aria-pressed={c.has_book}
                onClick={() => void run(() => (c.has_book ? removeFromCollection(c.id, bookId) : addToCollection(c.id, bookId)), c.has_book ? `Đã bỏ khỏi "${c.name}".` : `Đã thêm vào "${c.name}".`)}>
                <span className="chapter-title">{c.has_book && <Check size={14} />} {c.name}</span>
                <span className="chapter-meta">{c.book_count} sách{c.is_public ? ' · nổi bật' : ''}</span>
              </button>
            </li>
          ))}
        </ul>
        <form className="panel-bar" onSubmit={(e) => { e.preventDefault(); void run(async () => { const made = await createCollection(name.trim(), ''); await addToCollection(made.id, bookId); setName(''); }, `Đã tạo "${name.trim()}" và thêm sách.`); }}>
          <input aria-label="Tên bộ sưu tập mới" placeholder="Bộ sưu tập mới…" value={name} maxLength={100} onChange={(e) => setName(e.target.value)} />
          <button type="submit" className="btn-secondary" disabled={!name.trim()}><Plus size={15} /> Tạo</button>
        </form>
        <div className="modal-actions"><button className="btn-primary" onClick={onClose}>Xong</button></div>
      </div>
    </Modal>
  );
};

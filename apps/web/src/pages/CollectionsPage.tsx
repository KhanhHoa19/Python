import React, { useState } from 'react';
import { ArrowLeft, Layers, Pencil, Plus, Trash2, X } from 'lucide-react';
import { createCollection, deleteCollection, getCollection, listCollections, removeFromCollection, updateCollection } from '../api/extrasApi.ts';
import { ConfirmDialog } from '../components/common/ConfirmDialog.tsx';
import { Modal } from '../components/common/Modal.tsx';
import { PageHeader } from '../components/common/PageHeader.tsx';
import { EmptyState, ErrorState, LoadingState } from '../components/common/StateViews.tsx';
import { BookCover } from '../components/Library/BookCover.tsx';
import { useApp } from '../context/AppContext.tsx';
import { useAsyncData } from '../hooks/useAsyncData.ts';
import { formatNumber } from '../lib/format.ts';
import { Collection } from '../types/extras.ts';

export const canEditCollection = (c: Collection, isAdmin: boolean): boolean => c.is_mine || (c.is_public && isAdmin);

/** S15 – Bộ sưu tập: a member's own lists of books, and the public ones the administrators curate. */
export const CollectionsPage: React.FC<{ active: boolean; embedded?: boolean }> = ({ active, embedded }) => {
  const { user, openBook, toast, showError } = useApp();
  const isAdmin = user.role === 'admin';
  const [openId, setOpenId] = useState<number | null>(null);
  const [editing, setEditing] = useState<Collection | 'new' | null>(null);
  const [toDelete, setToDelete] = useState<Collection | null>(null);
  const list = useAsyncData(() => listCollections(), [], active && openId === null);
  const detail = useAsyncData(() => (openId === null ? Promise.resolve(null) : getCollection(openId)), [openId], active && openId !== null);

  const remove = async () => {
    const target = toDelete;
    setToDelete(null);
    if (!target) return;
    try {
      await deleteCollection(target.id);
      toast(`Đã xóa bộ sưu tập "${target.name}".`);
      setOpenId(null);
      list.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không xóa được.');
    }
  };

  const takeOut = async (collectionId: number, bookId: number, title: string) => {
    try {
      await removeFromCollection(collectionId, bookId);
      toast(`Đã bỏ "${title}" khỏi bộ sưu tập.`);
      detail.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không bỏ được.');
    }
  };

  const header = (
    <PageHeader title="Bộ Sưu Tập" subtitle={isAdmin ? 'Bộ sưu tập nổi bật hiện cho mọi người.' : 'Gom sách thành danh sách riêng, và xem các bộ sưu tập nổi bật.'}>
      {openId === null && <button className="btn-primary" onClick={() => setEditing('new')}><Plus size={16} /> Tạo bộ sưu tập</button>}
    </PageHeader>
  );

  let body: React.ReactNode;
  if (openId !== null) {
    const c = detail.data;
    if (detail.error) body = <ErrorState message={detail.error} onRetry={detail.reload} />;
    else if (!c) body = <LoadingState />;
    else {
      const mine = canEditCollection(c, isAdmin);
      body = (
        <>
          <div className="detail-top"><button className="btn-ghost" onClick={() => setOpenId(null)}><ArrowLeft size={16} /> Quay lại</button></div>
          <div className="panel-bar">
            <div>
              <h2>{c.name} {c.is_public && <span className="category-chip">Nổi bật</span>}</h2>
              {c.description && <p className="muted">{c.description}</p>}
              <p className="muted">{c.book_count} sách{c.owner_name ? ` · do ${c.owner_name} tuyển chọn` : ''}</p>
            </div>
            {mine && (
              <span className="row-actions">
                <button className="btn-secondary small" onClick={() => setEditing(c)}><Pencil size={14} /> Sửa</button>
                <button className="btn-danger small" aria-label={`Xóa bộ sưu tập ${c.name}`} onClick={() => setToDelete(c)}><Trash2 size={14} /></button>
              </span>
            )}
          </div>
          {c.books.length === 0 ? (
            <EmptyState title="Bộ sưu tập này chưa có sách." hint="Mở trang chi tiết một cuốn sách rồi bấm “Thêm vào bộ sưu tập”." />
          ) : (
            <ul className="studio-list">
              {c.books.map((b) => (
                <li key={b.id} className="studio-row">
                  <div className="admin-cover"><button className="cover-link" onClick={() => openBook(b.id)} aria-label={`Xem chi tiết ${b.title}`}><BookCover title={b.title} url={b.cover_url} /></button></div>
                  <div className="studio-info">
                    <span className="studio-name"><button className="title-link" onClick={() => openBook(b.id)}>{b.title}</button></span>
                    <span className="muted">{b.author && b.author !== 'Unknown' ? b.author : 'Sách hệ thống'}{b.category ? ` · ${b.category}` : ''} · {formatNumber(b.total_chapters)} chương</span>
                  </div>
                  {mine && <span className="row-actions"><button className="btn-ghost small" aria-label={`Bỏ ${b.title} khỏi bộ sưu tập`} onClick={() => void takeOut(c.id, b.id, b.title)}><X size={14} /></button></span>}
                </li>
              ))}
            </ul>
          )}
        </>
      );
    }
  } else if (list.error) body = <ErrorState message={list.error} onRetry={list.reload} />;
  else if (!list.data) body = <LoadingState />;
  else {
    const rows = isAdmin ? list.data.filter((c) => c.is_public) : list.data;
    const groups: [string, Collection[]][] = isAdmin
      ? [['Bộ sưu tập nổi bật', rows]]
      : [['Của tôi', rows.filter((c) => c.is_mine)], ['Nổi bật', rows.filter((c) => c.is_public)]];
    body = (
      <>
        {groups.map(([title, items]) => (
          <section key={title} className="detail-section" aria-label={title}>
            <h2>{title} <span className="muted">({items.length})</span></h2>
            {items.length === 0 ? <p className="muted">Chưa có bộ sưu tập nào.</p> : (
              <div className="collection-grid">
                {items.map((c) => (
                  <button key={c.id} className="collection-card" onClick={() => setOpenId(c.id)}>
                    <span className="collage">
                      {c.covers.slice(0, 4).map((url) => <img key={url} src={url} alt="" />)}
                      {c.covers.length === 0 && <Layers size={28} aria-hidden="true" />}
                    </span>
                    <span className="collection-name">{c.name}</span>
                    <span className="muted">{c.book_count} sách{c.owner_name && !c.is_mine ? ` · ${c.owner_name}` : ''}</span>
                  </button>
                ))}
              </div>
            )}
          </section>
        ))}
      </>
    );
  }

  return (
    <div className="collections-page">
      {!embedded ? header : <div className="panel-bar"><p className="muted">Bộ sưu tập nổi bật hiện cho mọi người ở mục Bộ Sưu Tập. Thêm sách vào bộ sưu tập từ trang chi tiết sách.</p>{openId === null && <button className="btn-primary" onClick={() => setEditing('new')}><Plus size={16} /> Tạo bộ sưu tập</button>}</div>}
      {body}
      {editing && (
        <CollectionDialog
          existing={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)}
          onSaved={(saved) => {
            setEditing(null);
            toast(`Đã lưu "${saved}".`);
            list.reload();
            detail.reload();
          }}
        />
      )}
      {toDelete && <ConfirmDialog title="Xóa bộ sưu tập?" message={`Xóa "${toDelete.name}"? Các sách trong đó không bị xóa.`} confirmLabel="Xóa" danger onConfirm={() => void remove()} onCancel={() => setToDelete(null)} />}
    </div>
  );
};

const CollectionDialog: React.FC<{ existing: Collection | null; onClose: () => void; onSaved: (name: string) => void }> = ({ existing, onClose, onSaved }) => {
  const [name, setName] = useState(existing?.name ?? '');
  const [description, setDescription] = useState(existing?.description ?? '');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setBusy(true);
    try {
      if (existing) await updateCollection(existing.id, { name: name.trim(), description: description.trim() });
      else await createCollection(name.trim(), description.trim());
      onSaved(name.trim());
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không lưu được.');
      setBusy(false);
    }
  };
  return (
    <Modal title={existing ? 'Sửa bộ sưu tập' : 'Tạo bộ sưu tập'} onClose={busy ? () => undefined : onClose} width={460}>
      <form className="modal-form" onSubmit={submit}>
        <div className="form-group"><label htmlFor="col-name">Tên</label><input id="col-name" value={name} maxLength={100} onChange={(e) => setName(e.target.value)} autoFocus /></div>
        <div className="form-group"><label htmlFor="col-desc">Mô tả (không bắt buộc)</label><textarea id="col-desc" rows={3} maxLength={400} value={description} onChange={(e) => setDescription(e.target.value)} /></div>
        {error && <p className="status-text error" role="alert">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={busy}>Hủy</button>
          <button type="submit" className="btn-primary" disabled={busy || !name.trim()}>Lưu</button>
        </div>
      </form>
    </Modal>
  );
};

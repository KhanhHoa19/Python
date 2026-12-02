import React, { useState } from 'react';
import { ArrowLeft, Bell, BellOff, FilePlus, Layers, Pencil, Play, Plus } from 'lucide-react';
import { addToShelf, fetchBookChapters, fetchBookDetail, setFollow } from '../api/booksApi.ts';
import { AddToCollectionDialog } from '../components/Dialogs/AddToCollectionDialog.tsx';
import { ReviewsSection, Stars } from '../components/Library/ReviewsSection.tsx';
import { AddChapterDialog } from '../components/Dialogs/AddChapterDialog.tsx';
import { EditBookDialog } from '../components/Dialogs/EditBookDialog.tsx';
import { BookCover } from '../components/Library/BookCover.tsx';
import { EmptyState, ErrorState, LoadingState } from '../components/common/StateViews.tsx';
import { useApp } from '../context/AppContext.tsx';
import { useAsyncData } from '../hooks/useAsyncData.ts';
import { LibraryData } from '../hooks/useLibrary.ts';
import { chapterAt, describeChapter } from '../lib/chapters.ts';
import { formatDateTime, formatNumber } from '../lib/format.ts';
import { formatDuration } from '../lib/recommend.ts';
import { playLabel } from '../lib/shelf.ts';
import { Book } from '../types/book.ts';

interface BookDetailPageProps {
  bookId: number;
  active: boolean;
}

/** S13 – Chi tiết sách: cover and facts, the description its author wrote, the chapter list; "Nghe" starts from here. */
export const BookDetailPage: React.FC<BookDetailPageProps & { library: LibraryData }> = ({ bookId, active, library }) => {
  const { user, detailBack, goTo, openInReader, toast, showError } = useApp();
  const isAdmin = user.role === 'admin';
  const [editing, setEditing] = useState<Book | null>(null);
  const [addingChapter, setAddingChapter] = useState(false);
  const [collecting, setCollecting] = useState(false);
  const [busy, setBusy] = useState(false);
  const data = useAsyncData(() => Promise.all([fetchBookDetail(bookId), fetchBookChapters(bookId)]), [bookId, library.version], active);
  const [book, chapters] = data.data ?? [null, []];

  const listen = async (startIndex?: number) => {
    if (!book) return;
    setBusy(true);
    try {
      if (!book.on_shelf && !isAdmin) await addToShelf(book.id); // listening to a system book puts it on the shelf, as before
      openInReader(book.id, book.title, startIndex);
      await library.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không mở được sách.');
    }
    setBusy(false);
  };

  const addOnly = async () => {
    if (!book) return;
    try {
      await addToShelf(book.id);
      toast(`Đã thêm "${book.title}" vào kệ.`);
      await library.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không thêm được vào kệ.');
    }
  };

  const follow = async (kind: 'book' | 'author', following: boolean) => {
    if (!book) return;
    try {
      await setFollow(book.id, kind, following);
      toast(following ? (kind === 'book' ? 'Đã theo dõi tác phẩm: có chương mới sẽ báo ở chuông.' : `Đã theo dõi tác giả ${book.author}.`) : 'Đã bỏ theo dõi.');
      data.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không đổi được theo dõi.');
    }
  };

  const back = (
    <button className="btn-ghost" onClick={() => goTo(detailBack)}><ArrowLeft size={16} /> Quay lại</button>
  );
  if (!data.data && !data.error) return <div className="book-detail">{back}<LoadingState /></div>;
  if (data.error || !book) return <div className="book-detail">{back}<ErrorState message={data.error ?? 'Không tải được sách.'} onRetry={data.reload} /></div>;

  const author = book.author && book.author !== 'Unknown' ? book.author : '';
  const progress = book.progress;
  const canEdit = book.is_mine || (user.role === 'admin' && !!book.is_public);
  const current = progress && progress.completion_percentage > 0 ? chapterAt(chapters, progress.current_sentence_index) : null;
  const facts: [string, React.ReactNode][] = [
    ['Thể loại', book.category?.name ?? 'Chưa phân loại'],
    ['Tác giả', author || 'Không rõ'],
    ['Số chương', formatNumber(book.total_chapters)],
    ['Độ dài', `${formatNumber(book.total_words)} từ`],
    ['Thời lượng nghe', book.estimated_minutes ? formatDuration(book.estimated_minutes) : '—'],
    ['Nguồn', book.is_public ? 'Sách hệ thống' : 'Sách của bạn'],
    ['Ngày thêm', book.created_at ? formatDateTime(book.created_at) : '—'],
    ...(progress && progress.completion_percentage > 0 ? ([['Tiến độ của bạn', `${Math.round(progress.completion_percentage)}%`]] as [string, React.ReactNode][]) : []),
  ];

  return (
    <div className="book-detail">
      <div className="detail-top">{back}</div>
      <section className="detail-hero">
        <div className="detail-cover"><BookCover title={book.title} url={book.cover_url} /></div>
        <div className="detail-main">
          {book.category && <span className="category-chip">{book.category.name}</span>}
          <h1 className="page-title">{book.title}</h1>
          {author && <p className="page-subtitle">{author}</p>}
          {!!book.rating_count && <p className="muted"><Stars value={book.rating_average ?? 0} /> {book.rating_average} ({book.rating_count} đánh giá)</p>}
          <dl className="detail-facts">
            {facts.map(([label, value]) => (
              <React.Fragment key={label}><dt>{label}</dt><dd>{value}</dd></React.Fragment>
            ))}
          </dl>
          <div className="detail-actions">
            <button className="btn-primary" onClick={() => void listen()} disabled={busy}><Play size={16} /> {isAdmin ? 'Nghe thử' : playLabel(progress?.status)}</button>
            {!book.on_shelf && !isAdmin && <button className="btn-secondary" onClick={() => void addOnly()}><Plus size={16} /> Thêm vào kệ</button>}
            {canEdit && <button className="btn-secondary" onClick={() => setEditing(book)}><Pencil size={16} /> Sửa thông tin</button>}
            {(book.is_public || !isAdmin) && <button className="btn-secondary" onClick={() => setCollecting(true)}><Layers size={16} /> Thêm vào bộ sưu tập</button>}
            {canEdit && <button className="btn-secondary" onClick={() => setAddingChapter(true)}><FilePlus size={16} /> Thêm chương</button>}
          </div>
          {book.is_public && !isAdmin && (
          <div className="detail-actions">
            <button className={book.following_book ? 'btn-primary' : 'btn-secondary'} aria-pressed={!!book.following_book} onClick={() => void follow('book', !book.following_book)}>
              {book.following_book ? <BellOff size={16} /> : <Bell size={16} />} {book.following_book ? 'Đang theo dõi tác phẩm' : 'Theo dõi tác phẩm'}
            </button>
            {author && (
              <button className={book.following_author ? 'btn-primary' : 'btn-secondary'} aria-pressed={!!book.following_author} onClick={() => void follow('author', !book.following_author)}>
                {book.following_author ? <BellOff size={16} /> : <Bell size={16} />} {book.following_author ? 'Đang theo dõi tác giả' : 'Theo dõi tác giả'}
              </button>
            )}
          </div>
          )}
        </div>
      </section>

      <section className="detail-section" aria-label="Mô tả tác phẩm">
        <h2>Mô tả tác phẩm</h2>
        {book.description ? <p className="detail-description">{book.description}</p> : <p className="muted">Chưa có mô tả cho tác phẩm này.{canEdit ? ' Bấm “Sửa thông tin” để thêm.' : ''}</p>}
      </section>

      <ReviewsSection bookId={book.id} active={active} onChanged={data.reload} />

      <section className="detail-section" aria-label="Danh sách chương">
        <h2>Danh sách chương <span className="muted">({chapters.length})</span></h2>
        {chapters.length === 0 ? (
          <EmptyState title="Tác phẩm chưa có chương nào." />
        ) : (
          <ol className="chapter-rows">
            {chapters.map((chapter) => (
              <li key={chapter.chapter_index} className={`chapter-row ${current?.chapter_index === chapter.chapter_index ? 'current' : ''}`}>
                <span className="chapter-number">{chapter.chapter_index}</span>
                <span className="chapter-info">
                  <span className="chapter-title">{chapter.title}</span>
                  <span className="muted">{describeChapter(chapter, formatNumber)}{current?.chapter_index === chapter.chapter_index ? ' · đang nghe dở' : ''}</span>
                </span>
                <button className="btn-secondary small" onClick={() => void listen(chapter.start_sentence_index)} disabled={busy} aria-label={`Nghe từ ${chapter.title}`}><Play size={14} /> {isAdmin ? 'Nghe thử' : 'Nghe từ đây'}</button>
              </li>
            ))}
          </ol>
        )}
      </section>

      {collecting && <AddToCollectionDialog bookId={book.id} title={book.title} onClose={() => setCollecting(false)} />}
      {addingChapter && (
        <AddChapterDialog
          book={book}
          onClose={() => setAddingChapter(false)}
          onAdded={(title) => {
            setAddingChapter(false);
            toast(`Đã thêm chương "${title}".`);
            data.reload();
            void library.reload();
          }}
        />
      )}

      {editing && (
        <EditBookDialog
          book={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            data.reload();
            void library.reload();
          }}
        />
      )}
    </div>
  );
};

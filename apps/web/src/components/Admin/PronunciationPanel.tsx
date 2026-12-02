import React, { useState } from 'react';
import { Trash2 } from 'lucide-react';
import { addPronunciation, deletePronunciation, listPronunciations } from '../../api/adminApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { EmptyState, ErrorState, LoadingState } from '../common/StateViews.tsx';

/** Quản trị › Phát âm: how the voice says certain words ("TTS" → "tê tê ét"). Applies to audio made from now on. */
export const PronunciationPanel: React.FC<{ active: boolean }> = ({ active }) => {
  const { toast, showError } = useApp();
  const entries = useAsyncData(listPronunciations, [], active);
  const [word, setWord] = useState('');
  const [spoken, setSpoken] = useState('');

  const add = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      await addPronunciation(word.trim(), spoken.trim());
      toast(`Đã thêm "${word.trim()}".`);
      setWord('');
      setSpoken('');
      entries.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không thêm được.');
    }
  };

  const remove = async (id: number, name: string) => {
    try {
      await deletePronunciation(id);
      toast(`Đã xóa "${name}".`);
      entries.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không xóa được.');
    }
  };

  if (!entries.data && !entries.error) return <LoadingState />;
  if (entries.error) return <ErrorState message={entries.error} onRetry={entries.reload} />;
  return (
    <>
      <p className="muted">Giọng đọc sẽ nói “cách đọc” thay cho từ gốc (đúng cả từ, không phân biệt hoa thường). Chỉ áp dụng cho âm thanh tạo từ bây giờ; câu đã đọc rồi vẫn giữ nguyên.</p>
      <form className="panel-bar" onSubmit={add} aria-label="Thêm cách đọc">
        <input aria-label="Từ gốc" placeholder="Từ gốc, ví dụ: TTS" value={word} maxLength={64} onChange={(e) => setWord(e.target.value)} />
        <input aria-label="Cách đọc" placeholder="Cách đọc, ví dụ: tê tê ét" value={spoken} maxLength={128} onChange={(e) => setSpoken(e.target.value)} />
        <button type="submit" className="btn-primary" disabled={!word.trim() || !spoken.trim()}>Thêm</button>
      </form>
      {(entries.data ?? []).length === 0 ? (
        <EmptyState title="Chưa có cách đọc nào." hint="Thêm những từ viết tắt hoặc tiếng nước ngoài mà giọng đọc hay đọc sai." />
      ) : (
        <ul className="studio-list">
          {(entries.data ?? []).map((e) => (
            <li key={e.id} className="studio-row">
              <div className="studio-info">
                <span className="studio-name">{e.word} → {e.spoken}</span>
              </div>
              <span className="row-actions">
                <button className="btn-danger small" aria-label={`Xóa cách đọc ${e.word}`} onClick={() => void remove(e.id, e.word)}><Trash2 size={14} /></button>
              </span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
};

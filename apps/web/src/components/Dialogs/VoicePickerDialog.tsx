import React, { useMemo, useState } from 'react';
import { Check, Play, Plus } from 'lucide-react';
import { fetchVoicePreview } from '../../api/voicesApi.ts';
import { useBlobAudio } from '../../hooks/useBlobAudio.ts';
import { NO_FILTER, VoiceFilter, filterVoices, voiceDetail, voicesForPicking } from '../../lib/voices.ts';
import { Voice } from '../../types/voice.ts';
import { Modal } from '../common/Modal.tsx';
import { VoiceFilterBar } from '../common/VoiceFilterBar.tsx';

interface VoicePickerDialogProps {
  title: string;
  voices: Voice[];
  selected: string;
  /** When given, an extra first choice with the value "" (e.g. one voice for everything). */
  noneLabel?: string;
  onPick: (voiceId: string) => void;
  onAddVoice: () => void;
  onClose: () => void;
}

/** Chọn giọng (Phòng Đọc): filter the voices, listen to one, pick it. */
export const VoicePickerDialog: React.FC<VoicePickerDialogProps> = ({ title, voices, selected, noneLabel, onPick, onAddVoice, onClose }) => {
  const [filter, setFilter] = useState<VoiceFilter>(NO_FILTER);
  const [message, setMessage] = useState<string | null>(null);
  const { playBlob } = useBlobAudio();
  const shown = useMemo(() => voicesForPicking(filterVoices(voices, filter)), [voices, filter]);

  const preview = async (voice: Voice) => {
    setMessage('Đang tải giọng nghe thử…');
    try {
      await playBlob(await fetchVoicePreview(voice.voice_id));
      setMessage(null);
    } catch (err) {
      setMessage(err instanceof Error ? err.message : 'Không nghe thử được.');
    }
  };
  const pick = (voiceId: string) => {
    onPick(voiceId);
    onClose();
  };

  return (
    <Modal title={title} onClose={onClose} width={640}>
      <div className="modal-form">
        <VoiceFilterBar voices={voices} shown={shown.length} filter={filter} onChange={setFilter} />
        {message && <p className="status-text" role="status">{message}</p>}
        <ul className="chapter-list" aria-label="Danh sách giọng">
          {noneLabel !== undefined && (
            <li>
              <button className={`chapter-item ${selected === '' ? 'current' : ''}`} aria-pressed={selected === ''} onClick={() => pick('')}>
                <span className="chapter-title">{selected === '' && <Check size={14} />} {noneLabel}</span>
              </button>
            </li>
          )}
          {shown.map((voice) => (
            <li key={voice.voice_id} className="voice-choice">
              <button className={`chapter-item ${selected === voice.voice_id ? 'current' : ''}`} aria-pressed={selected === voice.voice_id} onClick={() => pick(voice.voice_id)}>
                <span className="chapter-title">{selected === voice.voice_id && <Check size={14} />} {voice.display_name || voice.voice_id}{voice.is_custom && <span className="chip static">{voice.is_mine === false ? 'Giọng chung' : 'Giọng của tôi'}</span>}</span>
                <span className="chapter-meta">{voiceDetail(voice)}</span>
              </button>
              <button className="btn-secondary small" onClick={() => void preview(voice)} aria-label={`Nghe thử ${voice.display_name}`}><Play size={14} /></button>
            </li>
          ))}
        </ul>
        {shown.length === 0 && <p className="muted">Không có giọng nào khớp bộ lọc.</p>}
        <div className="modal-actions">
          <button className="btn-secondary" onClick={() => { onClose(); onAddVoice(); }}><Plus size={15} /> Thêm giọng mới…</button>
          <button className="btn-primary" onClick={onClose}>Đóng</button>
        </div>
      </div>
    </Modal>
  );
};

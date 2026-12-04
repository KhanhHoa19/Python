import React, { useEffect, useState } from 'react';
import { Mic, Square } from 'lucide-react';
import { cloneVoice } from '../../api/voicesApi.ts';
import { useRecorder } from '../../hooks/useRecorder.ts';
import { CLONE_SCRIPT } from '../../lib/cloneScript.ts';
import { Voice } from '../../types/voice.ts';
import { Modal } from '../common/Modal.tsx';

/** S04 – "Thêm giọng mới": clone a voice from a sample, picked from disk or recorded here (needs the owner's consent). */
interface CloneVoiceDialogProps {
  sampleSeconds: [number, number];
  onClose: () => void;
  onCreated: (voice: Voice) => void;
}

export const CloneVoiceDialog: React.FC<CloneVoiceDialogProps> = ({ sampleSeconds, onClose, onCreated }) => {
  const [name, setName] = useState('');
  const [source, setSource] = useState<'file' | 'record'>('file');
  const [picked, setPicked] = useState<File | null>(null);
  const [recorded, setRecorded] = useState<File | null>(null);
  const [playback, setPlayback] = useState<string | null>(null);
  const sample = source === 'file' ? picked : recorded;
  const [language, setLanguage] = useState('vi');
  const [gender, setGender] = useState<'female' | 'male'>('female');
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [min, max] = sampleSeconds;
  const recorder = useRecorder(max, (file, seconds) => {
    if (seconds < min) {
      setRecorded(null);
      return setError(`Đoạn ghi chỉ dài ${Math.round(seconds)} giây. Hãy ghi ít nhất ${min} giây.`);
    }
    setError(null);
    setRecorded(file);
  });
  useEffect(() => {
    if (!recorded) return setPlayback(null);
    const url = URL.createObjectURL(recorded);
    setPlayback(url);
    return () => URL.revokeObjectURL(url);
  }, [recorded]);

  const choose = (next: 'file' | 'record') => {
    recorder.stop();
    setSource(next);
    setError(null);
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!sample || !consent || !name.trim()) return setError('Hãy nhập tên, chọn file mẫu hoặc ghi âm, và tick đồng thuận.');
    setBusy(true);
    setError(null);
    try {
      onCreated(await cloneVoice({ sample, name: name.trim(), language, gender, consent }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không tạo được giọng.');
      setBusy(false);
    }
  };

  return (
    <Modal title="Thêm giọng mới" onClose={busy ? () => undefined : onClose}>
      <form className="modal-form" onSubmit={submit}>
        <div className="form-group">
          <label htmlFor="clone-name">Tên giọng</label>
          <input id="clone-name" value={name} onChange={(e) => setName(e.target.value)} autoFocus />
        </div>
        <div className="segmented" role="radiogroup" aria-label="Nguồn giọng mẫu">
          <button type="button" role="radio" aria-checked={source === 'file'} className={source === 'file' ? 'active' : ''} onClick={() => choose('file')}>Chọn file</button>
          <button type="button" role="radio" aria-checked={source === 'record'} className={source === 'record' ? 'active' : ''} onClick={() => choose('record')}>Ghi âm</button>
        </div>
        {source === 'file' ? (
          <div className="form-group">
            <label htmlFor="clone-sample">File mẫu ({min}–{max} giây, WAV/MP3/M4A/OGG, tối đa 10 MB)</label>
            <input id="clone-sample" type="file" accept="audio/*,.wav,.mp3,.m4a,.ogg" onChange={(e) => setPicked(e.target.files?.[0] ?? null)} />
          </div>
        ) : (
          <div className="form-group">
            <span className="field-label">Đọc to đoạn dưới đây ở nơi yên tĩnh ({min}–{max} giây, nên đọc khoảng một phút)</span>
            <p className="record-script">{CLONE_SCRIPT}</p>
            <div className="record-row">
              {recorder.recording ? (
                <button type="button" className="btn-danger" onClick={recorder.stop}><Square size={16} /> Dừng ghi</button>
              ) : (
                <button type="button" className="btn-secondary" onClick={() => { setRecorded(null); void recorder.start(); }} disabled={busy}><Mic size={16} /> {recorded ? 'Ghi lại' : 'Bắt đầu ghi'}</button>
              )}
              {recorder.recording && <span className="status-text" role="status">● Đang ghi… {Math.floor(recorder.elapsed)} / {max} giây</span>}
              {!recorder.recording && playback && <audio controls src={playback} aria-label="Nghe lại đoạn ghi" />}
            </div>
            {recorder.error && <p className="status-text error" role="alert">{recorder.error}</p>}
          </div>
        )}
        <div className="form-row">
          <div className="form-group">
            <label htmlFor="clone-language">Ngôn ngữ</label>
            <select id="clone-language" value={language} onChange={(e) => setLanguage(e.target.value)}>
              <option value="vi">Tiếng Việt</option>
              <option value="en">English</option>
            </select>
          </div>
          <div className="form-group">
            <label htmlFor="clone-gender">Giới tính</label>
            <select id="clone-gender" value={gender} onChange={(e) => setGender(e.target.value as 'female' | 'male')}>
              <option value="female">Nữ</option>
              <option value="male">Nam</option>
            </select>
          </div>
        </div>
        <label className="checkbox-row">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
          Tôi xác nhận đây là giọng của tôi hoặc tôi được chủ giọng đồng ý.
        </label>
        {busy && <p className="status-text" role="status"><span className="spinner small" /> Đang tạo giọng… (có thể mất vài chục giây)</p>}
        {error && <p className="status-text error" role="alert">{error}</p>}
        <div className="modal-actions">
          <button type="button" className="btn-secondary" onClick={onClose} disabled={busy}>Hủy</button>
          <button type="submit" className="btn-primary" disabled={busy || recorder.recording || !sample || !consent}>Tạo giọng</button>
        </div>
      </form>
    </Modal>
  );
};

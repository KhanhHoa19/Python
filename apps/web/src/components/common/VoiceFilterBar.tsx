import React from 'react';
import { VoiceFilter, NO_FILTER, filterOptions } from '../../lib/voices.ts';
import { Voice } from '../../types/voice.ts';

interface VoiceFilterBarProps {
  /** The voices before filtering: the choices offered come from them. */
  voices: Voice[];
  shown: number;
  filter: VoiceFilter;
  onChange: (filter: VoiceFilter) => void;
}

/** Ngôn ngữ · Giới tính · Phong cách, used by Kho Giọng Đọc and by the voice picker of the reading room. */
export const VoiceFilterBar: React.FC<VoiceFilterBarProps> = ({ voices, shown, filter, onChange }) => {
  if (voices.length <= 1) return null;
  const options = filterOptions(voices);
  const fields = [['language', 'Ngôn ngữ', options.languages], ['gender', 'Giới tính', options.genders], ['style', 'Phong cách', options.styles]] as const;
  const filtering = !!(filter.language || filter.gender || filter.style);
  return (
    <div className="voice-filters" role="search" aria-label="Lọc giọng">
      {fields.map(([key, label, choices]) => choices.length > 0 && (
        <label key={key} className="voice-picker">
          <span>{label}</span>
          <select value={filter[key]} onChange={(e) => onChange({ ...filter, [key]: e.target.value })} aria-label={label}>
            <option value="">Tất cả</option>
            {choices.map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </label>
      ))}
      <span className="muted" role="status">{shown}/{voices.length} giọng</span>
      {filtering && <button type="button" className="link-btn" onClick={() => onChange(NO_FILTER)}>Xóa lọc</button>}
    </div>
  );
};

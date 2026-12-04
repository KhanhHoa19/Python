import { Voice, VoiceList } from '../types/voice.ts';

/** 'Hoài My · Nữ · kể chuyện' style label for lists and dropdowns. */
export function describeVoice(voice: Voice): string {
  const gender = voice.gender === 'female' ? 'Nữ' : voice.gender === 'male' ? 'Nam' : '';
  const parts = [voice.display_name || voice.voice_id, gender, voice.style ?? ''];
  if (voice.is_custom) parts.push(voice.is_mine === false ? 'Giọng chung' : 'Giọng của tôi');
  return parts.filter(Boolean).join(' · ');
}

/** The voices of the studio: "system" = provider voices and public clones, "mine" = the user's own clones. */
export function splitVoices(voices: Voice[]): { system: Voice[]; mine: Voice[] } {
  return {
    system: voices.filter((v) => !v.is_custom || (v.is_public && !v.is_mine)),
    mine: voices.filter((v) => v.is_custom && v.is_mine),
  };
}

/** How many more voices the user may clone ("left" is null when there is no limit). */
export function cloneQuota(list: VoiceList | null): { used: number; max: number | null; left: number | null; full: boolean } {
  const used = list?.my_voice_count ?? 0;
  const max = list?.max_voices ?? null;
  const left = max === null ? null : Math.max(0, max - used);
  return { used, max, left, full: left === 0 };
}

/** The voice a new account starts with: the administrator's choice when it is still available. */
export function systemDefault(list: VoiceList | null): Voice | null {
  const id = list?.system_default_voice;
  return (id && list?.voices.find((v) => v.voice_id === id)) || null;
}

/** Filters of the voice studio. "" means "all". */
export interface VoiceFilter {
  language: string;
  gender: string;
  style: string;
}

export const NO_FILTER: VoiceFilter = { language: '', gender: '', style: '' };

const LANGUAGES: Record<string, string> = { vi: 'Tiếng Việt', en: 'Tiếng Anh', fr: 'Tiếng Pháp', de: 'Tiếng Đức', es: 'Tiếng Tây Ban Nha', ja: 'Tiếng Nhật', ko: 'Tiếng Hàn', zh: 'Tiếng Trung' };
const GENDERS: Record<string, string> = { female: 'Nữ', male: 'Nam', neutral: 'Trung tính' };

const languageKey = (voice: Voice): string => (voice.language || '').split(/[-_]/)[0].toLowerCase();
const genderKey = (voice: Voice): string => (voice.gender || '').toLowerCase();

export const languageLabel = (key: string): string => LANGUAGES[key] ?? key.toUpperCase();
export const genderLabel = (key: string): string => GENDERS[key] ?? '';

export type Option = [value: string, label: string];

/** The choices each filter offers: only what the voices in front of the reader actually have. */
export function filterOptions(voices: Voice[]): { languages: Option[]; genders: Option[]; styles: Option[] } {
  const options = (keys: string[], label: (k: string) => string): Option[] =>
    [...new Set(keys.filter(Boolean))].map((k): Option => [k, label(k)]).filter(([, l]) => l).sort((a, b) => a[1].localeCompare(b[1], 'vi'));
  return {
    languages: options(voices.map(languageKey), languageLabel),
    genders: options(voices.map(genderKey), genderLabel),
    styles: options(voices.map((v) => v.style ?? ''), (k) => k),
  };
}

/** The voices that match every chosen filter. */
export function filterVoices(voices: Voice[], filter: VoiceFilter): Voice[] {
  return voices.filter((v) => (!filter.language || languageKey(v) === filter.language)
    && (!filter.gender || genderKey(v) === filter.gender)
    && (!filter.style || v.style === filter.style));
}

/** "Nữ · Tiếng Việt · Kể chuyện · …" under a voice's name. */
export function voiceDetail(voice: Voice): string {
  return [genderLabel(genderKey(voice)), languageKey(voice) ? languageLabel(languageKey(voice)) : '', voice.style ?? '', voice.description ?? '']
    .filter(Boolean).join(' · ');
}

/** Own clones first, then Vietnamese voices, then the rest (each part keeps its order). */
export function voicesForPicking(voices: Voice[]): Voice[] {
  const rank = (v: Voice) => (v.is_custom ? 0 : languageKey(v) === 'vi' ? 1 : 2);
  return [...voices].sort((a, b) => rank(a) - rank(b));
}

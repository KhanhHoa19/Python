import { describe, expect, it } from 'vitest';
import { NO_FILTER, filterOptions, filterVoices, voiceDetail, voicesForPicking } from './voices.ts';
import { Voice } from '../types/voice.ts';

const voice = (id: string, language: string, gender: string | null, style: string | null): Voice =>
  ({ voice_id: id, display_name: id, provider: 'x', language, gender, style }) as Voice;
const voices = [voice('a', 'vi-VN', 'female', 'Kể chuyện'), voice('b', 'en', 'Male', 'Trò chuyện'), voice('c', 'vi', 'male', 'Kể chuyện'), voice('d', 'en', null, null)];

describe('voice filters', () => {
  it('offers only what the voices have, with readable labels', () => {
    const options = filterOptions(voices);
    expect(options.languages).toEqual([['en', 'Tiếng Anh'], ['vi', 'Tiếng Việt']]);
    expect(options.genders).toEqual([['male', 'Nam'], ['female', 'Nữ']]);
    expect(options.styles).toEqual([['Kể chuyện', 'Kể chuyện'], ['Trò chuyện', 'Trò chuyện']]);
  });
  it('combines the filters', () => {
    expect(filterVoices(voices, NO_FILTER)).toHaveLength(4);
    expect(filterVoices(voices, { language: 'vi', gender: '', style: '' }).map((v) => v.voice_id)).toEqual(['a', 'c']);
    expect(filterVoices(voices, { language: 'vi', gender: 'male', style: 'Kể chuyện' }).map((v) => v.voice_id)).toEqual(['c']);
    expect(filterVoices(voices, { language: 'en', gender: 'female', style: '' })).toEqual([]);
  });
});

describe('voice picker', () => {
  it('describes a voice and lists own clones, then Vietnamese ones, first', () => {
    expect(voiceDetail(voices[0])).toBe('Nữ · Tiếng Việt · Kể chuyện');
    const mine = { ...voices[3], voice_id: 'me', is_custom: true } as Voice;
    expect(voicesForPicking([...voices, mine]).map((v) => v.voice_id)).toEqual(['me', 'a', 'c', 'b', 'd']);
  });
});

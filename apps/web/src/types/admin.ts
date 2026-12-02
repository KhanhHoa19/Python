import { Category } from './book.ts';
import { Voice } from './voice.ts';

export interface AdminBook {
  id: number;
  title: string;
  author: string;
  total_chapters: number;
  is_public: boolean;
  /** Uploaded by the signed-in admin: only those can be published. */
  is_mine: boolean;
  category: Category | null;
  cover_url: string | null;
  /** How many readers keep the book on their shelf. */
  shelf_count: number;
}

export interface AdminCategory extends Category {
  book_count: number;
}

export interface CategoryInput {
  name: string;
  icon: string;
  color: string;
}

export interface AdminVoices {
  voices: Voice[];
  default_voice: string;
}

/** Members only; administrators are just counted. */
export interface AdminUsers {
  users: AdminUser[];
  admin_count: number;
}

export interface AdminUser {
  id: number;
  username: string;
  full_name: string;
  role: 'admin' | 'user';
  created_at: string | null;
  book_count: number;
  voice_count: number;
}

export interface Pronunciation {
  id: number;
  word: string;
  spoken: string;
}

export interface SystemStats {
  days: number;
  totals: { members: number; admins: number; public_books: number; listeners: number; sessions: number; hours: number; words: number };
  daily: { date: string; listeners: number; sessions: number; minutes: number; chars: number }[];
  top_books: { book_id: number; title: string; author: string; category: string; minutes: number; listeners: number; sessions: number }[];
  categories: { category: string; minutes: number; sessions: number }[];
  tts: { total_calls: number; avg_latency_ms: number; p95_latency_ms: number; max_latency_ms: number; success_rate: number; chars_today: number; daily_char_limit: number };
}

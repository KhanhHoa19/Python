export interface SearchHit {
  sentence_index: number;
  chapter_index: number;
  chapter_title: string;
  text: string;
}

export interface SearchResult {
  query: string;
  hits: SearchHit[];
  has_more: boolean;
}

export interface Badge {
  id: string;
  name: string;
  description: string;
  earned: boolean;
  progress: number;
  target: number;
}

export interface Goals {
  goal_minutes: number;
  today_minutes: number;
  goal_reached: boolean;
  streak: number;
  best_streak: number;
  total_hours: number;
  completed_books: number;
  badges: Badge[];
}

export interface Review {
  user_id: number;
  user_name: string;
  rating: number;
  comment: string;
  updated_at: string | null;
  is_mine: boolean;
}

export interface Reviews {
  average: number | null;
  count: number;
  mine: Review | null;
  items: Review[];
}

export interface Collection {
  id: number;
  name: string;
  description: string;
  is_public: boolean;
  is_mine: boolean;
  owner_name: string | null;
  book_count: number;
  has_book: boolean;
  covers: string[];
}

export interface CollectionBook {
  id: number;
  title: string;
  author: string;
  cover_url: string | null;
  category: string | null;
  total_chapters: number;
  total_words: number;
}

export interface CollectionDetail extends Collection {
  books: CollectionBook[];
}

export interface AuditEntry {
  id: number;
  admin_name: string;
  action: string;
  target: string;
  created_at: string | null;
}

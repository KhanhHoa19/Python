export interface AppNotification {
  id: number;
  kind: 'new_book' | 'new_chapter' | 'book_update' | 'resume' | 'system' | 'goal';
  title: string;
  body: string;
  book_id: number | null;
  is_read: boolean;
  created_at: string | null;
}

export interface Notifications {
  /** The red number on the bell. */
  unread: number;
  items: AppNotification[];
}

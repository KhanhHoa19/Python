import React, { useState } from 'react';
import { AmbientPanel } from '../components/Admin/AmbientPanel.tsx';
import { AnnouncementPanel } from '../components/Admin/AnnouncementPanel.tsx';
import { AuditPanel } from '../components/Admin/AuditPanel.tsx';
import { CategoriesPanel } from '../components/Admin/CategoriesPanel.tsx';
import { PronunciationPanel } from '../components/Admin/PronunciationPanel.tsx';
import { SystemStatsPanel } from '../components/Admin/SystemStatsPanel.tsx';
import { SystemBooksPanel } from '../components/Admin/SystemBooksPanel.tsx';
import { SystemVoicesPanel } from '../components/Admin/SystemVoicesPanel.tsx';
import { UsersPanel } from '../components/Admin/UsersPanel.tsx';
import { CollectionsPage } from './CollectionsPage.tsx';
import { PageHeader } from '../components/common/PageHeader.tsx';

const SECTIONS = [
  { id: 'stats', label: 'Thống kê' },
  { id: 'books', label: 'Sách hệ thống' },
  { id: 'collections', label: 'Bộ sưu tập' },
  { id: 'categories', label: 'Thể loại' },
  { id: 'voices', label: 'Giọng hệ thống' },
  { id: 'ambient', label: 'Âm thanh nền' },
  { id: 'pronunciation', label: 'Phát âm' },
  { id: 'users', label: 'Người dùng' },
  { id: 'announce', label: 'Thông báo' },
  { id: 'audit', label: 'Nhật ký' },
] as const;
type SectionId = (typeof SECTIONS)[number]['id'];

/** S11 – Quản trị (admin only): system books, categories, system voices and the account list. */
export const AdminPage: React.FC<{ active: boolean }> = ({ active }) => {
  const [section, setSection] = useState<SectionId>('stats');
  return (
    <div className="admin-page">
      <PageHeader title="Quản Trị" subtitle="Quản lý nội dung dùng chung cho mọi người." />
      <div className="segmented" role="tablist" aria-label="Mục quản trị">
        {SECTIONS.map((s) => (
          <button key={s.id} role="tab" aria-selected={section === s.id} className={section === s.id ? 'active' : ''} onClick={() => setSection(s.id)}>{s.label}</button>
        ))}
      </div>
      <div className="admin-body">
        {section === 'stats' && <SystemStatsPanel active={active && section === 'stats'} />}
        {section === 'books' && <SystemBooksPanel active={active} />}
        {section === 'categories' && <CategoriesPanel active={active} />}
        {section === 'voices' && <SystemVoicesPanel active={active} />}
        {section === 'pronunciation' && <PronunciationPanel active={active && section === 'pronunciation'} />}
        {section === 'ambient' && <AmbientPanel active={active} />}
        {section === 'users' && <UsersPanel active={active} />}
        {section === 'announce' && <AnnouncementPanel />}
        {section === 'audit' && <AuditPanel active={active && section === 'audit'} />}
        {section === 'collections' && <CollectionsPage active={active && section === 'collections'} embedded />}
      </div>
    </div>
  );
};

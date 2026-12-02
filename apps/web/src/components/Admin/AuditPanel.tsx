import React from 'react';
import { listAudit } from '../../api/extrasApi.ts';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { formatDateTime } from '../../lib/format.ts';
import { EmptyState, ErrorState, LoadingState } from '../common/StateViews.tsx';

/** Quản trị › Nhật ký: who changed what in the shared content (newest first, last 100). */
export const AuditPanel: React.FC<{ active: boolean }> = ({ active }) => {
  const log = useAsyncData(listAudit, [], active);
  if (!log.data && !log.error) return <LoadingState />;
  if (log.error) return <ErrorState message={log.error} onRetry={log.reload} />;
  const rows = log.data ?? [];
  if (rows.length === 0) return <EmptyState title="Chưa có thao tác nào." hint="Mỗi thay đổi nội dung dùng chung của admin sẽ được ghi lại ở đây." />;
  return (
    <>
      <p className="muted">100 thao tác gần nhất của quản trị viên trên nội dung dùng chung.</p>
      <div className="table-wrap">
        <table className="data-table">
          <thead><tr><th>Thời gian</th><th>Quản trị viên</th><th>Thao tác</th><th>Đối tượng</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}><td>{formatDateTime(r.created_at)}</td><td>{r.admin_name}</td><td>{r.action}</td><td>{r.target}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
};

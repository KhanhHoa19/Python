import React, { useMemo, useState } from 'react';
import { Download } from 'lucide-react';
import { downloadSystemStats, fetchSystemStats } from '../../api/adminApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { formatMinutes, formatNumber } from '../../lib/format.ts';
import { ErrorState, LoadingState } from '../common/StateViews.tsx';
import { BarChart } from '../Stats/BarChart.tsx';
import { PieChart } from '../Stats/PieChart.tsx';

const RANGES = { '7 ngày': 7, '30 ngày': 30, '90 ngày': 90 } as const;
type RangeLabel = keyof typeof RANGES;

const dayLabel = (iso: string): string => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;

/** Quản trị › Thống kê: use of the whole system (members only), the TTS usage, and an Excel/CSV export. */
export const SystemStatsPanel: React.FC<{ active: boolean }> = ({ active }) => {
  const { toast, showError } = useApp();
  const [range, setRange] = useState<RangeLabel>('30 ngày');
  const days = RANGES[range];
  const stats = useAsyncData(() => fetchSystemStats(days), [days, active], active);
  const report = stats.data;
  const labels = useMemo(() => (report?.daily ?? []).map((d) => dayLabel(d.date)), [report]);

  const save = async (format: 'xlsx' | 'csv') => {
    try {
      const url = URL.createObjectURL(await downloadSystemStats(days, format));
      const link = document.createElement('a');
      link.href = url;
      link.download = `thong-ke-he-thong.${format}`;
      link.click();
      URL.revokeObjectURL(url);
      toast(`Đã tải báo cáo ${format === 'xlsx' ? 'Excel' : 'CSV'}.`);
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không tải được báo cáo.');
    }
  };

  if (!report && !stats.error) return <LoadingState />;
  if (stats.error || !report) return <ErrorState message={stats.error ?? 'Không tải được thống kê.'} onRetry={stats.reload} />;
  const { totals, tts } = report;
  const quota = tts.daily_char_limit ? `${formatNumber(tts.chars_today)} / ${formatNumber(tts.daily_char_limit)}` : `${formatNumber(tts.chars_today)} (không giới hạn)`;

  return (
    <>
      <div className="panel-bar">
        <div className="segmented" role="radiogroup" aria-label="Khoảng thời gian">
          {(Object.keys(RANGES) as RangeLabel[]).map((label) => (
            <button key={label} role="radio" aria-checked={range === label} className={range === label ? 'active' : ''} onClick={() => setRange(label)}>{label}</button>
          ))}
        </div>
        <span className="row-actions">
          <button className="btn-secondary small" onClick={() => void save('xlsx')}><Download size={14} /> Xuất Excel</button>
          <button className="btn-secondary small" onClick={() => void save('csv')}><Download size={14} /> Xuất CSV</button>
        </span>
      </div>

      <div className="metrics-grid">
        <Tile label="Người dùng" value={`${totals.members}`} />
        <Tile label="Sách công khai" value={`${totals.public_books}`} />
        <Tile label="Người đã nghe" value={`${totals.listeners}`} />
        <Tile label="Tổng giờ nghe" value={`${totals.hours} giờ`} />
        <Tile label="Phiên nghe" value={formatNumber(totals.sessions)} />
        <Tile label="Ký tự gửi TTS hôm nay" value={quota} />
      </div>
      <p className="latency-line">
        {tts.total_calls
          ? `TTS: ${formatNumber(tts.total_calls)} lượt · thành công ${tts.success_rate.toFixed(1)}% · độ trễ trung bình ${Math.round(tts.avg_latency_ms)} ms · P95 ${Math.round(tts.p95_latency_ms)} ms`
          : 'TTS: chưa có dữ liệu độ trễ'}
      </p>

      {totals.sessions === 0 ? (
        <p className="muted">Chưa có lượt nghe nào trong {days} ngày qua.</p>
      ) : (
        <div className="charts-container">
          <BarChart title="Người nghe mỗi ngày" labels={labels} values={report.daily.map((d) => d.listeners)} color="--chart-1" unit="người" />
          <BarChart title="Phút nghe mỗi ngày" labels={labels} values={report.daily.map((d) => d.minutes)} color="--chart-2" unit="phút" />
          <BarChart title="Ký tự gửi TTS mỗi ngày" labels={labels} values={report.daily.map((d) => d.chars)} color="--chart-3" unit="ký tự" />
          {report.categories.length > 0 && <PieChart title="Thời gian nghe theo thể loại" labels={report.categories.map((c) => c.category)} values={report.categories.map((c) => c.minutes)} unit="phút" />}
        </div>
      )}

      <section className="detail-section" aria-label="Sách được nghe nhiều">
        <h2>Sách được nghe nhiều nhất</h2>
        {report.top_books.length === 0 ? (
          <p className="muted">Chưa có dữ liệu.</p>
        ) : (
          <ol className="chapter-rows">
            {report.top_books.map((b, i) => (
              <li key={b.book_id} className="chapter-row">
                <span className="chapter-number">{i + 1}</span>
                <span className="chapter-info">
                  <span className="chapter-title">{b.title}</span>
                  <span className="muted">{b.author || 'Không rõ tác giả'} · {b.category}</span>
                </span>
                <span className="muted">{formatMinutes(b.minutes)} · {b.listeners} người</span>
              </li>
            ))}
          </ol>
        )}
      </section>
    </>
  );
};

const Tile: React.FC<{ label: string; value: string }> = ({ label, value }) => (
  <div className="metric-card">
    <span className="metric-label">{label}</span>
    <span className="metric-value">{value}</span>
  </div>
);

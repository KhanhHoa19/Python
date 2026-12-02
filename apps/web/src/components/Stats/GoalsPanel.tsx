import React from 'react';
import { Award, Flame, Lock } from 'lucide-react';
import { fetchGoals, setDailyGoal } from '../../api/extrasApi.ts';
import { useApp } from '../../context/AppContext.tsx';
import { useAsyncData } from '../../hooks/useAsyncData.ts';
import { ErrorState } from '../common/StateViews.tsx';

const CHOICES = [0, 10, 15, 30, 45, 60, 90];

/** Thống kê › Mục tiêu nghe mỗi ngày: today's progress, the streak of days in a row, and the badges. */
export const GoalsPanel: React.FC<{ active: boolean }> = ({ active }) => {
  const { toast, showError } = useApp();
  const goals = useAsyncData(fetchGoals, [], active);
  const data = goals.data;
  if (goals.error && !data) return <ErrorState message={goals.error} onRetry={goals.reload} />;
  if (!data) return null;

  const choose = async (minutes: number) => {
    try {
      await setDailyGoal(minutes);
      toast(minutes ? `Mục tiêu mỗi ngày: ${minutes} phút.` : 'Đã tắt mục tiêu.');
      goals.reload();
    } catch (err) {
      showError(err instanceof Error ? err.message : 'Không đặt được mục tiêu.');
    }
  };
  const percent = data.goal_minutes ? Math.min(100, Math.round((data.today_minutes / data.goal_minutes) * 100)) : 0;

  return (
    <section className="detail-section goals-panel" aria-label="Mục tiêu nghe mỗi ngày">
      <h2><Flame size={18} /> Mục tiêu mỗi ngày</h2>
      <div className="goal-row">
        <label className="voice-picker">
          <span>Mục tiêu</span>
          <select value={CHOICES.includes(data.goal_minutes) ? data.goal_minutes : ''} onChange={(e) => void choose(Number(e.target.value))} aria-label="Mục tiêu nghe mỗi ngày">
            {CHOICES.map((m) => <option key={m} value={m}>{m ? `${m} phút/ngày` : 'Không đặt'}</option>)}
            {!CHOICES.includes(data.goal_minutes) && <option value="">{data.goal_minutes} phút/ngày</option>}
          </select>
        </label>
        <span className="muted">Chuỗi hiện tại <strong>{data.streak}</strong> ngày · dài nhất <strong>{data.best_streak}</strong> ngày · đã nghe xong <strong>{data.completed_books}</strong> cuốn</span>
      </div>
      {data.goal_minutes > 0 ? (
        <div>
          <div className="goal-bar" role="progressbar" aria-valuemin={0} aria-valuemax={data.goal_minutes} aria-valuenow={Math.min(data.today_minutes, data.goal_minutes)} aria-label="Tiến độ hôm nay">
            <span style={{ width: `${percent}%` }} />
          </div>
          <p className="muted">{data.goal_reached ? '🎉 Bạn đã đạt mục tiêu hôm nay!' : `Hôm nay: ${data.today_minutes} / ${data.goal_minutes} phút`}</p>
        </div>
      ) : (
        <p className="muted">Đặt một mục tiêu để theo dõi tiến độ mỗi ngày và giữ chuỗi nghe.</p>
      )}
      <h3 className="goal-subtitle"><Award size={16} /> Huy hiệu</h3>
      <ul className="badge-grid">
        {data.badges.map((b) => (
          <li key={b.id} className={`badge ${b.earned ? 'earned' : ''}`} title={b.description}>
            <span className="badge-icon">{b.earned ? <Award size={20} /> : <Lock size={18} />}</span>
            <span className="badge-name">{b.name}</span>
            <span className="muted">{b.earned ? 'Đã đạt' : `${b.progress}/${b.target}`}</span>
          </li>
        ))}
      </ul>
    </section>
  );
};

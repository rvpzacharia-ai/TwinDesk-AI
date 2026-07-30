import { useState, useEffect } from 'react';
import StatCard from '../components/StatCard';
import LiveFeed from '../components/LiveFeed';
import PostureGauge from '../components/PostureGauge';
import ObjectTimeline from '../components/ObjectTimeline';
import ActivityChart from '../components/ActivityChart';
import api from '../api/client';

export default function Dashboard() {
  const [stats, setStats] = useState({
    total_objects_tracked: 0,
    unique_object_types: 0,
    avg_posture_score: 75,
    current_posture_risk: 'unknown',
    current_activity: null,
    total_active_minutes: 0,
    top_activity: null,
    objects_on_desk: 0,
  });

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const data = await api.getDashboardStats();
        setStats(data);
      } catch (err) {
        // Use mock defaults
        setStats({
          total_objects_tracked: 12,
          unique_object_types: 5,
          avg_posture_score: 72,
          current_posture_risk: 'attention',
          current_activity: 'coding',
          total_active_minutes: 145,
          top_activity: 'coding',
          objects_on_desk: 4,
        });
      }
    };

    fetchStats();
    const interval = setInterval(fetchStats, 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="page-enter">
      {/* Stats Grid */}
      <div className="stats-grid">
        <StatCard
          label="Objects Tracked"
          value={stats.total_objects_tracked}
          subtitle={`${stats.objects_on_desk} currently on desk`}
          color="cyan"
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="2" y="7" width="20" height="14" rx="2" />
              <path d="M16 7V4a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v3" />
            </svg>
          }
        />
        <StatCard
          label="Posture Score"
          value={`${Math.round(stats.avg_posture_score)}`}
          subtitle={`Status: ${stats.current_posture_risk}`}
          color="emerald"
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M18 20V6a2 2 0 0 0-2-2H8a2 2 0 0 0-2 2v14" />
              <path d="M2 20h20" />
              <path d="M14 12H10" />
            </svg>
          }
        />
        <StatCard
          label="Current Activity"
          value={stats.current_activity ? stats.current_activity.replace('_', ' ') : '—'}
          subtitle={stats.top_activity ? `Top today: ${stats.top_activity}` : 'No data'}
          color="purple"
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
          }
        />
        <StatCard
          label="Active Time"
          value={`${stats.total_active_minutes}m`}
          subtitle={`${stats.unique_object_types} object types detected`}
          color="amber"
          icon={
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <path d="M12 6v6l4 2" />
            </svg>
          }
        />
      </div>

      {/* Main Grid */}
      <div className="dashboard-grid">
        {/* Live Feed (compact) */}
        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Live Feed</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--accent-cyan)' }}>
              Real-time
            </span>
          </div>
          <div className="card-body" style={{ padding: 0 }}>
            <LiveFeed compact />
          </div>
        </div>

        {/* Posture Monitor */}
        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Posture Monitor</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Updated every 10s
            </span>
          </div>
          <div className="card-body" style={{ padding: 0 }}>
            <PostureGauge />
          </div>
        </div>

        {/* Activity Distribution */}
        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Activity Distribution</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Last 24h
            </span>
          </div>
          <div className="card-body">
            <ActivityChart mode="pie" />
          </div>
        </div>

        {/* Object Timeline */}
        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Object Timeline</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Recent events
            </span>
          </div>
          <div className="card-body" style={{ paddingTop: 0 }}>
            <ObjectTimeline limit={10} />
          </div>
        </div>
      </div>
    </div>
  );
}

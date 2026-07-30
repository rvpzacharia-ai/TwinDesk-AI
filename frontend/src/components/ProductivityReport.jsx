import { useState, useEffect } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from 'recharts';
import api from '../api/client';

/**
 * ProductivityReport — Displays productivity score and posture trend chart.
 */
export default function ProductivityReport() {
  const [data, setData] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const result = await api.getProductivity(24);
        setData(result);
      } catch (err) {
        // Mock data
        const mockTrend = Array.from({ length: 24 }, (_, i) => ({
          score: 55 + Math.random() * 35,
          timestamp: new Date(Date.now() - (23 - i) * 3600000).toISOString(),
        }));

        setData({
          productivity_score: 68.5,
          activity_breakdown: { coding: 7200, reading: 2400, meeting: 1800, break: 3600 },
          total_tracked_seconds: 15000,
          productive_seconds: 9600,
          posture_trend: mockTrend,
        });
      }
    };

    fetchData();
  }, []);

  if (!data) {
    return (
      <div className="empty-state" style={{ padding: '2rem' }}>
        <p>Loading productivity data...</p>
      </div>
    );
  }

  // Format posture trend data
  const trendData = (data.posture_trend || []).map((p) => ({
    time: new Date(p.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    score: Math.round(p.score),
  }));

  // Activity breakdown as usage bars
  const breakdown = Object.entries(data.activity_breakdown || {})
    .map(([name, seconds]) => ({
      name: name.replace('_', ' '),
      minutes: Math.round(seconds / 60),
    }))
    .sort((a, b) => b.minutes - a.minutes);

  const maxMinutes = Math.max(...breakdown.map((b) => b.minutes), 1);

  const barColors = {
    coding: 'var(--accent-cyan)',
    reading: 'var(--accent-purple)',
    meeting: 'var(--accent-amber)',
    break: 'var(--accent-emerald)',
    'phone use': 'var(--accent-rose)',
  };

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload?.length) return null;
    return (
      <div
        style={{
          background: 'rgba(10, 14, 39, 0.95)',
          border: '1px solid rgba(100, 140, 255, 0.2)',
          borderRadius: '8px',
          padding: '8px 12px',
          fontSize: '0.8125rem',
        }}
      >
        <div>Posture: <strong>{payload[0].value}</strong>/100</div>
      </div>
    );
  };

  return (
    <div>
      {/* Productivity Score */}
      <div style={{ textAlign: 'center', marginBottom: '1.5rem' }}>
        <div style={{
          fontSize: 'var(--font-4xl)',
          fontWeight: 800,
          background: 'var(--gradient-hero)',
          WebkitBackgroundClip: 'text',
          WebkitTextFillColor: 'transparent',
          backgroundClip: 'text',
        }}>
          {Math.round(data.productivity_score)}%
        </div>
        <div style={{ fontSize: 'var(--font-sm)', color: 'var(--text-muted)', letterSpacing: '0.05em' }}>
          PRODUCTIVITY SCORE
        </div>
      </div>

      {/* Posture Trend Chart */}
      {trendData.length > 0 && (
        <div style={{ marginBottom: '1.5rem' }}>
          <h4 style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)', marginBottom: '0.75rem' }}>
            Posture Trend (24h)
          </h4>
          <div className="chart-container" style={{ height: 150 }}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(100, 140, 255, 0.06)" />
                <XAxis dataKey="time" tick={{ fontSize: 10, fill: 'var(--text-muted)' }} interval="preserveStartEnd" />
                <YAxis domain={[0, 100]} tick={{ fontSize: 10, fill: 'var(--text-muted)' }} />
                <Tooltip content={<CustomTooltip />} />
                <Line
                  type="monotone"
                  dataKey="score"
                  stroke="var(--accent-cyan)"
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4, fill: 'var(--accent-cyan)' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Activity Breakdown Bars */}
      <div>
        <h4 style={{ fontSize: 'var(--font-sm)', color: 'var(--text-secondary)', marginBottom: '0.75rem' }}>
          Activity Breakdown
        </h4>
        <div className="usage-bars">
          {breakdown.map((item) => (
            <div key={item.name} className="usage-bar-item">
              <span className="usage-bar-label">{item.name}</span>
              <div className="usage-bar-track">
                <div
                  className="usage-bar-fill"
                  style={{
                    width: `${(item.minutes / maxMinutes) * 100}%`,
                    background: barColors[item.name] || 'var(--accent-blue)',
                  }}
                />
              </div>
              <span className="usage-bar-value">{item.minutes}m</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

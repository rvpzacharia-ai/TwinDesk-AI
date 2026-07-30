import { useState, useEffect } from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Legend,
} from 'recharts';
import api from '../api/client';

const ACTIVITY_COLORS = {
  coding: '#00d4ff',
  reading: '#a855f7',
  meeting: '#f59e0b',
  break: '#10b981',
  phone_use: '#f43f5e',
  idle: '#5b6b8a',
};

/**
 * ActivityChart — Displays activity distribution as both area chart and pie chart.
 */
export default function ActivityChart({ mode = 'pie' }) {
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const data = await api.getActivitySummary(24);
        setSummary(data);
      } catch (err) {
        // Mock data
        setSummary({
          breakdown: {
            coding: 7200,
            reading: 2400,
            meeting: 1800,
            break: 3600,
            phone_use: 900,
          },
          total_tracked_seconds: 15900,
          most_common_activity: 'coding',
        });
      }
    };

    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (!summary) {
    return (
      <div className="empty-state" style={{ padding: '2rem' }}>
        <p>Loading activity data...</p>
      </div>
    );
  }

  const pieData = Object.entries(summary.breakdown).map(([name, value]) => ({
    name: name.replace('_', ' '),
    value: Math.round(value / 60), // Convert to minutes
    color: ACTIVITY_COLORS[name] || '#5b6b8a',
  }));

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload?.length) return null;
    const item = payload[0];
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
        <div style={{ fontWeight: 600, textTransform: 'capitalize' }}>
          {item.name}
        </div>
        <div style={{ color: item.payload.color || 'var(--text-muted)' }}>
          {item.value} min
        </div>
      </div>
    );
  };

  if (mode === 'pie') {
    return (
      <div className="chart-container" style={{ height: 260 }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={pieData}
              cx="50%"
              cy="50%"
              innerRadius={55}
              outerRadius={90}
              paddingAngle={3}
              dataKey="value"
              strokeWidth={0}
            >
              {pieData.map((entry, index) => (
                <Cell key={index} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
            <Legend
              verticalAlign="bottom"
              iconType="circle"
              iconSize={8}
              formatter={(value) => (
                <span style={{ color: 'var(--text-secondary)', fontSize: '0.75rem', textTransform: 'capitalize' }}>
                  {value}
                </span>
              )}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    );
  }

  // Area chart mode
  const areaData = Object.entries(summary.breakdown).map(([name, value]) => ({
    activity: name.replace('_', ' '),
    minutes: Math.round(value / 60),
  }));

  return (
    <div className="chart-container">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={areaData}>
          <XAxis dataKey="activity" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
          <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="minutes"
            stroke="var(--accent-cyan)"
            fill="url(#activityGradient)"
            strokeWidth={2}
          />
          <defs>
            <linearGradient id="activityGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="var(--accent-cyan)" stopOpacity={0.3} />
              <stop offset="95%" stopColor="var(--accent-cyan)" stopOpacity={0} />
            </linearGradient>
          </defs>
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

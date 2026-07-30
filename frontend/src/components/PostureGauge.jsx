import { useState, useEffect } from 'react';
import api from '../api/client';

/**
 * PostureGauge — Circular SVG gauge showing posture score (0-100).
 */
export default function PostureGauge() {
  const [posture, setPosture] = useState(null);

  useEffect(() => {
    const fetchPosture = async () => {
      try {
        const data = await api.getCurrentPosture();
        setPosture(data);
      } catch (err) {
        // Use mock data if API unavailable
        setPosture({
          score: 72,
          risk_level: 'attention',
          recommendations: ['Consider adjusting your monitor height', 'Take a stretch break'],
        });
      }
    };

    fetchPosture();
    const interval = setInterval(fetchPosture, 10000); // Poll every 10s
    return () => clearInterval(interval);
  }, []);

  const score = posture?.score ?? 0;
  const riskLevel = posture?.risk_level ?? 'unknown';
  const recs = posture?.recommendations ?? [];

  // SVG arc calculation
  const radius = 72;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  const gaugeColor =
    riskLevel === 'good'
      ? 'var(--status-good)'
      : riskLevel === 'attention'
      ? 'var(--status-attention)'
      : 'var(--status-poor)';

  return (
    <div className="posture-gauge">
      {/* Circular Gauge */}
      <div className="gauge-svg" style={{ width: 180, height: 180 }}>
        <svg width="180" height="180" viewBox="0 0 180 180">
          <circle
            className="gauge-bg"
            cx="90"
            cy="90"
            r={radius}
            transform="rotate(-90 90 90)"
          />
          <circle
            className="gauge-fill"
            cx="90"
            cy="90"
            r={radius}
            transform="rotate(-90 90 90)"
            stroke={gaugeColor}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
          />
        </svg>
        <div className="gauge-score">
          <div className="gauge-score-value" style={{ color: gaugeColor }}>
            {Math.round(score)}
          </div>
          <div className="gauge-score-label">
            {riskLevel === 'good' ? '✓ Good' : riskLevel === 'attention' ? '⚠ Attention' : '✕ Poor'}
          </div>
        </div>
      </div>

      {/* Recommendations */}
      {recs.length > 0 && (
        <div className="posture-recs">
          {recs.slice(0, 3).map((rec, i) => (
            <div key={i} className="posture-rec-item">
              <span className={`posture-rec-dot ${riskLevel}`}></span>
              <span>{rec}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

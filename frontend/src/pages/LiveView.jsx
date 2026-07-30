import { useState, useEffect } from 'react';
import LiveFeed from '../components/LiveFeed';
import api from '../api/client';

export default function LiveView() {
  const [currentObjects, setCurrentObjects] = useState([]);

  useEffect(() => {
    const fetchObjects = async () => {
      try {
        const data = await api.getCurrentObjects();
        setCurrentObjects(data.objects || []);
      } catch (err) {
        // Mock objects
        setCurrentObjects([
          { class_name: 'laptop', confidence: 0.92, zone: 'center', track_id: 1 },
          { class_name: 'keyboard', confidence: 0.87, zone: 'center', track_id: 2 },
          { class_name: 'cup', confidence: 0.78, zone: 'right', track_id: 3 },
          { class_name: 'cell_phone', confidence: 0.81, zone: 'left', track_id: 4 },
        ]);
      }
    };

    fetchObjects();
    const interval = setInterval(fetchObjects, 5000);
    return () => clearInterval(interval);
  }, []);

  const zoneColors = {
    left: 'var(--accent-purple)',
    center: 'var(--accent-cyan)',
    right: 'var(--accent-amber)',
  };

  return (
    <div className="page-enter">
      {/* Full-width Live Feed */}
      <div className="glass-card" style={{ marginBottom: 'var(--space-lg)' }}>
        <LiveFeed />
      </div>

      {/* Detected Objects Grid */}
      <div className="glass-card">
        <div className="card-header">
          <h2 className="card-title">Detected Objects</h2>
          <span style={{ fontSize: 'var(--font-sm)', color: 'var(--text-muted)' }}>
            {currentObjects.length} objects visible
          </span>
        </div>
        <div className="card-body">
          {currentObjects.length === 0 ? (
            <div className="empty-state">
              <h3>No Objects Detected</h3>
              <p>Point your camera at your desk to detect objects.</p>
            </div>
          ) : (
            <div style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
              gap: 'var(--space-md)',
            }}>
              {currentObjects.map((obj, i) => (
                <div
                  key={`${obj.track_id}-${i}`}
                  style={{
                    padding: 'var(--space-lg)',
                    background: 'rgba(100, 140, 255, 0.04)',
                    border: '1px solid rgba(100, 140, 255, 0.08)',
                    borderRadius: 'var(--radius-md)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 'var(--space-sm)',
                    transition: 'all 0.2s ease',
                  }}
                >
                  <div style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                  }}>
                    <span style={{
                      fontSize: 'var(--font-base)',
                      fontWeight: 600,
                      textTransform: 'capitalize',
                    }}>
                      {obj.class_name.replace('_', ' ')}
                    </span>
                    <span style={{
                      fontSize: 'var(--font-xs)',
                      padding: '2px 8px',
                      borderRadius: 'var(--radius-full)',
                      background: `${zoneColors[obj.zone] || 'var(--text-muted)'}20`,
                      color: zoneColors[obj.zone] || 'var(--text-muted)',
                      fontWeight: 600,
                      textTransform: 'uppercase',
                    }}>
                      {obj.zone || '—'}
                    </span>
                  </div>
                  <div style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    fontSize: 'var(--font-xs)',
                    color: 'var(--text-muted)',
                  }}>
                    <span>Track #{obj.track_id}</span>
                    <span>{(obj.confidence * 100).toFixed(0)}% conf</span>
                  </div>
                  {/* Confidence bar */}
                  <div style={{
                    height: '3px',
                    background: 'rgba(100, 140, 255, 0.08)',
                    borderRadius: 'var(--radius-full)',
                    overflow: 'hidden',
                  }}>
                    <div style={{
                      width: `${obj.confidence * 100}%`,
                      height: '100%',
                      background: 'var(--accent-cyan)',
                      borderRadius: 'var(--radius-full)',
                      transition: 'width 0.5s ease',
                    }} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

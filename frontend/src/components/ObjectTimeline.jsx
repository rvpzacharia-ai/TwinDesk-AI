import { useState, useEffect } from 'react';
import api from '../api/client';

const eventIcons = {
  OBJECT_ENTERED: '→',
  OBJECT_MOVED: '↔',
  OBJECT_LEFT: '←',
};

const eventStyles = {
  OBJECT_ENTERED: 'entered',
  OBJECT_MOVED: 'moved',
  OBJECT_LEFT: 'left',
};

/**
 * ObjectTimeline — Chronological list of object tracking events.
 */
export default function ObjectTimeline({ limit = 20 }) {
  const [events, setEvents] = useState([]);

  useEffect(() => {
    const fetchTimeline = async () => {
      try {
        const data = await api.getTimeline(24, limit);
        setEvents(data);
      } catch (err) {
        // Mock data
        setEvents([
          { track_id: 1, class_name: 'laptop', event_type: 'OBJECT_ENTERED', zone: 'center', timestamp: new Date().toISOString(), confidence: 0.92 },
          { track_id: 3, class_name: 'cup', event_type: 'OBJECT_MOVED', zone: 'right', timestamp: new Date(Date.now() - 300000).toISOString(), confidence: 0.78 },
          { track_id: 4, class_name: 'cell_phone', event_type: 'OBJECT_ENTERED', zone: 'left', timestamp: new Date(Date.now() - 600000).toISOString(), confidence: 0.85 },
          { track_id: 2, class_name: 'keyboard', event_type: 'OBJECT_ENTERED', zone: 'center', timestamp: new Date(Date.now() - 900000).toISOString(), confidence: 0.91 },
          { track_id: 5, class_name: 'book', event_type: 'OBJECT_LEFT', zone: 'right', timestamp: new Date(Date.now() - 1200000).toISOString(), confidence: 0.67 },
          { track_id: 3, class_name: 'cup', event_type: 'OBJECT_ENTERED', zone: 'left', timestamp: new Date(Date.now() - 1800000).toISOString(), confidence: 0.82 },
        ]);
      }
    };

    fetchTimeline();
    const interval = setInterval(fetchTimeline, 15000);
    return () => clearInterval(interval);
  }, [limit]);

  const formatTime = (ts) => {
    const d = new Date(ts);
    const now = new Date();
    const diffMs = now - d;
    const diffMin = Math.floor(diffMs / 60000);

    if (diffMin < 1) return 'Just now';
    if (diffMin < 60) return `${diffMin}m ago`;
    const diffH = Math.floor(diffMin / 60);
    if (diffH < 24) return `${diffH}h ago`;
    return d.toLocaleDateString();
  };

  const eventLabel = (type) => {
    switch (type) {
      case 'OBJECT_ENTERED': return 'appeared on desk';
      case 'OBJECT_MOVED': return 'moved';
      case 'OBJECT_LEFT': return 'left desk';
      default: return type;
    }
  };

  if (events.length === 0) {
    return (
      <div className="empty-state">
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
          <circle cx="12" cy="12" r="10" />
          <path d="M12 6v6l4 2" />
        </svg>
        <h3>No Events Yet</h3>
        <p>Object tracking events will appear here as items are detected on your desk.</p>
      </div>
    );
  }

  return (
    <div className="timeline-container">
      {events.map((event, i) => (
        <div key={`${event.track_id}-${event.timestamp}-${i}`} className="timeline-item">
          <div className={`timeline-icon ${eventStyles[event.event_type] || 'entered'}`}>
            {eventIcons[event.event_type] || '•'}
          </div>
          <div className="timeline-info">
            <div className="timeline-title">
              {event.class_name.replace('_', ' ')}
              <span style={{ fontWeight: 400, color: 'var(--text-muted)', marginLeft: '6px' }}>
                #{event.track_id}
              </span>
            </div>
            <div className="timeline-subtitle">
              {eventLabel(event.event_type)}
              {event.zone && ` • ${event.zone} zone`}
              {event.confidence > 0 && ` • ${(event.confidence * 100).toFixed(0)}%`}
            </div>
          </div>
          <div className="timeline-time">{formatTime(event.timestamp)}</div>
        </div>
      ))}
    </div>
  );
}

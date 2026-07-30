import { useState, useEffect, useRef, useCallback } from 'react';
import { createLiveSocket } from '../api/client';

/**
 * LiveFeed — WebSocket-powered live camera view with detection overlay.
 */
export default function LiveFeed({ compact = false }) {
  const [connected, setConnected] = useState(false);
  const [trackData, setTrackData] = useState(null);
  const imgRef = useRef(null);
  const wsRef = useRef(null);

  const handleData = useCallback((data) => {
    setTrackData(data);
  }, []);

  const handleFrame = useCallback((blob) => {
    if (imgRef.current) {
      const url = URL.createObjectURL(blob);
      imgRef.current.onload = () => URL.revokeObjectURL(url);
      imgRef.current.src = url;
    }
  }, []);

  const handleClose = useCallback(() => {
    setConnected(false);
    // Reconnect after 3 seconds
    setTimeout(() => connect(), 3000);
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
    }
    try {
      wsRef.current = createLiveSocket(handleData, handleFrame, handleClose);
      wsRef.current.onopen = () => setConnected(true);
    } catch (err) {
      console.error('Failed to connect WebSocket:', err);
    }
  }, [handleData, handleFrame, handleClose]);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  const trackCount = trackData?.tracks?.length || 0;

  return (
    <div className="live-feed-container" style={compact ? { aspectRatio: '16/9' } : {}}>
      {connected ? (
        <>
          <img ref={imgRef} className="live-feed-canvas" alt="Live desk view" />
          <div className="live-feed-overlay">
            <span className="live-feed-tag">
              <span className="dot"></span>
              LIVE
            </span>
            <span className="live-feed-tag" style={{ color: 'var(--accent-emerald)' }}>
              {trackCount} objects
            </span>
            {trackData?.posture && (
              <span
                className="live-feed-tag"
                style={{
                  color: trackData.posture.risk_level === 'good'
                    ? 'var(--status-good)'
                    : trackData.posture.risk_level === 'attention'
                    ? 'var(--status-attention)'
                    : 'var(--status-poor)',
                }}
              >
                Posture: {Math.round(trackData.posture.score)}
              </span>
            )}
          </div>
        </>
      ) : (
        <div className="live-feed-placeholder">
          <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z" />
            <circle cx="12" cy="13" r="4" />
          </svg>
          <p>Connecting to camera feed...</p>
          <p style={{ fontSize: '0.75rem', opacity: 0.5 }}>
            Ensure the backend is running on port 8000
          </p>
        </div>
      )}
    </div>
  );
}

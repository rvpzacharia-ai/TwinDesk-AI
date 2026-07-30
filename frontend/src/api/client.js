const API_BASE = '/api';
const WS_BASE = `ws://${window.location.host}`;

/**
 * Generic fetch wrapper with JSON parsing and error handling.
 */
async function request(endpoint, options = {}) {
  const url = `${API_BASE}${endpoint}`;
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });

  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`API Error ${res.status}: ${errorText}`);
  }

  return res.json();
}

export const api = {
  // Dashboard
  getDashboardStats: () => request('/analytics/dashboard'),
  getProductivity: (hours = 24) => request(`/analytics/productivity?hours=${hours}`),

  // Detections
  getCurrentObjects: () => request('/detections/current'),
  getObjectHistory: (name, hours = 24) => request(`/detections/history/${name}?hours=${hours}`),
  getTimeline: (hours = 24, limit = 50) => request(`/detections/timeline?hours=${hours}&limit=${limit}`),
  findObject: (name) => request(`/detections/find/${name}`),
  getObjectTypes: () => request('/detections/types'),

  // Posture
  getCurrentPosture: () => request('/posture/current'),
  getPostureHistory: (hours = 24) => request(`/posture/history?hours=${hours}`),
  getRecommendations: () => request('/posture/recommendations'),

  // Activity
  getCurrentActivity: () => request('/activity/current'),
  getActivityHistory: (hours = 24) => request(`/activity/history?hours=${hours}`),
  getActivitySummary: (hours = 24) => request(`/activity/summary?hours=${hours}`),

  // NL Query
  queryWorkspace: (question) =>
    request('/query', {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),

  // Status
  getStatus: () => request('/status'),
};

/**
 * Create a WebSocket connection for live feed.
 */
export function createLiveSocket(onData, onFrame, onClose) {
  const ws = new WebSocket(`${WS_BASE}/ws/live`);

  ws.onopen = () => {
    console.log('[WS] Connected to live feed');
  };

  ws.onmessage = (event) => {
    if (typeof event.data === 'string') {
      try {
        const data = JSON.parse(event.data);
        onData?.(data);
      } catch (e) {
        // Not JSON
      }
    } else if (event.data instanceof Blob) {
      onFrame?.(event.data);
    }
  };

  ws.onclose = () => {
    console.log('[WS] Disconnected from live feed');
    onClose?.();
  };

  ws.onerror = (err) => {
    console.error('[WS] Error:', err);
  };

  return ws;
}

export default api;

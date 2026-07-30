import { useLocation } from 'react-router-dom';

const pageTitles = {
  '/': 'Dashboard',
  '/live': 'Live View',
  '/analytics': 'Analytics',
  '/assistant': 'AI Assistant',
};

export default function Header() {
  const location = useLocation();
  const title = pageTitles[location.pathname] || 'TwinDesk AI';

  return (
    <header className="header">
      <h1 className="header-title">{title}</h1>
      <div className="header-actions">
        <div className="header-badge">
          <span className="live-dot"></span>
          Live
        </div>
        <div className="header-badge" style={{
          background: 'rgba(168, 85, 247, 0.1)',
          borderColor: 'rgba(168, 85, 247, 0.2)',
          color: '#a855f7',
        }}>
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <circle cx="12" cy="12" r="10" />
            <path d="M12 6v6l4 2" />
          </svg>
          {new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </div>
      </div>
    </header>
  );
}

import ChatPanel from '../components/ChatPanel';

export default function Assistant() {
  return (
    <div className="page-enter" style={{ height: 'calc(100vh - var(--header-height) - var(--space-xl) * 2)' }}>
      <ChatPanel />
    </div>
  );
}

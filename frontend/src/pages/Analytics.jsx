import ProductivityReport from '../components/ProductivityReport';
import ObjectTimeline from '../components/ObjectTimeline';
import ActivityChart from '../components/ActivityChart';

export default function Analytics() {
  return (
    <div className="page-enter">
      {/* Top: Productivity */}
      <div className="dashboard-grid">
        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Productivity Report</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Last 24 hours
            </span>
          </div>
          <div className="card-body">
            <ProductivityReport />
          </div>
        </div>

        <div className="glass-card">
          <div className="card-header">
            <h2 className="card-title">Activity Breakdown</h2>
            <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
              Distribution
            </span>
          </div>
          <div className="card-body">
            <ActivityChart mode="pie" />
          </div>
        </div>
      </div>

      {/* Bottom: Full-width Timeline */}
      <div className="glass-card" style={{ marginTop: 'var(--space-lg)' }}>
        <div className="card-header">
          <h2 className="card-title">Full Object Timeline</h2>
          <span style={{ fontSize: 'var(--font-xs)', color: 'var(--text-muted)' }}>
            All events (24h)
          </span>
        </div>
        <div className="card-body" style={{ paddingTop: 0 }}>
          <ObjectTimeline limit={50} />
        </div>
      </div>
    </div>
  );
}

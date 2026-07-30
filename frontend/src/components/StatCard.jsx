/**
 * StatCard — Animated statistics card with icon and value.
 */
export default function StatCard({ label, value, subtitle, icon, color = 'cyan' }) {
  return (
    <div className={`glass-card stat-card ${color}`}>
      <div className="stat-card-header">
        <span className="stat-card-label">{label}</span>
        <div className={`stat-card-icon ${color}`}>
          {icon}
        </div>
      </div>
      <div className={`stat-card-value ${color}`}>{value}</div>
      {subtitle && <div className="stat-card-subtitle">{subtitle}</div>}
    </div>
  );
}

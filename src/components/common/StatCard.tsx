interface Props {
  label: string;
  value: string | number;
  unit?: string;
  trend?: 'up' | 'down' | 'stable';
  alert?: boolean;
}

const trendColors: Record<string, string> = {
  up: 'var(--accent-red)',
  down: 'var(--accent-cyan)',
  stable: 'var(--text-secondary)',
};
const trendBg: Record<string, string> = {
  up: 'rgba(239, 68, 68, 0.1)',
  down: 'rgba(14, 246, 190, 0.1)',
  stable: 'rgba(132, 151, 176, 0.1)',
};
const trendArrows: Record<string, string> = {
  up: '↑', down: '↓', stable: '—',
};
const trendLabels: Record<string, string> = {
  up: '上升', down: '下降', stable: '平稳',
};

export default function StatCard({ label, value, unit, trend, alert }: Props) {
  return (
    <div style={{
      textAlign: 'center',
      padding: '14px 16px',
      background: alert ? 'rgba(239, 68, 68, 0.055)' : 'transparent',
      border: alert ? '1px solid rgba(239, 68, 68, 0.32)' : '1px solid transparent',
      borderRadius: 2,
      position: 'relative',
      overflow: 'hidden',
    }}>
      {/* Alert corner flag */}
      {alert && (
        <div style={{
          position: 'absolute',
          top: 0, right: 0,
          borderStyle: 'solid',
          borderWidth: '0 20px 20px 0',
          borderColor: 'transparent rgba(239, 68, 68, 0.45) transparent transparent',
        }} />
      )}

      {/* Label row */}
      <div style={{
        fontSize: 12,
        color: 'var(--text-secondary)',
        marginBottom: 10,
        letterSpacing: 1.4,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 8,
      }}>
        {alert ? (
          <span className="status-pulse-red" style={{
            width: 5, height: 5, borderRadius: '50%',
            background: 'var(--accent-red)', display: 'inline-block',
          }} />
        ) : (
          <span style={{ width: 8, height: 1, background: 'var(--border-strong)', display: 'inline-block' }} />
        )}
        {label}
        <span style={{
          width: 8, height: 1,
          background: alert ? 'rgba(239, 68, 68, 0.5)' : 'var(--border-strong)',
          display: 'inline-block',
        }} />
      </div>

      {/* Value — instrument readout style */}
      <div className="tabular-nums" style={{
        fontFamily: 'var(--font-mono)',
        fontSize: 36,
        fontWeight: 700,
        color: alert ? 'var(--accent-red)' : 'var(--text-primary)',
        lineHeight: 1.05,
        letterSpacing: -0.8,
        textShadow: alert
          ? '0 0 24px rgba(239, 68, 68, 0.35)'
          : '0 0 10px rgba(226, 232, 240, 0.14)',
        position: 'relative',
      }}>
        <span style={{
          position: 'absolute',
          left: '50%', top: '50%',
          transform: 'translate(-50%, -50%)',
          width: 90, height: 48,
          background: alert
            ? 'radial-gradient(ellipse, rgba(239,68,68,0.1) 0%, transparent 70%)'
            : 'radial-gradient(ellipse, rgba(14,246,190,0.06) 0%, transparent 70%)',
          pointerEvents: 'none',
        }} />
        <span style={{ position: 'relative' }}>
          {value}
          {unit && (
            <span style={{
              fontSize: 13.5,
              marginLeft: 4,
              fontWeight: 500,
              color: 'var(--text-secondary)',
              letterSpacing: 0.8,
            }}>
              {unit}
            </span>
          )}
        </span>
      </div>

      {/* Trend pill badge */}
      {trend && (
        <div style={{ marginTop: 10 }}>
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 4,
            fontSize: 12,
            padding: '2px 9px',
            borderRadius: 2,
            color: trendColors[trend],
            background: trendBg[trend],
            border: `1px solid ${trendColors[trend]}40`,
            fontWeight: 500,
            letterSpacing: 0.5,
          }}>
            {trendArrows[trend]} {trendLabels[trend]}
          </span>
        </div>
      )}
    </div>
  );
}

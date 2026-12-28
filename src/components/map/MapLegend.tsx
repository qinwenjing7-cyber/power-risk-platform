import type { RiskLevel } from '../../types';
import { RISK_COLORS, RISK_LABELS } from '../../types';

const levels: RiskLevel[] = ['low', 'moderate', 'medium', 'high', 'critical'];

export default function MapLegend() {
  return (
    <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}>
      <span style={{ fontSize: 11.5, color: 'var(--text-dim)', letterSpacing: 0.6, whiteSpace: 'nowrap' }}>
        风险等级
      </span>
      {levels.map((level) => (
        <div key={level} style={{ display: 'flex', alignItems: 'center', gap: 4, whiteSpace: 'nowrap' }}>
          <span style={{
            width: 9, height: 9,
            background: RISK_COLORS[level],
            display: 'inline-block',
            border: `1px solid ${RISK_COLORS[level]}40`,
            boxShadow: `0 0 4px ${RISK_COLORS[level]}40`,
            flexShrink: 0,
          }} />
          <span style={{ fontSize: 11.5, color: 'var(--text-secondary)', letterSpacing: 0.3, whiteSpace: 'nowrap' }}>
            {RISK_LABELS[level]}
          </span>
        </div>
      ))}
    </div>
  );
}

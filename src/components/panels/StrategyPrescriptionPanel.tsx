import DataPanel from '../common/DataPanel';
import type { StrategyPrescription } from '../../utils/strategyEngine';

interface Props {
  prescription: StrategyPrescription | null;
  cityName: string;
}

export default function StrategyPrescriptionPanel({ prescription, cityName }: Props) {
  if (!prescription) return null;

  return (
    <DataPanel
      title={`${cityName} · 分级保供与低碳处方`}
      accent={prescription.alertTier === 'tier3_normal' ? 'cyan' : 'amber'}
      extra={
        <span
          className="hud-badge"
          style={{
            color: prescription.badgeColor,
            background: `${prescription.badgeColor}18`,
            border: `1px solid ${prescription.badgeColor}4d`,
            whiteSpace: 'nowrap',
          }}
        >
          {prescription.alertTier === 'tier1_emergency'
            ? '一级应急'
            : prescription.alertTier === 'tier2_alarp'
              ? '二级优化'
              : '三级常规'}
        </span>
      }
    >
      {/* Tier banner */}
      <div style={{
        padding: '6px 10px',
        marginBottom: 10,
        borderRadius: 2,
        background: `linear-gradient(90deg, ${prescription.badgeColor}1c, transparent)`,
        borderLeft: `3px solid ${prescription.badgeColor}`,
        fontSize: 13,
        color: prescription.badgeColor,
        fontWeight: 600,
        letterSpacing: 0.5,
      }}>
        {prescription.badgeText}
      </div>

      {/* Diagnosis headline */}
      <div style={{
        fontSize: 13,
        color: 'var(--text-secondary)',
        lineHeight: 1.65,
        marginBottom: 10,
      }}>
        {prescription.headline}
      </div>

      {/* Source / Grid / Load / Storage action rows */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 7 }}>
        {prescription.actions.map((item) => (
          <div
            key={item.side}
            style={{
              padding: '7px 10px',
              background: 'rgba(13, 21, 39, 0.62)',
              border: '1px solid rgba(30, 46, 78, 0.78)',
              borderLeft: `2px solid ${item.color}`,
              borderRadius: '0 2px 2px 0',
            }}
          >
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              gap: 8, marginBottom: 3,
            }}>
              <span style={{ fontSize: 12.5, fontWeight: 700, color: item.color, letterSpacing: 0.6 }}>
                {item.side}
              </span>
              <span className="tabular-nums" style={{
                fontSize: 11.5, fontFamily: 'var(--font-mono)',
                color: 'var(--text-primary)',
                background: `${item.color}16`,
                border: `1px solid ${item.color}38`,
                padding: '1px 6px',
                borderRadius: 2,
                whiteSpace: 'nowrap',
              }}>
                {item.impactTag}
              </span>
            </div>
            <div style={{ fontSize: 12.5, color: 'var(--text-secondary)', lineHeight: 1.55 }}>
              {item.action}
            </div>
          </div>
        ))}
      </div>
    </DataPanel>
  );
}

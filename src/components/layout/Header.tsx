import { useClock } from '../../hooks/useClock';
import StatusLight from '../common/StatusLight';
import RefreshButton from '../common/RefreshButton';
import BrandLogo from '../common/BrandLogo';

interface Props {
  lastUpdate: Date | null;
  refreshing: boolean;
  onRefresh: () => void;
}

const WEEKDAYS = ['周日', '周一', '周二', '周三', '周四', '周五', '周六'];

export default function Header({ lastUpdate, refreshing, onRefresh }: Props) {
  const now = useClock();
  const clockString = now.toLocaleTimeString('zh-CN', { hour12: false });
  const dateString = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')} ${WEEKDAYS[now.getDay()]}`;

  return (
    <header style={{
      height: 'var(--header-height)',
      background: 'linear-gradient(180deg, rgba(10, 17, 34, 0.96) 0%, rgba(6, 11, 22, 0.92) 100%)',
      backdropFilter: 'blur(8px)',
      borderBottom: '1px solid var(--border-color)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 24px',
      flexShrink: 0,
      position: 'relative',
      zIndex: 10,
      boxShadow: '0 6px 24px rgba(0, 0, 0, 0.35)',
    }}>
      {/* Top global line */}
      <div className="top-accent-line" />

      {/* Bottom dual-tone glow */}
      <div style={{
        position: 'absolute', bottom: -1, left: 0, right: 0, height: 1,
        background: 'linear-gradient(90deg, transparent 0%, var(--accent-amber) 12%, transparent 40%, var(--accent-cyan) 62%, transparent 88%, var(--accent-amber) 100%)',
        opacity: 0.45,
      }} />

      {/* === LEFT === */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 18 }}>
        {/* Logo emblem */}
        <div style={{
          width: 38, height: 38,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          border: '1px solid rgba(240, 165, 0, 0.65)',
          background: 'radial-gradient(circle, rgba(240, 165, 0, 0.16) 0%, rgba(240, 165, 0, 0.04) 100%)',
          boxShadow: '0 0 14px rgba(240, 165, 0, 0.16), inset 0 0 8px rgba(240, 165, 0, 0.08)',
          position: 'relative',
        }}>
          <span style={{ position: 'absolute', top: -1, left: -1, width: 7, height: 1, background: 'var(--accent-amber)' }} />
          <span style={{ position: 'absolute', top: -1, left: -1, width: 1, height: 7, background: 'var(--accent-amber)' }} />
          <span style={{ position: 'absolute', bottom: -1, right: -1, width: 7, height: 1, background: 'var(--accent-amber)' }} />
          <span style={{ position: 'absolute', bottom: -1, right: -1, width: 1, height: 7, background: 'var(--accent-amber)' }} />
          <BrandLogo size={20} />
        </div>

        {/* Title */}
        <div>
          <div style={{
            fontSize: 18, fontWeight: 700,
            letterSpacing: 3.2,
            color: 'var(--text-primary)',
            lineHeight: 1.2,
            textShadow: '0 0 16px rgba(226, 232, 240, 0.15)',
          }}>
            电力系统供需风险预警平台
          </div>
          <div style={{
            fontSize: 10, color: 'var(--text-dim)',
            letterSpacing: 1.4,
            fontFamily: 'var(--font-mono)',
            marginTop: 1,
          }}>
            ANHUI · SUPPLY-DEMAND RISK EARLY WARNING SYSTEM
          </div>
        </div>

        {/* Province tag */}
        <span style={{
          fontSize: 11.5, fontWeight: 600,
          padding: '4px 12px',
          border: '1px solid rgba(240, 165, 0, 0.5)',
          background: 'linear-gradient(90deg, rgba(240, 165, 0, 0.12), rgba(240, 165, 0, 0.04))',
          color: 'var(--accent-amber)',
          letterSpacing: 2.5,
          borderRadius: 2,
          boxShadow: '0 0 10px rgba(240, 165, 0, 0.08)',
          whiteSpace: 'nowrap',
        }}>
          安 徽 省
        </span>
      </div>

      {/* === RIGHT === */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 14 }}>
        {/* Data feed pills */}
        <div style={{ display: 'flex', gap: 8 }}>
          {[
            { label: '实时气象 · 网关在线', color: 'var(--accent-cyan)', pulse: 'status-pulse-cyan' },
            { label: '历史归档 · 已同步', color: 'var(--accent-amber)', pulse: 'status-pulse-amber' },
            { label: '供需引擎 · 运行中', color: 'var(--accent-cyan)', pulse: 'status-pulse-cyan' },
          ].map((f) => (
            <div key={f.label} style={{
              display: 'flex', alignItems: 'center', gap: 6,
              fontSize: 11.5, padding: '3px 8px',
              background: 'rgba(13, 21, 39, 0.72)',
              border: '1px solid rgba(30, 46, 78, 0.8)',
              borderRadius: 2,
              whiteSpace: 'nowrap',
            }}>
              <span className={f.pulse} style={{
                width: 5, height: 5, borderRadius: '50%',
                background: f.color, display: 'inline-block',
              }} />
              <span style={{ color: 'var(--text-secondary)', letterSpacing: 0.3 }}>{f.label}</span>
            </div>
          ))}
        </div>

        <span style={{ width: 1, height: 22, background: 'var(--border-color)' }} />

        <StatusLight status="online" />

        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end', lineHeight: 1.15 }}>
          <span className="tabular-nums" style={{
            fontSize: 16.5,
            fontFamily: 'var(--font-mono)',
            color: 'var(--accent-cyan)',
            letterSpacing: 1,
            fontWeight: 700,
            textShadow: '0 0 10px rgba(14, 246, 190, 0.32)',
          }}>
            {clockString}
          </span>
          <span className="tabular-nums" style={{
            fontSize: 10.5,
            fontFamily: 'var(--font-mono)',
            color: 'var(--text-dim)',
            letterSpacing: 0.5,
            whiteSpace: 'nowrap',
          }}>
            {dateString}
          </span>
        </div>

        <span style={{ width: 1, height: 22, background: 'var(--border-color)' }} />

        <RefreshButton onRefresh={onRefresh} refreshing={refreshing} lastUpdate={lastUpdate} />
      </div>
    </header>
  );
}

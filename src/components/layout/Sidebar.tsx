import { NavLink, useLocation } from 'react-router-dom';
import BrandLogo from '../common/BrandLogo';

const navItems = [
  { path: '/',            label: '总览仪表盘',     marker: '01', coord: 'OVERVIEW-HUD' },
  { path: '/factors',     label: '保供影响因素',   marker: '02', coord: 'FACTOR-ANALYSIS' },
  { path: '/longterm',    label: '中长期风险分析', marker: '03', coord: '2026-2035' },
  { path: '/shortterm',   label: '短期风险预警',   marker: '04', coord: 'WEEKLY-FORECAST' },
];

export default function Sidebar() {
  const location = useLocation();

  return (
    <aside style={{
      width: 'var(--sidebar-width)',
      height: '100%',
      background: 'linear-gradient(180deg, rgba(8, 14, 28, 0.96) 0%, rgba(5, 10, 20, 0.98) 100%)',
      borderRight: '1px solid var(--border-color)',
      display: 'flex',
      flexDirection: 'column',
      flexShrink: 0,
      position: 'relative',
    }}>
      {/* Right edge accent glow */}
      <div style={{
        position: 'absolute', right: -1, top: 0, bottom: 0, width: 1,
        background: 'linear-gradient(180deg, transparent 0%, var(--accent-amber) 22%, var(--accent-cyan) 78%, transparent 100%)',
        opacity: 0.25,
        pointerEvents: 'none',
      }} />

      {/* === LOGO ZONE === */}
      <div style={{
        padding: '22px 18px 18px',
        borderBottom: '1px solid var(--border-color)',
        position: 'relative',
      }}>
        <span style={{ position: 'absolute', top: 0, right: 0, width: 16, height: 16, borderTop: '1px solid rgba(240,165,0,0.35)', borderRight: '1px solid rgba(240,165,0,0.35)', pointerEvents: 'none' }} />

        <div style={{ display: 'flex', alignItems: 'center', gap: 11 }}>
          <div style={{
            width: 40, height: 40,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            border: '1px solid rgba(240, 165, 0, 0.6)',
            background: 'radial-gradient(circle, rgba(240, 165, 0, 0.14) 0%, rgba(240, 165, 0, 0.04) 100%)',
            boxShadow: 'inset 0 0 10px rgba(240, 165, 0, 0.08)',
            position: 'relative',
          }}>
            <span style={{
              position: 'absolute', top: -1, left: 6, right: 6, height: 1,
              background: 'var(--accent-amber)', opacity: 0.65,
            }} />
            <BrandLogo size={22} />
          </div>
          <div>
            <div style={{ fontSize: 15, fontWeight: 700, color: 'var(--text-primary)', letterSpacing: 2 }}>
              电力预警
            </div>
            <div style={{ fontSize: 10, color: 'var(--text-dim)', letterSpacing: 1, marginTop: 1, fontFamily: 'var(--font-mono)' }}>
              POWER RISK SYSTEM
            </div>
          </div>
        </div>
      </div>

      {/* === NAV === */}
      <nav style={{ display: 'flex', flexDirection: 'column', padding: '14px 0', flex: 1 }}>
        <div style={{
          padding: '6px 18px 10px',
          fontSize: 10, color: 'var(--text-dim)',
          letterSpacing: 2.2,
          display: 'flex', alignItems: 'center', gap: 8,
          fontFamily: 'var(--font-mono)',
        }}>
          <span style={{ width: 10, height: 1, background: 'var(--border-strong)' }} />
          NAVIGATION
        </div>

        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <NavLink
              key={item.path}
              to={item.path}
              className={`sidebar-nav-link${isActive ? ' active' : ''}`}
            >
              {isActive && (
                <div style={{
                  position: 'absolute', left: -3, top: 0, bottom: 0, width: 3,
                  background: 'var(--accent-amber)',
                  boxShadow: '0 0 10px rgba(240,165,0,0.65), 0 0 20px rgba(240,165,0,0.32)',
                }} />
              )}

              <span style={{
                fontFamily: 'var(--font-mono)',
                fontSize: 11.5,
                fontWeight: 700,
                color: isActive ? 'var(--accent-amber)' : 'var(--text-dim)',
                width: 20,
                opacity: isActive ? 1 : 0.55,
              }}>
                {item.marker}
              </span>

              <div style={{ flex: 1 }}>
                <div style={{
                  fontSize: 14,
                  fontWeight: isActive ? 600 : 400,
                  letterSpacing: 0.4,
                  whiteSpace: 'nowrap',
                }}>
                  {item.label}
                </div>
                <div style={{
                  fontSize: 10,
                  color: isActive ? 'rgba(240,165,0,0.62)' : 'var(--text-dim)',
                  letterSpacing: 0.4,
                  marginTop: 1,
                  fontFamily: 'var(--font-mono)',
                }}>
                  {item.coord}
                </div>
              </div>

              {isActive && (
                <span style={{ color: 'var(--accent-amber)', fontSize: 11, opacity: 0.85 }}>
                  ▶
                </span>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* === FOOTER === */}
      <div style={{
        padding: '14px 18px',
        borderTop: '1px solid var(--border-color)',
        background: 'rgba(10, 16, 31, 0.45)',
      }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 6 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <span className="status-pulse-cyan" style={{
              width: 5, height: 5, borderRadius: '50%',
              background: 'var(--accent-cyan)',
              display: 'inline-block',
            }} />
            <span style={{ fontSize: 11, color: 'var(--accent-cyan)', letterSpacing: 1, fontFamily: 'var(--font-mono)' }}>
              SYS.ONLINE
            </span>
          </div>
          <span className="signal-bars" aria-hidden="true">
            <span /><span /><span /><span />
          </span>
        </div>
        <div style={{ fontSize: 10, color: 'var(--text-dim)', letterSpacing: 0.5, fontFamily: 'var(--font-mono)' }}>
          16 CITIES · ARCHIVE ON
        </div>
      </div>
    </aside>
  );
}

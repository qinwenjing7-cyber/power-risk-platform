import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import DataPanel from '../components/common/DataPanel';
import StatCard from '../components/common/StatCard';
import { useDataFetch } from '../hooks/useDataFetch';
import type { DominantRisk, RiskLevel, SupplyDemandAllData } from '../types';
import { RISK_COLORS, RISK_LABELS } from '../types';
import { scoreToRiskLevel } from '../utils/mockData';

const quickNavItems = [
  { path: '/factors', code: '02', title: '保供影响因素', desc: '实时气象 · 电源 · 负荷 · 雷达权重', accent: 'var(--accent-cyan)' },
  { path: '/longterm', code: '03', title: '中长期风险分析', desc: '2026–2035 趋势评估 · 城市排名', accent: 'var(--accent-amber)' },
  { path: '/shortterm', code: '04', title: '短期风险预警', desc: 'ALARP 双维预警 · 闭环供需调度', accent: 'var(--accent-amber)' },
];

const DOM_TAG: Record<DominantRisk, { text: string; color: string }> = {
  supply: { text: '保供', color: '#f97316' },
  curtailment: { text: '消纳', color: '#0ef6be' },
  safe: { text: '均衡', color: '#22c55e' },
};

export default function OverviewPage() {
  const navigate = useNavigate();
  const { data: supplyData } = useDataFetch<SupplyDemandAllData>('/data/supply-demand-all.json');

  const province = supplyData?.provinceSummary ?? null;

  const rankingRows = useMemo(() => {
    if (!supplyData?.cities?.length) return [];
    return supplyData.cities
      .map((c) => {
        const s = c.summary;
        const score = s?.riskScore ?? 3.0;
        const level: RiskLevel = s?.riskLevel ?? scoreToRiskLevel(score);
        return {
          city: c.city,
          score,
          level,
          dominantRisk: s?.dominantRisk ?? ('safe' as DominantRisk),
          co2AvoidedT: s?.todayCo2AvoidedT ?? 0,
        };
      })
      .sort((a, b) => b.score - a.score);
  }, [supplyData]);

  const capacitySummary = useMemo(() => {
    if (!supplyData?.cities?.length) return null;
    let pv = 0;
    let wind = 0;
    let thermal = 0;
    let storage = 0;
    for (const c of supplyData.cities) {
      pv += c.capacity.pv;
      wind += c.capacity.wind;
      thermal += c.capacity.thermal;
      storage += c.capacity.storage ?? 0;
    }
    return {
      pvGW: (pv / 1000).toFixed(1),
      windGW: (wind / 1000).toFixed(1),
      thermalGW: (thermal / 1000).toFixed(1),
      storageGW: (storage / 1000).toFixed(1),
      anchorDate: supplyData.anchorDate || supplyData.generatedAt.slice(0, 10),
    };
  }, [supplyData]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, height: '100%', overflow: 'auto' }}>
      {/* Top KPI cards — driven by real V3-ALARP model output */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16 }}>
        <div className="stagger-1" style={{ height: '100%' }}><DataPanel accent="cyan" style={{ height: '100%' }}>
          <StatCard
            label="全省短期风险指数"
            value={province ? province.avgRiskScore.toFixed(1) : '—'}
            unit="分"
            trend={province && province.avgRiskScore >= 40 ? 'up' : 'down'}
          />
        </DataPanel></div>
        <div className="stagger-2" style={{ height: '100%' }}><DataPanel accent="amber" style={{ height: '100%' }}>
          <StatCard
            label="ALARP 关注/预警城市"
            value={province ? `${province.watchCityCount}/${province.alertCityCount}` : '—'}
            unit="关注/高风险"
            trend={province && province.alertCityCount > 0 ? 'up' : 'stable'}
            alert={Boolean(province && province.alertCityCount > 0)}
          />
        </DataPanel></div>
        <div className="stagger-2" style={{ height: '100%' }}><DataPanel accent="cyan" style={{ height: '100%' }}>
          <StatCard
            label="单日绿电减排 CO₂"
            value={province ? (province.todayCo2AvoidedT >= 10000 ? (province.todayCo2AvoidedT / 10000).toFixed(2) : province.todayCo2AvoidedT.toFixed(0)) : '—'}
            unit={province && province.todayCo2AvoidedT >= 10000 ? '万吨' : 'tCO₂'}
            trend="down"
          />
        </DataPanel></div>
        <div className="stagger-3" style={{ height: '100%' }}><DataPanel accent="amber" style={{ height: '100%' }}>
          <StatCard
            label="单日绿电消纳占比"
            value={province ? province.todayGreenPenetrationPct.toFixed(1) : '—'}
            unit="%"
            trend="stable"
          />
        </DataPanel></div>
      </div>

      {/* Main panels */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.08fr 0.92fr', gap: 18, flex: 1, minHeight: 0 }}>
        {/* Left: Quick nav + live dataset telemetry */}
        <DataPanel
          title="平台概览 · 模块调度"
          accent="cyan"
          extra={<span className="hud-badge hud-badge-cyan">{supplyData?.modelVersion || 'V3-ALARP'}</span>}
          style={{ display: 'flex', flexDirection: 'column', gap: 18 }}
        >
          <div style={{ color: 'var(--text-secondary)', fontSize: 14.5, lineHeight: 1.9 }}>
            <p>
              本平台面向 <strong style={{ color: 'var(--accent-amber)' }}>安徽省 16 市</strong>，
              基于经过 PVGIS 2023 全年数据与省统计公报校核的 <strong style={{ color: 'var(--accent-cyan)' }}>V3 源-网-荷-储闭环模型</strong>，
              同步量化<strong>保供缺口风险</strong>、<strong>弃风光消纳风险</strong>与<strong>双碳减排效益</strong>。
            </p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            {quickNavItems.map((item) => (
              <div
                key={item.path}
                className="quick-nav-card"
                onClick={() => navigate(item.path)}
              >
                <div style={{
                  fontSize: 22, fontWeight: 700, fontFamily: 'var(--font-mono)',
                  letterSpacing: 2, marginBottom: 8, color: item.accent,
                  textShadow: `0 0 12px ${item.accent}44`,
                }}>
                  {item.code}
                </div>
                <div style={{
                  width: 22, height: 1, background: item.accent,
                  margin: '0 auto 10px', opacity: 0.55,
                }} />
                <div style={{ fontSize: 15, fontWeight: 600, color: 'var(--text-primary)', marginBottom: 6 }}>
                  {item.title}
                </div>
                <div style={{ fontSize: 12, color: 'var(--text-dim)', lineHeight: 1.5, marginBottom: 10 }}>
                  {item.desc}
                </div>
                <div className="quick-nav-arrow" style={{ fontSize: 12.5, color: item.accent, fontFamily: 'var(--font-mono)' }}>
                  进入模块 →
                </div>
              </div>
            ))}
          </div>

          {/* Live dataset telemetry strip */}
          <div style={{ marginTop: 'auto' }}>
            <div style={{
              fontSize: 11.5, color: 'var(--text-dim)', letterSpacing: 1.2, marginBottom: 8,
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            }}>
              <span>安徽省建模装机结构 (对标 2024–2025 统计公报)</span>
              {capacitySummary && (
                <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--accent-cyan)' }}>
                  锚定 {capacitySummary.anchorDate}
                </span>
              )}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10 }}>
              <div className="hud-metric-tile">
                <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>全省光伏装机</div>
                <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 21, fontWeight: 700, color: 'var(--accent-amber)' }}>
                  {capacitySummary ? capacitySummary.pvGW : '—'} <span style={{ fontSize: 12, fontWeight: 400, color: 'var(--text-secondary)' }}>GW</span>
                </div>
              </div>
              <div className="hud-metric-tile">
                <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>全省风电装机</div>
                <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 21, fontWeight: 700, color: 'var(--accent-cyan)' }}>
                  {capacitySummary ? capacitySummary.windGW : '—'} <span style={{ fontSize: 12, fontWeight: 400, color: 'var(--text-secondary)' }}>GW</span>
                </div>
              </div>
              <div className="hud-metric-tile">
                <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>全省火电装机</div>
                <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 21, fontWeight: 700, color: '#f97316' }}>
                  {capacitySummary ? capacitySummary.thermalGW : '—'} <span style={{ fontSize: 12, fontWeight: 400, color: 'var(--text-secondary)' }}>GW</span>
                </div>
              </div>
              <div className="hud-metric-tile">
                <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>抽蓄/新型储能</div>
                <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 21, fontWeight: 700, color: '#60a5fa' }}>
                  {capacitySummary ? capacitySummary.storageGW : '—'} <span style={{ fontSize: 12, fontWeight: 400, color: 'var(--text-secondary)' }}>GW</span>
                </div>
              </div>
            </div>
            <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginTop: 8 }}>
              今日全省绿电替代标煤约 <strong style={{ color: 'var(--accent-amber)', fontFamily: 'var(--font-mono)' }}>{province ? province.todayCoalSavedTce.toFixed(0) : '—'}</strong> tce ·
              保供风险主导 <strong>{province?.supplyWarnCount ?? 0}</strong> 市 · 消纳风险主导 <strong>{province?.curtailWarnCount ?? 0}</strong> 市。
            </div>
          </div>
        </DataPanel>

        {/* Right: Real-time status + ALARP model ranking */}
        <DataPanel
          title="城市短期风险排行 · ALARP 实测"
          accent="amber"
          extra={<span className="hud-badge hud-badge-dim">点击查看详情</span>}
          style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}
        >
          <div style={{
            display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px 18px',
            fontSize: 13, color: 'var(--text-secondary)',
            marginBottom: 14, padding: '10px 12px',
            background: 'rgba(13, 21, 39, 0.55)',
            border: '1px solid rgba(30, 46, 78, 0.75)',
            borderRadius: 2,
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>模型版本</span><span style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>V3-ALARP</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>天气网关</span><span style={{ color: 'var(--accent-cyan)' }}>● 代理安全</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>数据归档</span><span style={{ color: 'var(--accent-amber)' }}>● 已开启</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between' }}>
              <span>覆盖范围</span><span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-primary)' }}>16 / 16 市</span>
            </div>
          </div>

          <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 8, letterSpacing: 1 }}>
            短期风险评分 · 预测窗口峰值
          </div>
          <div style={{ flex: 1, minHeight: 0, maxHeight: 330, overflow: 'auto', paddingRight: 4 }}>
            {rankingRows.map((c, i) => {
              const color = RISK_COLORS[c.level];
              const dom = DOM_TAG[c.dominantRisk];
              return (
                <div
                  key={c.city}
                  className="hud-rank-row"
                  onClick={() => navigate('/shortterm')}
                  style={{
                    display: 'grid',
                    gridTemplateColumns: '26px 68px 40px 1fr 110px',
                    alignItems: 'center',
                    gap: 6,
                    padding: '6px 8px',
                    marginBottom: 2,
                    cursor: 'pointer',
                    borderLeft: `2px solid ${i < 3 ? color : 'transparent'}`,
                    borderRadius: '0 2px 2px 0',
                  }}
                >
                  <span style={{
                    fontFamily: 'var(--font-mono)', fontSize: 11.5,
                    fontWeight: i < 3 ? 700 : 500,
                    color: i < 3 ? color : 'var(--text-dim)',
                  }}>
                    {String(i + 1).padStart(2, '0')}
                  </span>
                  <span style={{ color: 'var(--text-primary)', fontSize: 13.5, whiteSpace: 'nowrap' }}>{c.city}</span>
                  <span style={{
                    fontSize: 11, textAlign: 'center', color: dom.color,
                    border: `1px solid ${dom.color}44`, borderRadius: 2, padding: '0 3px',
                    whiteSpace: 'nowrap',
                  }}>
                    {dom.text}
                  </span>
                  <div style={{ height: 5, background: 'rgba(26, 38, 64, 0.8)', borderRadius: 1, overflow: 'hidden' }}>
                    <div style={{
                      width: `${Math.min(100, c.score)}%`,
                      height: '100%',
                      background: `linear-gradient(90deg, ${color}88, ${color})`,
                      borderRadius: 1,
                    }} />
                  </div>
                  <span className="tabular-nums" style={{
                    fontFamily: 'var(--font-mono)', color, fontSize: 12.5, fontWeight: 600, textAlign: 'right',
                    whiteSpace: 'nowrap',
                  }}>
                    {c.score.toFixed(1)} · {RISK_LABELS[c.level]}
                  </span>
                </div>
              );
            })}
          </div>
        </DataPanel>
      </div>
    </div>
  );
}

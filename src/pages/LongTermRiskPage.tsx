import { useState, useMemo } from 'react';
import DataPanel from '../components/common/DataPanel';
import AnhuiRiskMap from '../components/map/AnhuiRiskMap';
import MapLegend from '../components/map/MapLegend';
import RiskTimeline from '../components/charts/RiskTimeline';
import { useDataFetch } from '../hooks/useDataFetch';
import type { DominantRisk, FactorsLongTermData, LongTermPathwayId } from '../types';
import { RISK_COLORS, RISK_LABELS } from '../types';
import { scoreToRiskLevel } from '../utils/mockData';

type LongTermRiskMode = 'composite' | 'supply' | 'curtailment';

const rightPanelAccent = 'rgba(240, 165, 0, 0.55)';

const PATHWAY_OPTIONS: { id: LongTermPathwayId; label: string }[] = [
  { id: 'baseline', label: '基准规划' },
  { id: 'high_re', label: '高比例新能源' },
  { id: 'coordinated', label: '源网荷储协同' },
];

const MODE_OPTIONS: { key: LongTermRiskMode; label: string; scoreKey: 'riskScore' | 'supplyRiskScore' | 'curtailRiskScore' }[] = [
  { key: 'composite', label: '综合 CRI', scoreKey: 'riskScore' },
  { key: 'supply', label: '保供缺电', scoreKey: 'supplyRiskScore' },
  { key: 'curtailment', label: '弃风光消纳', scoreKey: 'curtailRiskScore' },
];

const DOM_LABELS: Record<DominantRisk, { text: string; color: string }> = {
  supply: { text: '保供主导', color: '#f97316' },
  curtailment: { text: '消纳主导', color: '#0ef6be' },
  safe: { text: '安全均衡', color: '#22c55e' },
};

export default function LongTermRiskPage() {
  const { data: modelData } = useDataFetch<FactorsLongTermData>('/data/factors-longterm.json');
  const [pathwayId, setPathwayId] = useState<LongTermPathwayId>('coordinated');
  const [riskMode, setRiskMode] = useState<LongTermRiskMode>('composite');
  const [selectedYear, setSelectedYear] = useState(2030);
  const [selectedCity, setSelectedCity] = useState('合肥市');

  const activePathway = modelData?.longTerm?.[pathwayId] ?? null;
  const activeModeMeta = MODE_OPTIONS.find((m) => m.key === riskMode)!;

  const yearRecords = useMemo(() => {
    if (!activePathway) return [];
    return activePathway.records.filter((d) => d.forecastYear === selectedYear);
  }, [activePathway, selectedYear]);

  const yearData = useMemo(
    () =>
      yearRecords.map((d) => {
        const raw = d[activeModeMeta.scoreKey];
        const score = typeof raw === 'number' ? raw : d.riskScore;
        return {
          name: d.city,
          riskScore: score,
          riskLevel: scoreToRiskLevel(score),
        };
      }),
    [yearRecords, activeModeMeta.scoreKey],
  );

  const cityData = useMemo(() => {
    if (!activePathway) return [];
    return activePathway.records
      .filter((d) => d.city === selectedCity)
      .sort((a, b) => a.forecastYear - b.forecastYear);
  }, [activePathway, selectedCity]);

  const cityRanking = useMemo(
    () => [...yearData].sort((a, b) => b.riskScore - a.riskScore),
    [yearData],
  );

  const selectedCityYearData = yearRecords.find((d) => d.city === selectedCity) ?? null;
  const selectedModeScore = selectedCityYearData
    ? (typeof selectedCityYearData[activeModeMeta.scoreKey] === 'number'
        ? selectedCityYearData[activeModeMeta.scoreKey]!
        : selectedCityYearData.riskScore)
    : 0;
  const selectedModeLevel = scoreToRiskLevel(selectedModeScore);
  const provSummary = activePathway?.provinceByYear?.[String(selectedYear)] ?? null;
  const modeAvgScore = useMemo(() => {
    if (!yearData.length) return 0;
    return yearData.reduce((s, d) => s + d.riskScore, 0) / yearData.length;
  }, [yearData]);
  const modeHighCount = useMemo(
    () => yearData.filter((d) => d.riskScore >= 60).length,
    [yearData],
  );
  const domMeta = DOM_LABELS[selectedCityYearData?.dominantRisk ?? 'safe'];

  return (
    <div style={{ display: 'flex', gap: 20, height: '100%' }}>
      {/* Left: Map */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16, minWidth: 0 }}>
        <DataPanel
          title="安徽省中长期供需风险地图"
          accent="cyan"
          extra={
            <span className="hud-badge hud-badge-amber">
              {selectedYear}年 · {activePathway?.label ?? '演化模型'}
            </span>
          }
          style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}
        >
          {/* Compact toolbar */}
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            gap: 8, marginBottom: 8, flexShrink: 0, flexWrap: 'wrap',
          }}>
            <MapLegend />
            <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 12.5, color: 'var(--text-dim)', letterSpacing: 0.4, whiteSpace: 'nowrap' }}>
                预测年份
              </span>
              <select
                className="hud-select"
                value={selectedYear}
                onChange={(e) => setSelectedYear(Number(e.target.value))}
              >
                {Array.from({ length: 10 }, (_, i) => 2026 + i).map((y) => (
                  <option key={y} value={y}>{y}年</option>
                ))}
              </select>
            </div>
          </div>

          {/* Pathway & risk mode controls */}
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            gap: 8, marginBottom: 8, flexShrink: 0, flexWrap: 'wrap',
          }}>
            <div style={{
              display: 'inline-flex',
              border: '1px solid var(--border-color)',
              borderRadius: 2,
              overflow: 'hidden',
              background: 'rgba(13, 21, 39, 0.8)',
            }}>
              {PATHWAY_OPTIONS.map((p) => (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => setPathwayId(p.id)}
                  style={{
                    padding: '4px 10px',
                    fontSize: 12,
                    border: 'none',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap',
                    fontFamily: 'inherit',
                    background: pathwayId === p.id ? 'rgba(14, 246, 190, 0.16)' : 'transparent',
                    color: pathwayId === p.id ? 'var(--accent-cyan)' : 'var(--text-secondary)',
                    fontWeight: pathwayId === p.id ? 600 : 400,
                    transition: 'all 0.18s',
                  }}
                >
                  {p.label}
                </button>
              ))}
            </div>

            <div style={{
              display: 'inline-flex',
              border: '1px solid var(--border-color)',
              borderRadius: 2,
              overflow: 'hidden',
              background: 'rgba(13, 21, 39, 0.8)',
            }}>
              {MODE_OPTIONS.map((m) => (
                <button
                  key={m.key}
                  type="button"
                  onClick={() => setRiskMode(m.key)}
                  style={{
                    padding: '4px 10px',
                    fontSize: 12,
                    border: 'none',
                    cursor: 'pointer',
                    whiteSpace: 'nowrap',
                    fontFamily: 'inherit',
                    background: riskMode === m.key ? 'rgba(240, 165, 0, 0.18)' : 'transparent',
                    color: riskMode === m.key ? 'var(--accent-amber)' : 'var(--text-secondary)',
                    fontWeight: riskMode === m.key ? 600 : 400,
                    transition: 'all 0.18s',
                  }}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          <AnhuiRiskMap
            data={yearData}
            selectedCity={selectedCity}
            onCityClick={(city) => setSelectedCity(city.name)}
          />
        </DataPanel>
      </div>

      {/* Right: Details drawer */}
      <div className="hud-drawer" style={{ width: 'clamp(430px, 38vw, 540px)', height: '100%', display: 'flex', flexDirection: 'column', flexShrink: 0 }}>
        <span style={{ position: 'absolute', top: -1, left: -1, width: 12, height: 12, borderTop: `2px solid ${rightPanelAccent}`, borderLeft: `2px solid ${rightPanelAccent}`, pointerEvents: 'none' }} />
        <span style={{ position: 'absolute', top: -1, right: -1, width: 12, height: 12, borderTop: `2px solid ${rightPanelAccent}`, borderRight: `2px solid ${rightPanelAccent}`, pointerEvents: 'none' }} />
        <span style={{ position: 'absolute', bottom: -1, left: -1, width: 12, height: 12, borderBottom: `2px solid ${rightPanelAccent}`, borderLeft: `2px solid ${rightPanelAccent}`, pointerEvents: 'none' }} />
        <span style={{ position: 'absolute', bottom: -1, right: -1, width: 12, height: 12, borderBottom: `2px solid ${rightPanelAccent}`, borderRight: `2px solid ${rightPanelAccent}`, pointerEvents: 'none' }} />
        <div style={{
          position: 'absolute', top: 0, left: 0, right: 0, height: 1,
          background: `linear-gradient(90deg, transparent, ${rightPanelAccent}, transparent)`,
          opacity: 0.6,
          pointerEvents: 'none',
        }} />

        <div style={{ flex: 1, overflow: 'auto', display: 'flex', flexDirection: 'column', gap: 14, padding: 14 }}>
          {/* Province pathway overview strip */}
          {provSummary && activePathway && (
            <div style={{
              padding: '9px 12px',
              background: 'rgba(13, 21, 39, 0.62)',
              border: '1px solid rgba(14, 246, 190, 0.28)',
              borderRadius: 2,
              fontSize: 12,
              display: 'flex',
              flexDirection: 'column',
              gap: 4,
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ color: 'var(--accent-cyan)', fontWeight: 600 }}>{activePathway.label}</span>
                <span style={{ fontFamily: 'var(--font-mono)', color: 'var(--text-secondary)', fontSize: 11.5 }}>
                  {activeModeMeta.label}均值 {modeAvgScore.toFixed(1)} · 高风险 {modeHighCount} 市
                </span>
              </div>
              <div style={{ color: 'var(--text-dim)', fontSize: 11.5 }}>
                {activePathway.shortDesc} · 绿电渗透 {provSummary.avgRePenetrationPct.toFixed(1)}% · 年减碳 {provSummary.totalCo2AvoidedWanT.toFixed(0)} 万吨
              </div>
            </div>
          )}

          <DataPanel
            title={`${selectedCity} · 风险详情 (${selectedYear}年)`}
            accent="amber"
            extra={
              <span className="hud-badge" style={{
                color: domMeta.color,
                background: `${domMeta.color}16`,
                border: `1px solid ${domMeta.color}44`,
              }}>
                {domMeta.text}
              </span>
            }
          >
            {selectedCityYearData ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                  <div className="hud-metric-tile">
                    <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>{activeModeMeta.label}</div>
                    <div className="tabular-nums" style={{
                      fontFamily: 'var(--font-mono)', fontSize: 22, fontWeight: 700,
                      color: RISK_COLORS[selectedModeLevel],
                    }}>
                      {selectedModeScore.toFixed(1)}
                      <span style={{ fontSize: 11.5, fontWeight: 400, color: 'var(--text-secondary)', marginLeft: 3 }}>分</span>
                    </div>
                  </div>
                  <div className="hud-metric-tile">
                    <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>夏季峰缺口</div>
                    <div className="tabular-nums" style={{
                      fontFamily: 'var(--font-mono)', fontSize: 20, fontWeight: 700,
                      color: selectedCityYearData.supplyDemandGap > 0 ? '#f97316' : 'var(--accent-cyan)',
                    }}>
                      {selectedCityYearData.supplyDemandGap > 0 ? `+${selectedCityYearData.supplyDemandGap}` : selectedCityYearData.supplyDemandGap}
                      <span style={{ fontSize: 11, fontWeight: 400, color: 'var(--text-secondary)', marginLeft: 2 }}>MW</span>
                    </div>
                  </div>
                  <div className="hud-metric-tile">
                    <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>预测置信度</div>
                    <div className="tabular-nums" style={{
                      fontFamily: 'var(--font-mono)', fontSize: 20, fontWeight: 700,
                      color: 'var(--accent-cyan)',
                    }}>
                      {selectedCityYearData.confidence}
                      <span style={{ fontSize: 11.5, fontWeight: 400, color: 'var(--text-secondary)', marginLeft: 2 }}>%</span>
                    </div>
                  </div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 8 }}>
                  <div className="hud-metric-tile" style={{ padding: '8px 12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>绿电渗透率</span>
                    <span className="tabular-nums" style={{ fontSize: 15, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--accent-cyan)' }}>
                      {(selectedCityYearData.rePenetrationPct ?? 0).toFixed(1)}%
                    </span>
                  </div>
                  <div className="hud-metric-tile" style={{ padding: '8px 12px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>年减排 CO₂</span>
                    <span className="tabular-nums" style={{ fontSize: 15, fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#22c55e' }}>
                      {(selectedCityYearData.annualCo2AvoidedWanT ?? 0).toFixed(1)} 万吨
                    </span>
                  </div>
                </div>

                <div style={{
                  textAlign: 'center', padding: '7px 12px',
                  background: `linear-gradient(90deg, transparent, ${RISK_COLORS[selectedModeLevel]}1c, transparent)`,
                  border: `1px solid ${RISK_COLORS[selectedModeLevel]}4a`,
                  color: RISK_COLORS[selectedModeLevel],
                  fontSize: 14.5, fontWeight: 700, letterSpacing: 2.2,
                  borderRadius: 2,
                }}>
                  {RISK_LABELS[selectedModeLevel]}
                </div>
              </div>
            ) : (
              <div style={{ color: 'var(--text-dim)', fontSize: 13, textAlign: 'center', padding: 18 }}>
                正在加载 V3 演化模型数据...
              </div>
            )}
          </DataPanel>

          <DataPanel title="城市风险排名" accent="amber">
            <div style={{ maxHeight: 196, overflow: 'auto', paddingRight: 4 }}>
              {cityRanking.map((c, i) => {
                const isSelected = c.name === selectedCity;
                const color = RISK_COLORS[c.riskLevel];
                return (
                  <div
                    key={c.name}
                    className="hud-rank-row"
                    onClick={() => setSelectedCity(c.name)}
                    style={{
                      display: 'grid',
                      gridTemplateColumns: '26px 72px 1fr 48px',
                      alignItems: 'center',
                      gap: 8,
                      padding: '6px 8px',
                      cursor: 'pointer',
                      background: isSelected ? 'rgba(240, 165, 0, 0.1)' : 'transparent',
                      borderLeft: isSelected ? '2px solid var(--accent-amber)' : '2px solid transparent',
                      marginBottom: 2,
                      borderRadius: '0 2px 2px 0',
                    }}
                  >
                    <span style={{ color: i < 3 ? color : 'var(--text-dim)', fontFamily: 'var(--font-mono)', fontSize: 11.5, fontWeight: i < 3 ? 700 : 400 }}>
                      {String(i + 1).padStart(2, '0')}
                    </span>
                    <span style={{ fontSize: 13.5, color: isSelected ? 'var(--accent-amber)' : 'var(--text-secondary)', fontWeight: isSelected ? 600 : 400, whiteSpace: 'nowrap' }}>
                      {c.name}
                    </span>
                    <div style={{ height: 5, background: 'rgba(26, 38, 64, 0.8)', borderRadius: 1, overflow: 'hidden' }}>
                      <div style={{ width: `${Math.min(100, c.riskScore)}%`, height: '100%', background: color, opacity: isSelected ? 1 : 0.78 }} />
                    </div>
                    <span className="tabular-nums" style={{ fontSize: 13, fontFamily: 'var(--font-mono)', color, fontWeight: 600, textAlign: 'right' }}>
                      {c.riskScore.toFixed(1)}
                    </span>
                  </div>
                );
              })}
            </div>
          </DataPanel>

          <DataPanel
            title={`${selectedCity} · 2026–2035 演化趋势`}
            accent="blue"
            extra={<span className="hud-badge hud-badge-dim">{activeModeMeta.label}</span>}
          >
            <RiskTimeline
              data={cityData}
              cityName={selectedCity}
              scoreKey={activeModeMeta.scoreKey}
              metricName={activeModeMeta.label}
            />
          </DataPanel>
        </div>
      </div>
    </div>
  );
}

import { useState, useMemo } from 'react';
import DataPanel from '../components/common/DataPanel';
import AnhuiRiskMap from '../components/map/AnhuiRiskMap';
import MapLegend from '../components/map/MapLegend';
import SupplyDemandPanel from '../components/panels/SupplyDemandPanel';
import StrategyPrescriptionPanel from '../components/panels/StrategyPrescriptionPanel';
import ExtremeSandboxPanel from '../components/panels/ExtremeSandboxPanel';
import { useDataFetch } from '../hooks/useDataFetch';
import type { DominantRisk, RiskLevel, SupplyDemandAllData } from '../types';
import { RISK_COLORS, RISK_LABELS } from '../types';
import { scoreToRiskLevel } from '../utils/mockData';
import { generateStrategyPrescription } from '../utils/strategyEngine';
import {
  DEFAULT_CONTROLS,
  SCENARIO_PRESETS,
  simulateScenarioComparison,
} from '../utils/v3SandboxEngine';
import type {
  LowCarbonControls,
  SandboxWeatherParams,
  ScenarioPresetId,
} from '../utils/v3SandboxEngine';

type RiskMode = 'composite' | 'supply' | 'curtailment';
type DrawerTab = 'monitor' | 'sandbox';

const rightPanelAccent = 'rgba(240, 165, 0, 0.55)';

const MODE_OPTIONS: { key: RiskMode; label: string }[] = [
  { key: 'composite', label: '综合 CRI' },
  { key: 'supply', label: '保供缺电' },
  { key: 'curtailment', label: '弃风光消纳' },
];

const DOMINANT_LABELS: Record<DominantRisk, { text: string; color: string }> = {
  supply: { text: '保供缺口', color: '#f97316' },
  curtailment: { text: '弃风光消纳', color: '#0ef6be' },
  safe: { text: '安全均衡', color: '#22c55e' },
};

const INITIAL_HEATWAVE = SCENARIO_PRESETS.find((p) => p.id === 'heatwave')!.params!;

interface CityMetricRow {
  name: string;
  riskScore: number;
  riskLevel: RiskLevel;
  dominantRisk: DominantRisk;
  minReserveRatio: number;
  curtRatio: number;
  targetDate: string;
}

export default function ShortTermRiskPage() {
  const { data: liveData } = useDataFetch<SupplyDemandAllData>('/data/supply-demand-all.json');
  const [selectedPeriod, setSelectedPeriod] = useState<string>('window');
  const [riskMode, setRiskMode] = useState<RiskMode>('composite');
  const [selectedCity, setSelectedCity] = useState('合肥市');
  const [drawerTab, setDrawerTab] = useState<DrawerTab>('monitor');

  // 极端气象沙盘状态
  const [presetId, setPresetId] = useState<ScenarioPresetId>('live');
  const [weatherParams, setWeatherParams] = useState<SandboxWeatherParams>({ ...INITIAL_HEATWAVE });
  const [controls, setControls] = useState<LowCarbonControls>({ ...DEFAULT_CONTROLS });

  const isSandbox = presetId !== 'live';
  const anyControlOn = controls.demandResponse || controls.deepPeakShaving || controls.gridStorageBoost;

  const handleSelectPreset = (id: ScenarioPresetId) => {
    setPresetId(id);
    if (id === 'live') {
      setSelectedPeriod('window');
      return;
    }
    const found = SCENARIO_PRESETS.find((p) => p.id === id);
    if (found?.params) {
      setWeatherParams({ ...found.params });
      setControls({ ...DEFAULT_CONTROLS });
      setSelectedPeriod('window');
    }
  };

  // 运行全省 16 市沙盘推演（对比调控前 vs 调控后）
  const simResult = useMemo(() => {
    if (!isSandbox || !liveData?.cities?.length) return null;
    return simulateScenarioComparison(liveData, weatherParams, controls);
  }, [isSandbox, liveData, weatherParams, controls]);

  const activeData = isSandbox ? simResult?.activeData ?? liveData : liveData;

  const availableDates = useMemo(() => {
    const first = activeData?.cities?.[0]?.days ?? [];
    return first.slice().sort((a, b) => a.date.localeCompare(b.date));
  }, [activeData]);

  const cityMetrics = useMemo<CityMetricRow[]>(() => {
    if (!activeData?.cities?.length) return [];
    return activeData.cities.map((c) => {
      const targetDay = !isSandbox && selectedPeriod !== 'window'
        ? c.days.find((d) => d.date === selectedPeriod) ?? null
        : null;

      const src = targetDay?.risk ?? c.summary;
      const rawScore = src
        ? riskMode === 'supply'
          ? src.supplyRiskScore
          : riskMode === 'curtailment'
            ? src.curtailRiskScore
            : src.riskScore
        : 3.0;

      const level = scoreToRiskLevel(rawScore);
      const dominant: DominantRisk = src?.dominantRisk ?? 'safe';

      return {
        name: c.city,
        riskScore: Math.round(rawScore * 10) / 10,
        riskLevel: level,
        dominantRisk: dominant,
        minReserveRatio: src?.minReserveRatio ?? 1.0,
        curtRatio: src?.curtRatio ?? 0.0,
        targetDate: targetDay?.date ?? c.summary?.worstDate ?? activeData.anchorDate ?? '',
      };
    });
  }, [activeData, selectedPeriod, riskMode, isSandbox]);

  const mapData = useMemo(
    () => cityMetrics.map((m) => ({ name: m.name, riskScore: m.riskScore, riskLevel: m.riskLevel })),
    [cityMetrics],
  );

  const sortedRanking = useMemo(
    () => [...cityMetrics].sort((a, b) => b.riskScore - a.riskScore),
    [cityMetrics],
  );

  const alertCities = useMemo(
    () => sortedRanking.filter((c) => c.riskScore >= 20),
    [sortedRanking],
  );

  const displayList = alertCities.length > 0 ? alertCities : sortedRanking.slice(0, 6);
  const highWarnCount = cityMetrics.filter((c) => c.riskScore >= 60).length;

  // 为当前选中城市动态生成「源-网-荷-储分级保供与低碳处方」
  const prescription = useMemo(() => {
    const cityObj = activeData?.cities.find((c) => c.city === selectedCity);
    if (!cityObj || !cityObj.days.length) return null;
    const targetDay =
      (!isSandbox && selectedPeriod !== 'window'
        ? cityObj.days.find((d) => d.date === selectedPeriod)
        : cityObj.days.find((d) => d.date === cityObj.summary?.worstDate)) ?? cityObj.days[0];
    return generateStrategyPrescription(
      cityObj,
      targetDay,
      isSandbox ? weatherParams.dateLabel : undefined,
    );
  }, [activeData, selectedCity, selectedPeriod, isSandbox, weatherParams.dateLabel]);

  return (
    <div style={{ display: 'flex', gap: 20, height: '100%' }}>
      {/* Left: Map */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16, minWidth: 0 }}>
        <DataPanel
          title="安徽省短期供需风险预警地图"
          accent="amber"
          extra={
            <span className={`hud-badge ${highWarnCount > 0 ? 'hud-badge-amber' : 'hud-badge-cyan'}`}>
              {highWarnCount > 0 ? `高风险 ${highWarnCount} 市` : `关注 ${alertCities.length} 市`}
            </span>
          }
          style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0 }}
        >
          {/* Active Sandbox Status Banner */}
          {isSandbox && (
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              gap: 8, padding: '6px 10px', marginBottom: 8, flexShrink: 0,
              background: 'linear-gradient(90deg, rgba(240,165,0,0.16), rgba(240,165,0,0.04))',
              border: '1px solid rgba(240,165,0,0.5)',
              borderRadius: 2,
              fontSize: 12.5,
            }}>
              <span style={{ color: 'var(--accent-amber)', fontWeight: 600 }}>
                沙盘推演中：{weatherParams.dateLabel}
                <span style={{ color: anyControlOn ? 'var(--accent-cyan)' : 'var(--text-secondary)', marginLeft: 8, fontWeight: 500 }}>
                  {anyControlOn ? '· 已开启低碳协同调控' : '· 未开启协同调控'}
                </span>
              </span>
              <button
                type="button"
                onClick={() => handleSelectPreset('live')}
                style={{
                  background: 'rgba(14,246,190,0.12)',
                  border: '1px solid rgba(14,246,190,0.45)',
                  color: 'var(--accent-cyan)',
                  padding: '2px 9px',
                  fontSize: 11.5,
                  borderRadius: 2,
                  cursor: 'pointer',
                  fontFamily: 'inherit',
                  whiteSpace: 'nowrap',
                }}
              >
                恢复实时预报
              </button>
            </div>
          )}

          {/* Compact toolbar */}
          <div style={{
            display: 'flex', justifyContent: 'space-between', alignItems: 'center',
            gap: 8, marginBottom: 8, flexShrink: 0, flexWrap: 'wrap',
          }}>
            <MapLegend />
            <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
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
              {!isSandbox && (
                <select
                  className="hud-select"
                  value={selectedPeriod}
                  onChange={(e) => setSelectedPeriod(e.target.value)}
                  style={{ whiteSpace: 'nowrap', fontSize: 12.5 }}
                >
                  <option value="window">未来窗口峰值</option>
                  {availableDates.map((d) => (
                    <option key={d.date} value={d.date}>
                      {d.date.slice(5)} {d.source === 'past' ? '(历史)' : '(预报)'}
                    </option>
                  ))}
                </select>
              )}
            </div>
          </div>
          <AnhuiRiskMap
            data={mapData}
            selectedCity={selectedCity}
            onCityClick={(city) => setSelectedCity(city.name)}
          />
        </DataPanel>
      </div>

      {/* Right: Responsive Drawer with Monitor & Sandbox Tabs */}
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

        {/* Drawer Tab Switcher */}
        <div style={{ display: 'flex', borderBottom: '1px solid var(--border-color)', flexShrink: 0, padding: '0 8px' }}>
          <button
            type="button"
            className={`hud-tab${drawerTab === 'monitor' ? ' active' : ''}`}
            onClick={() => setDrawerTab('monitor')}
            style={{ fontSize: 13.5 }}
          >
            供需快照与处方
          </button>
          <button
            type="button"
            className={`hud-tab${drawerTab === 'sandbox' ? ' active' : ''}`}
            onClick={() => setDrawerTab('sandbox')}
            style={{ fontSize: 13.5 }}
          >
            极端场景推演沙盘
          </button>
        </div>

        <div style={{ flex: 1, overflow: 'auto', display: 'flex', flexDirection: 'column', gap: 14, padding: 14 }}>
          {drawerTab === 'monitor' ? (
            <>
              <SupplyDemandPanel
                cityName={selectedCity}
                externalDate={isSandbox || selectedPeriod === 'window' ? undefined : selectedPeriod}
                onDateSelect={(date) => {
                  if (!isSandbox) setSelectedPeriod(date);
                }}
                overrideData={isSandbox ? simResult?.activeData : null}
                sandboxLabel={isSandbox ? weatherParams.dateLabel : undefined}
              />

              <StrategyPrescriptionPanel prescription={prescription} cityName={selectedCity} />

              <DataPanel
                title={alertCities.length > 0 ? 'ALARP 关注与预警列表' : '城市风险排行 (Top 6)'}
                accent="amber"
                extra={<span className="hud-badge hud-badge-dim">{isSandbox ? '沙盘仿真' : 'V3 实测模型'}</span>}
              >
                <div style={{ maxHeight: 210, overflow: 'auto', paddingRight: 4 }}>
                  {displayList.map((a) => {
                    const isSelected = a.name === selectedCity;
                    const color = RISK_COLORS[a.riskLevel];
                    const domMeta = DOMINANT_LABELS[a.dominantRisk];
                    return (
                      <div
                        key={a.name}
                        className="hud-rank-row"
                        onClick={() => setSelectedCity(a.name)}
                        style={{
                          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                          padding: '8px 10px', cursor: 'pointer',
                          background: isSelected ? 'rgba(240, 165, 0, 0.1)' : 'rgba(13, 21, 39, 0.4)',
                          borderLeft: isSelected ? '2px solid var(--accent-amber)' : `2px solid ${color}88`,
                          marginBottom: 5,
                          borderRadius: '0 2px 2px 0',
                        }}
                      >
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                            <span style={{ fontSize: 14, color: isSelected ? 'var(--accent-amber)' : 'var(--text-primary)', fontWeight: isSelected ? 600 : 500 }}>
                              {a.name}
                            </span>
                            <span style={{ fontSize: 11, color: domMeta.color, border: `1px solid ${domMeta.color}44`, padding: '0 5px', borderRadius: 2 }}>
                              {domMeta.text}
                            </span>
                          </div>
                          <div style={{ fontSize: 11.5, color: 'var(--text-dim)', fontFamily: 'var(--font-mono)', marginTop: 2 }}>
                            {a.targetDate} · 备用≥{(a.minReserveRatio * 100).toFixed(1)}% · 弃率{(a.curtRatio * 100).toFixed(1)}%
                          </div>
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <span className="tabular-nums" style={{ fontSize: 13.5, fontFamily: 'var(--font-mono)', fontWeight: 700, color }}>
                            {a.riskScore.toFixed(1)}
                          </span>
                          <span style={{
                            fontSize: 11.5, fontWeight: 600,
                            padding: '2px 7px',
                            borderRadius: 2,
                            color,
                            background: `${color}18`,
                            border: `1px solid ${color}44`,
                            whiteSpace: 'nowrap',
                          }}>
                            {RISK_LABELS[a.riskLevel]}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </DataPanel>
            </>
          ) : (
            <>
              <ExtremeSandboxPanel
                presetId={presetId}
                weatherParams={weatherParams}
                controls={controls}
                cityName={selectedCity}
                simResult={simResult}
                onSelectPreset={handleSelectPreset}
                onChangeParams={setWeatherParams}
                onChangeControls={setControls}
              />

              <StrategyPrescriptionPanel prescription={prescription} cityName={selectedCity} />
            </>
          )}
        </div>
      </div>
    </div>
  );
}

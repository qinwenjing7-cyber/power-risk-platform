import { useState, useMemo } from 'react';
import type {
  WeatherData,
  ExtremeWeather,
  NewEnergyCapacity,
  FactorsLongTermData,
  CityFactorsRecord,
} from '../types';
import type { ExtremeDay } from '../services/weatherApi';
import DataPanel from '../components/common/DataPanel';
import AnhuiRiskMap from '../components/map/AnhuiRiskMap';
import StructureChart from '../components/charts/StructureChart';
import FrequencyChart from '../components/charts/FrequencyChart';
import FactorRadar from '../components/charts/FactorRadar';
import WeatherChart from '../components/charts/WeatherChart';
import TenDayWeatherPanel from '../components/charts/TenDayWeatherPanel';
import { useDataFetch } from '../hooks/useDataFetch';
import { useWeather } from '../hooks/useWeather';

function toWeatherData(city: string, curr: NonNullable<ReturnType<typeof useWeather>['current']>): WeatherData {
  return {
    city,
    temperature: curr.temp,
    humidity: curr.humidity,
    windSpeed: curr.windSpeed,
    precipitation: curr.precip,
    condition: curr.text,
    updateTime: curr.updateTime,
  };
}

function extremesToFrequency(city: string, extremes: ExtremeDay[]): ExtremeWeather[] {
  const byType = new Map<string, { count: number; totalSeverity: number }>();
  for (const e of extremes) {
    const entry = byType.get(e.type) || { count: 0, totalSeverity: 0 };
    entry.count++;
    entry.totalSeverity += e.severity;
    byType.set(e.type, entry);
  }
  return Array.from(byType.entries()).map(([type, v]) => ({
    type,
    city,
    year: new Date().getFullYear(),
    count: v.count,
    severity: Math.round((v.totalSeverity / v.count) * 10) / 10,
  }));
}

const cornerStyle: React.CSSProperties = {
  position: 'absolute', width: 12, height: 12, pointerEvents: 'none',
};
function renderCorners(c: string) {
  return <>
    <span style={{ ...cornerStyle, top: -1, left: -1, borderTop: `2px solid ${c}`, borderLeft: `2px solid ${c}` }} />
    <span style={{ ...cornerStyle, top: -1, right: -1, borderTop: `2px solid ${c}`, borderRight: `2px solid ${c}` }} />
    <span style={{ ...cornerStyle, bottom: -1, left: -1, borderBottom: `2px solid ${c}`, borderLeft: `2px solid ${c}` }} />
    <span style={{ ...cornerStyle, bottom: -1, right: -1, borderBottom: `2px solid ${c}`, borderRight: `2px solid ${c}` }} />
  </>;
}

export default function FactorsPage() {
  const { data: modelData } = useDataFetch<FactorsLongTermData>('/data/factors-longterm.json');
  const [selectedCity, setSelectedCity] = useState('合肥市');
  const [tab, setTab] = useState<'weather' | 'power'>('weather');
  const {
    current: realWeather,
    history: realHistory,
    extremes: realExtremes,
    loading: weatherLoading,
    error: weatherError,
  } = useWeather(selectedCity);

  const factorsList = useMemo<CityFactorsRecord[]>(
    () => modelData?.factors ?? [],
    [modelData],
  );

  const cityRecord = useMemo<CityFactorsRecord | null>(
    () => factorsList.find((f) => f.city === selectedCity) ?? factorsList[0] ?? null,
    [factorsList, selectedCity],
  );

  const mapData = useMemo(() =>
    factorsList.map((f) => ({
      name: f.city,
      riskScore: f.factorScore,
      riskLevel: f.factorLevel,
    })),
  [factorsList]);

  const pieData = useMemo<NewEnergyCapacity[]>(() =>
    factorsList.map((f) => f.newEnergyCapacity),
  [factorsList]);

  const weatherCurrent = useMemo<WeatherData | null>(() => {
    if (realWeather) return toWeatherData(selectedCity, realWeather);
    return null;
  }, [realWeather, selectedCity]);

  const monthlyHistory = cityRecord?.weatherHistory ?? null;

  const extremeWeather = useMemo<ExtremeWeather[]>(() => {
    if (!cityRecord) return [];
    const baseSeries = cityRecord.extremeWeather.map((item) => ({ ...item }));
    if (realExtremes && realExtremes.length > 0) {
      const fromApi = extremesToFrequency(selectedCity, realExtremes);
      const latestYear = Math.max(...baseSeries.map((b) => b.year));
      for (const item of baseSeries) {
        if (item.year !== latestYear) continue;
        const match = fromApi.find((f) => f.type === item.type);
        if (match && match.count > 0) {
          item.count = Math.max(item.count, match.count);
          item.severity = Math.max(item.severity, match.severity);
        }
      }
    }
    return baseSeries;
  }, [cityRecord, realExtremes, selectedCity]);

  const powerStructure = cityRecord?.powerStructure ?? null;
  const loadStructure = cityRecord?.loadStructure ?? null;
  const factorAnalysis = useMemo(() => cityRecord?.factorAnalysis ?? [], [cityRecord]);
  const indices = cityRecord?.indices ?? null;

  return (
    <div style={{ display: 'flex', gap: 20, height: '100%' }}>
      {/* Left: Map */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: 16 }}>
        <DataPanel
          title="安徽省保供影响因素分布"
          accent="cyan"
          extra={<span className="hud-badge hud-badge-amber">已选 · {selectedCity}</span>}
          style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        >
          <AnhuiRiskMap
            data={mapData}
            selectedCity={selectedCity}
            onCityClick={(city) => setSelectedCity(city.name)}
            neutral
            pieData={pieData}
          />
        </DataPanel>
      </div>

      {/* Right: City detail drawer */}
      <div className="hud-drawer" style={{ width: 'clamp(430px, 38vw, 540px)', height: '100%', display: 'flex', flexDirection: 'column', flexShrink: 0 }}>
        {renderCorners('rgba(240, 165, 0, 0.55)')}
        <div style={{
          position: 'absolute', top: 0, left: 0, right: 0, height: 1,
          background: 'linear-gradient(90deg, transparent, rgba(240, 165, 0, 0.55), transparent)',
          opacity: 0.6,
          pointerEvents: 'none',
        }} />

        <div style={{ flex: 1, overflow: 'auto', display: 'flex', flexDirection: 'column', gap: 16, padding: 16 }}>
          {/* City header */}
          <div style={{
            padding: '6px 2px 10px',
            borderBottom: '1px solid var(--border-color)',
            display: 'flex', alignItems: 'center', justifyContent: 'space-between',
          }}>
            <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
              <span style={{
                fontSize: 21, fontWeight: 700,
                color: 'var(--accent-amber)',
                letterSpacing: 1.5,
                textShadow: '0 0 14px rgba(240, 165, 0, 0.25)',
              }}>
                {selectedCity}
              </span>
              <span style={{ fontSize: 13, color: 'var(--text-dim)' }}>保供影响因素分析</span>
            </div>
            {realWeather && (
              <span className="hud-badge hud-badge-cyan">{realWeather.text} · {realWeather.temp}°C</span>
            )}
          </div>

          {/* Tab buttons */}
          <div style={{ display: 'flex', gap: 0, borderBottom: '1px solid var(--border-color)' }}>
            {(['weather', 'power'] as const).map((t) => (
              <button
                key={t}
                type="button"
                className={`hud-tab${tab === t ? ' active' : ''}`}
                onClick={() => setTab(t)}
              >
                {t === 'weather' ? '气象监测与分析' : '电源与负荷结构'}
              </button>
            ))}
          </div>

          {tab === 'weather' && (
            <>
              {/* Current weather — 3×2 instrument grid */}
              <DataPanel
                title="实时气象数据"
                accent="cyan"
                extra={<span className="hud-badge hud-badge-cyan">网关实时</span>}
              >
                {weatherLoading && !weatherCurrent && (
                  <div style={{ color: 'var(--text-dim)', fontSize: 13.5, textAlign: 'center', padding: 20 }}>
                    正在通过安全网关获取实时气象...
                  </div>
                )}
                {weatherError && (
                  <div style={{ color: 'var(--accent-red)', fontSize: 13, textAlign: 'center', padding: 18 }}>
                    {weatherError}
                  </div>
                )}
                {realWeather && (
                  <>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>实时温度</div>
                        <div className="tabular-nums" style={{ fontSize: 22, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--accent-amber)' }}>
                          {realWeather.temp}<span style={{ fontSize: 12.5, fontWeight: 400, marginLeft: 2 }}>°C</span>
                        </div>
                        <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>体感 {realWeather.feelsLike}°C</div>
                      </div>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>相对湿度</div>
                        <div className="tabular-nums" style={{ fontSize: 22, fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#3b82f6' }}>
                          {realWeather.humidity}<span style={{ fontSize: 12.5, fontWeight: 400, marginLeft: 2 }}>%</span>
                        </div>
                        <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>天气 {realWeather.text}</div>
                      </div>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>实时风速</div>
                        <div className="tabular-nums" style={{ fontSize: 22, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--accent-cyan)' }}>
                          {realWeather.windSpeed}<span style={{ fontSize: 11.5, fontWeight: 400, marginLeft: 2 }}>km/h</span>
                        </div>
                        <div style={{ fontSize: 11, color: 'var(--text-secondary)', marginTop: 2 }}>风向 {realWeather.windDir}</div>
                      </div>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>小时降水</div>
                        <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>
                          {realWeather.precip}<span style={{ fontSize: 11.5, fontWeight: 400, marginLeft: 2 }}>mm</span>
                        </div>
                      </div>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>大气压强</div>
                        <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--text-primary)' }}>
                          {realWeather.pressure}<span style={{ fontSize: 11.5, fontWeight: 400, marginLeft: 2 }}>hPa</span>
                        </div>
                      </div>
                      <div className="hud-metric-tile">
                        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>能见度</div>
                        <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--text-primary)' }}>
                          {realWeather.vis}<span style={{ fontSize: 11.5, fontWeight: 400, marginLeft: 2 }}>km</span>
                        </div>
                      </div>
                    </div>
                    <div style={{ color: 'var(--text-dim)', fontSize: 11.5, textAlign: 'right', marginTop: 8, fontFamily: 'var(--font-mono)' }}>
                      观测时间 · {realWeather.updateTime}
                    </div>
                  </>
                )}
              </DataPanel>

              {/* 10-day weather detail */}
              {realHistory && realHistory.length > 0 && (
                <DataPanel
                  title={`过去${realHistory.length}天天气详情 · ${selectedCity}`}
                  accent="cyan"
                  extra={<span className="hud-badge hud-badge-dim">静态归档</span>}
                >
                  <TenDayWeatherPanel data={realHistory} height={640} />
                </DataPanel>
              )}

              {/* Historical monthly baseline chart */}
              <DataPanel
                title={`历史天气趋势 · ${selectedCity}`}
                accent="blue"
                extra={<span className="hud-badge hud-badge-amber">典型月度气候基线</span>}
              >
                <WeatherChart current={null} history={monthlyHistory} />
              </DataPanel>

              {/* Extreme weather frequency */}
              <DataPanel
                title="极端天气事件统计"
                accent="amber"
                extra={<span className="hud-badge hud-badge-dim">2016–2025 气候统计</span>}
              >
                <FrequencyChart data={extremeWeather} />
              </DataPanel>

              {/* Theoretical meteorological impact indices (Mentor Report Formulas 1-19 / 1-20 / 1-21) */}
              {indices && (
                <DataPanel
                  title="理论气象影响指标"
                  accent="cyan"
                  extra={<span className="hud-badge hud-badge-cyan">V3 理论指标</span>}
                >
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
                    <div className="hud-metric-tile">
                      <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>光伏影响 I_PV</div>
                      <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--accent-amber)' }}>
                        {indices.iPv.toFixed(3)}
                      </div>
                      <div style={{ fontSize: 10.5, color: 'var(--text-secondary)', marginTop: 2, fontFamily: 'var(--font-mono)' }}>
                        η_y={indices.etaY.toFixed(3)} · η_T={indices.etaT.toFixed(4)}
                      </div>
                    </div>
                    <div className="hud-metric-tile">
                      <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>风电影响 I_W</div>
                      <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: 'var(--accent-cyan)' }}>
                        {indices.iW.toFixed(3)}
                      </div>
                      <div style={{ fontSize: 10.5, color: 'var(--text-secondary)', marginTop: 2, fontFamily: 'var(--font-mono)' }}>
                        年均阴雨 {indices.dY} 天
                      </div>
                    </div>
                    <div className="hud-metric-tile">
                      <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginBottom: 4 }}>负荷温敏 S_T</div>
                      <div className="tabular-nums" style={{ fontSize: 20, fontFamily: 'var(--font-mono)', fontWeight: 700, color: '#60a5fa' }}>
                        {indices.tempSensitivity.toFixed(3)}
                      </div>
                      <div style={{ fontSize: 10.5, color: 'var(--text-secondary)', marginTop: 2, fontFamily: 'var(--font-mono)' }}>
                        38°C 倍率 {indices.summerLoadMultiplier.toFixed(2)}x
                      </div>
                    </div>
                  </div>
                </DataPanel>
              )}

              {/* Factor radar */}
              <DataPanel
                title="影响因素权重分析"
                accent="cyan"
                extra={<span className="hud-badge hud-badge-dim">综合 {cityRecord ? cityRecord.factorScore.toFixed(1) : '—'} 分</span>}
              >
                <FactorRadar factors={factorAnalysis} />
              </DataPanel>
            </>
          )}

          {tab === 'power' && (
            <>
              <DataPanel
                title="电源结构占比"
                accent="amber"
                extra={<span className="hud-badge hud-badge-cyan">V3 统计公报校核</span>}
              >
                <StructureChart power={powerStructure} />
                <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginTop: 6 }}>
                  注：安徽省目前无在运核电机组，核电装机已校准为 0 MW；水电含大别山与皖南抽水蓄能机组。
                </div>
              </DataPanel>
              <DataPanel
                title="负荷结构分布"
                accent="amber"
                extra={<span className="hud-badge hud-badge-dim">总基荷 {loadStructure ? loadStructure.total : '—'} MW</span>}
              >
                <StructureChart load={loadStructure} />
              </DataPanel>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

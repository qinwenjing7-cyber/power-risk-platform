import DataPanel from '../common/DataPanel';
import { SCENARIO_PRESETS } from '../../utils/v3SandboxEngine';
import type {
  LowCarbonControls,
  SandboxWeatherParams,
  ScenarioPresetId,
  ScenarioSimulationResult,
} from '../../utils/v3SandboxEngine';

interface Props {
  presetId: ScenarioPresetId;
  weatherParams: SandboxWeatherParams;
  controls: LowCarbonControls;
  cityName: string;
  simResult: ScenarioSimulationResult | null;
  onSelectPreset: (id: ScenarioPresetId) => void;
  onChangeParams: (next: SandboxWeatherParams) => void;
  onChangeControls: (next: LowCarbonControls) => void;
}

export default function ExtremeSandboxPanel({
  presetId,
  weatherParams,
  controls,
  cityName,
  simResult,
  onSelectPreset,
  onChangeParams,
  onChangeControls,
}: Props) {
  const isLive = presetId === 'live';
  const allOn = controls.demandResponse && controls.deepPeakShaving && controls.gridStorageBoost;
  const anyOn = controls.demandResponse || controls.deepPeakShaving || controls.gridStorageBoost;
  const cityDelta = simResult?.comparison.byCity[cityName] ?? null;

  const resetCurrentPreset = () => {
    const preset = SCENARIO_PRESETS.find((p) => p.id === presetId);
    if (preset?.params) onChangeParams({ ...preset.params });
  };

  return (
    <DataPanel
      title="极端气象场景推演沙盘"
      accent={isLive ? 'cyan' : 'amber'}
      extra={
        <span className={`hud-badge ${isLive ? 'hud-badge-cyan' : 'hud-badge-amber'}`}>
          {isLive ? '实时实测' : '仿真推演'}
        </span>
      }
    >
      {/* Preset selector grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 7, marginBottom: 12 }}>
        {SCENARIO_PRESETS.map((p) => {
          const active = p.id === presetId;
          const cls = `scenario-chip${active ? (p.id === 'live' ? ' active-cyan' : ' active') : ''}`;
          const fullRow = p.id === 'live' || p.id === 'springboom';
          return (
            <button
              key={p.id}
              type="button"
              className={cls}
              onClick={() => onSelectPreset(p.id)}
              style={fullRow ? { gridColumn: '1 / -1' } : undefined}
            >
              <div style={{ fontSize: 13.5, fontWeight: active ? 700 : 500, marginBottom: 2 }}>
                {p.label}
              </div>
              <div style={{ fontSize: 11.5, color: 'var(--text-dim)' }}>{p.shortDesc}</div>
            </button>
          );
        })}
      </div>

      {isLive ? (
        <div style={{
          padding: '12px 12px',
          background: 'rgba(13, 21, 39, 0.55)',
          border: '1px dashed rgba(14, 246, 190, 0.3)',
          borderRadius: 2,
          fontSize: 13,
          color: 'var(--text-secondary)',
          lineHeight: 1.7,
        }}>
          当前地图与曲线展示的是 <strong style={{ color: 'var(--accent-cyan)' }}>今日真实气象滚动数据</strong>。
          点击上方任意极端气象场景（如 <strong style={{ color: 'var(--accent-amber)' }}>41°C 高温热浪</strong>、<strong style={{ color: 'var(--accent-amber)' }}>春季风光大发</strong> 或 <strong style={{ color: 'var(--accent-amber)' }}>台风强风切出</strong>），
          即可在全省 16 市实时执行 <strong>V3 闭环阶跃扰动仿真</strong>，并量化源-网-荷-储协同调控的节能减碳收益。
        </div>
      ) : (
        <>
          {/* Fine-tuning sliders */}
          <div style={{
            padding: '10px 12px',
            background: 'rgba(13, 21, 39, 0.55)',
            border: '1px solid rgba(30, 46, 78, 0.8)',
            borderRadius: 2,
            marginBottom: 12,
            display: 'flex',
            flexDirection: 'column',
            gap: 10,
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: 12, color: 'var(--text-secondary)', letterSpacing: 0.8 }}>
                气象扰动参数微调
              </span>
              <button
                type="button"
                onClick={resetCurrentPreset}
                style={{
                  background: 'transparent', border: 'none', color: 'var(--accent-cyan)',
                  fontSize: 11.5, cursor: 'pointer', fontFamily: 'var(--font-mono)',
                }}
              >
                重置默认
              </button>
            </div>

            <label style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ color: 'var(--text-dim)' }}>日最高气温 (基准城市合肥)</span>
                <span className="tabular-nums" style={{ color: 'var(--accent-amber)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                  {weatherParams.tempMax.toFixed(1)} °C
                </span>
              </div>
              <input
                type="range"
                className="hud-slider"
                min={-8}
                max={43}
                step={0.5}
                value={weatherParams.tempMax}
                onChange={(e) => onChangeParams({ ...weatherParams, tempMax: Number(e.target.value) })}
              />
            </label>

            <label style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ color: 'var(--text-dim)' }}>10m 基准风速 (→120m 轮毂自动换算)</span>
                <span className="tabular-nums" style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                  {weatherParams.wind10m.toFixed(1)} m/s
                </span>
              </div>
              <input
                type="range"
                className="hud-slider"
                min={0.5}
                max={15}
                step={0.2}
                value={weatherParams.wind10m}
                onChange={(e) => onChangeParams({ ...weatherParams, wind10m: Number(e.target.value) })}
              />
            </label>

            <label style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12 }}>
                <span style={{ color: 'var(--text-dim)' }}>云量遮蔽度 (影响 28° POA 光伏)</span>
                <span className="tabular-nums" style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                  {weatherParams.cloudPct.toFixed(0)}%
                </span>
              </div>
              <input
                type="range"
                className="hud-slider"
                min={0}
                max={100}
                step={2}
                value={weatherParams.cloudPct}
                onChange={(e) => onChangeParams({ ...weatherParams, cloudPct: Number(e.target.value) })}
              />
            </label>
          </div>

          {/* Low-carbon coordinated control switches */}
          <div style={{ marginBottom: 12 }}>
            <div style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              marginBottom: 8,
            }}>
              <span style={{ fontSize: 12, color: 'var(--text-secondary)', letterSpacing: 0.8 }}>
                源-网-荷-储低碳协同调控
              </span>
              <button
                type="button"
                onClick={() => onChangeControls({
                  demandResponse: !allOn,
                  deepPeakShaving: !allOn,
                  gridStorageBoost: !allOn,
                })}
                style={{
                  padding: '3px 9px',
                  fontSize: 11.5,
                  cursor: 'pointer',
                  fontFamily: 'inherit',
                  borderRadius: 2,
                  border: `1px solid ${allOn ? 'rgba(132,151,176,0.4)' : 'rgba(14,246,190,0.55)'}`,
                  background: allOn ? 'transparent' : 'rgba(14,246,190,0.12)',
                  color: allOn ? 'var(--text-secondary)' : 'var(--accent-cyan)',
                }}
              >
                {allOn ? '全部关闭对比' : '一键开启全套协同'}
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {([
                {
                  key: 'demandResponse',
                  title: '荷侧：柔性空调与工业错峰',
                  desc: '午/晚尖峰时段自动削峰 10%（零碳节能）',
                },
                {
                  key: 'deepPeakShaving',
                  title: '源侧：煤电灵活性深调与顶峰',
                  desc: '最小出力下探 30% 促消纳 · 应急顶峰增容 5% 与快爬坡',
                },
                {
                  key: 'gridStorageBoost',
                  title: '网储：跨区支援 +15% & 储能 +50%',
                  desc: '扩大受端互济上限并增配共享储能功率',
                },
              ] as const).map((item) => {
                const on = controls[item.key];
                return (
                  <div
                    key={item.key}
                    className={`hud-toggle-row${on ? ' on' : ''}`}
                    onClick={() => onChangeControls({ ...controls, [item.key]: !on })}
                  >
                    <div>
                      <div style={{ fontSize: 13, color: on ? 'var(--accent-cyan)' : 'var(--text-primary)', fontWeight: on ? 600 : 500 }}>
                        {item.title}
                      </div>
                      <div style={{ fontSize: 11.5, color: 'var(--text-dim)', marginTop: 1 }}>{item.desc}</div>
                    </div>
                    <span style={{
                      fontSize: 11.5,
                      fontFamily: 'var(--font-mono)',
                      padding: '2px 8px',
                      borderRadius: 2,
                      whiteSpace: 'nowrap',
                      color: on ? '#040810' : 'var(--text-dim)',
                      background: on ? 'var(--accent-cyan)' : 'rgba(26,38,64,0.8)',
                      fontWeight: 700,
                    }}>
                      {on ? 'ON' : 'OFF'}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Quantified Energy-Saving & Carbon Reduction Comparison Card */}
          {simResult && (
            <div style={{
              padding: '10px 12px',
              borderRadius: 2,
              background: anyOn
                ? 'linear-gradient(135deg, rgba(14,246,190,0.09) 0%, rgba(10,16,31,0.85) 100%)'
                : 'rgba(13,21,39,0.55)',
              border: `1px solid ${anyOn ? 'rgba(14,246,190,0.42)' : 'rgba(30,46,78,0.8)'}`,
            }}>
              <div style={{
                fontSize: 12, fontWeight: 600,
                color: anyOn ? 'var(--accent-cyan)' : 'var(--text-secondary)',
                marginBottom: anyOn ? 8 : 5,
                display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 4,
              }}>
                <span>协同调控效益对比（调控前 → 调控后）</span>
                <span className="tabular-nums" style={{ fontFamily: 'var(--font-mono)' }}>
                  全省均值 {simResult.comparison.avgScoreBefore.toFixed(1)} → {simResult.comparison.avgScoreAfter.toFixed(1)}
                </span>
              </div>
              {!anyOn && (
                <div style={{ fontSize: 11, color: 'var(--text-dim)', marginBottom: 8, lineHeight: 1.5 }}>
                  提示：点击上方调控开关或「一键开启全套协同」，即可对比调控前后保供与减碳成效
                </div>
              )}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 7, fontSize: 12 }}>
                <div className="hud-metric-tile">
                  <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>{cityName} CRI 风险分</div>
                  <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 17, fontWeight: 700, color: 'var(--accent-amber)', marginTop: 2 }}>
                    {cityDelta ? `${cityDelta.scoreBefore.toFixed(1)} → ${cityDelta.scoreAfter.toFixed(1)}` : '—'}
                  </div>
                </div>
                <div className="hud-metric-tile">
                  <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>全省减少切负荷</div>
                  <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 17, fontWeight: 700, color: '#60a5fa', marginTop: 2 }}>
                    {simResult.comparison.provincialReducedSheddingMwh.toFixed(0)} <span style={{ fontSize: 11, fontWeight: 400 }}>MWh</span>
                  </div>
                </div>
                <div className="hud-metric-tile">
                  <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>多消纳绿电 + 节电</div>
                  <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 17, fontWeight: 700, color: 'var(--accent-cyan)', marginTop: 2 }}>
                    {(simResult.comparison.provincialReducedCurtailMwh + simResult.comparison.provincialDemandSavedMwh).toFixed(0)} <span style={{ fontSize: 11, fontWeight: 400 }}>MWh</span>
                  </div>
                </div>
                <div className="hud-metric-tile">
                  <div style={{ fontSize: 11, color: 'var(--text-dim)' }}>额外减排 / 节煤</div>
                  <div className="tabular-nums" style={{ fontFamily: 'var(--font-mono)', fontSize: 15, fontWeight: 700, color: '#22c55e', marginTop: 2 }}>
                    {simResult.comparison.provincialExtraCo2ReducedT.toFixed(0)} <span style={{ fontSize: 10.5, fontWeight: 400 }}>tCO₂</span>
                    <span style={{ fontSize: 11, color: 'var(--text-dim)', marginLeft: 4 }}>
                      ({simResult.comparison.provincialExtraCoalSavedTce.toFixed(0)}tce)
                    </span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </DataPanel>
  );
}

import { useState, useMemo, useEffect, useRef } from 'react';
import ReactECharts from 'echarts-for-react';
import * as echarts from 'echarts';
import DataPanel from '../common/DataPanel';
import { useDataFetch } from '../../hooks/useDataFetch';
import type {
  AlarpZone,
  SupplyDemandAllData,
  SupplyDemandCity,
  SupplyDemandDay,
  SupplyDemandHour,
} from '../../types';

const DATA_URL = '/data/supply-demand-all.json';

const SOURCE_COLORS: Record<'solar' | 'wind' | 'thermal', string> = {
  solar: '#f0a500',   // 光伏 — amber
  wind: '#0ef6be',    // 风电 — cyan
  thermal: '#f97316', // 火电 — heat orange
};
const SOURCE_LABELS: Record<'solar' | 'wind' | 'thermal', string> = {
  solar: '光伏',
  wind: '风电',
  thermal: '火电',
};
const SOURCE_KEYS: ('solar' | 'wind' | 'thermal')[] = ['solar', 'wind', 'thermal'];

const POSITIVE_COLOR = '#22c55e'; // >0 弃风光余电
const NEGATIVE_COLOR = '#ef4444'; // <0 缺口切负荷
const LOAD_COLOR = '#e2e8f0';
const STORAGE_COLOR = '#3b82f6';
const TIE_LINE_COLOR = '#a78bfa';

const ALARP_ZONE_META: Record<AlarpZone, { label: string; color: string }> = {
  low: { label: '可忽略', color: '#22c55e' },
  alarp: { label: 'ALARP调控', color: '#f0a500' },
  high: { label: '高风险区', color: '#ef4444' },
};

function toDateKey(d: Date): string {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}

function nearestDay(days: SupplyDemandDay[], target: string): SupplyDemandDay {
  const t = Date.parse(target);
  let best = days[0];
  let bestDiff = Infinity;
  for (const day of days) {
    const diff = Math.abs(Date.parse(day.date) - t);
    if (diff < bestDiff || (diff === bestDiff && Date.parse(day.date) >= t)) {
      bestDiff = diff;
      best = day;
    }
  }
  return best;
}

function nearestHour(day: SupplyDemandDay, target: number): SupplyDemandHour {
  let best = day.hours[0];
  let bestDiff = Infinity;
  for (const h of day.hours) {
    const diff = Math.abs(h.hour - target);
    if (diff < bestDiff) {
      bestDiff = diff;
      best = h;
    }
  }
  return best;
}

function nearestRealHour(day: SupplyDemandDay, target: number): SupplyDemandHour {
  const reals = day.hours.filter((h) => h.source === 'real');
  if (reals.length === 0) return nearestHour(day, target);
  let best = reals[0];
  let bestDiff = Infinity;
  for (const h of reals) {
    const diff = Math.abs(h.hour - target);
    if (diff < bestDiff) {
      bestDiff = diff;
      best = h;
    }
  }
  return best;
}

function defaultHourForDay(day: SupplyDemandDay, isToday: boolean, currentHour: number): number {
  if (isToday) {
    const current = day.hours.find((h) => h.hour === currentHour);
    return current && current.source === 'real' ? currentHour : nearestRealHour(day, currentHour).hour;
  }
  const solar = day.hours.filter((h) => h.solar > 0);
  if (solar.length > 0) {
    return solar.reduce((a, b) => (b.solar > a.solar ? b : a)).hour;
  }
  return nearestRealHour(day, currentHour).hour;
}

function isSolarAllZero(day: SupplyDemandDay): boolean {
  return day.hours.length > 0 && day.hours.every((h) => h.solar <= 0);
}

function valueOf(
  h: SupplyDemandHour,
  key: 'solar' | 'wind' | 'thermal' | 'load' | 'storage' | 'tieLine',
): number | null {
  return h.source === 'placeholder' ? null : (h[key] ?? 0);
}

function buildChartOption(day: SupplyDemandDay, selectedHour: number) {
  const hours = [...day.hours].sort((a, b) => a.hour - b.hour);
  const labels = hours.map((h) => `${h.hour}时`);
  const cursorLabel = `${selectedHour}时`;
  const hasStorage = hours.some((h) => h.storage !== undefined && Math.abs(h.storage) > 0.1);
  const hasTieLine = hours.some((h) => h.tieLine !== undefined && Math.abs(h.tieLine) > 0.1);

  return {
    tooltip: {
      trigger: 'axis' as const,
      backgroundColor: 'rgba(10, 16, 31, 0.96)',
      borderColor: '#26395f',
      textStyle: { color: '#e2e8f0', fontSize: 12.5 },
    },
    legend: {
      top: 0,
      textStyle: { color: '#8497b0', fontSize: 11 },
      itemWidth: 11,
      itemHeight: 7,
      itemGap: 8,
    },
    grid: { top: 48, right: 14, bottom: 24, left: 52 },
    xAxis: {
      type: 'category' as const,
      data: labels,
      axisLine: { lineStyle: { color: '#1a2640' } },
      axisLabel: { color: '#64748b', fontSize: 10.5 },
    },
    yAxis: {
      type: 'value' as const,
      name: 'MW',
      nameTextStyle: { color: '#506080', fontSize: 10.5 },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: 'rgba(26, 38, 64, 0.7)', type: 'dashed' as const } },
      axisLabel: { color: '#64748b', fontSize: 11 },
    },
    series: [
      {
        name: SOURCE_LABELS.solar, type: 'line' as const, smooth: true,
        showSymbol: false, data: hours.map((h) => valueOf(h, 'solar')),
        lineStyle: { color: SOURCE_COLORS.solar, width: 1.8 },
        itemStyle: { color: SOURCE_COLORS.solar },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(240, 165, 0, 0.24)' },
            { offset: 1, color: 'rgba(240, 165, 0, 0.01)' },
          ]),
        },
      },
      {
        name: SOURCE_LABELS.wind, type: 'line' as const, smooth: true,
        showSymbol: false, data: hours.map((h) => valueOf(h, 'wind')),
        lineStyle: { color: SOURCE_COLORS.wind, width: 1.6 },
        itemStyle: { color: SOURCE_COLORS.wind },
      },
      {
        name: SOURCE_LABELS.thermal, type: 'line' as const, smooth: true,
        showSymbol: false, data: hours.map((h) => valueOf(h, 'thermal')),
        lineStyle: { color: SOURCE_COLORS.thermal, width: 1.6 },
        itemStyle: { color: SOURCE_COLORS.thermal },
      },
      ...(hasTieLine
        ? [{
            name: '联络线受/送电', type: 'line' as const, smooth: true,
            showSymbol: false, data: hours.map((h) => valueOf(h, 'tieLine')),
            lineStyle: { color: TIE_LINE_COLOR, width: 1.5, type: 'dashed' as const },
            itemStyle: { color: TIE_LINE_COLOR },
          }]
        : []),
      ...(hasStorage
        ? [{
            name: '储能充放', type: 'line' as const, smooth: true,
            showSymbol: false, data: hours.map((h) => valueOf(h, 'storage')),
            lineStyle: { color: STORAGE_COLOR, width: 1.3, type: 'dotted' as const },
            itemStyle: { color: STORAGE_COLOR },
          }]
        : []),
      {
        name: '负荷', type: 'line' as const, smooth: true,
        showSymbol: false, data: hours.map((h) => valueOf(h, 'load')),
        lineStyle: { color: LOAD_COLOR, width: 2 },
        itemStyle: { color: LOAD_COLOR },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(226, 232, 240, 0.10)' },
            { offset: 1, color: 'rgba(226, 232, 240, 0.01)' },
          ]),
        },
        markLine: {
          symbol: 'none',
          silent: true,
          animation: false,
          lineStyle: { color: 'rgba(14, 246, 190, 0.65)', type: 'dashed' as const, width: 1.2 },
          label: {
            show: true,
            position: 'end' as const,
            formatter: cursorLabel,
            color: '#0ef6be',
            fontSize: 10.5,
            backgroundColor: 'rgba(10, 16, 31, 0.9)',
            padding: [2, 5],
            borderRadius: 2,
          },
          data: [{ xAxis: cursorLabel }],
        },
      },
      {
        name: 'ΔP 缺口/弃电', type: 'bar' as const, barWidth: 6,
        data: hours.map((h) => ({
          value: h.source === 'placeholder' ? null : h.gap,
          itemStyle: {
            color: h.gap >= 0 ? POSITIVE_COLOR : NEGATIVE_COLOR,
            opacity: h.hour === selectedHour ? 1 : 0.62,
          },
        })),
        yAxisIndex: 0,
      },
    ],
  };
}

function SnapshotMetric({ label, value, sub, color }: {
  label: string; value: string; sub: string; color: string;
}) {
  return (
    <div className="hud-metric-tile" style={{ position: 'relative', overflow: 'hidden' }}>
      <div style={{
        fontSize: 11.5, color: 'var(--text-dim)',
        letterSpacing: 0.8, marginBottom: 5,
        display: 'flex', alignItems: 'center', gap: 5,
      }}>
        <span style={{ width: 6, height: 6, background: color, opacity: 0.9, boxShadow: `0 0 6px ${color}` }} />
        {label}
      </div>
      <div className="tabular-nums" style={{
        fontFamily: 'var(--font-mono)', fontSize: 20, fontWeight: 700,
        color, lineHeight: 1.05, letterSpacing: -0.4,
      }}>{value}</div>
      <div style={{ fontSize: 11.5, color: 'var(--text-secondary)', marginTop: 3, fontFamily: 'var(--font-mono)' }}>{sub}</div>
    </div>
  );
}

function SourceStackRow({ hour, supply }: {
  hour: SupplyDemandHour;
  supply: number;
}) {
  const localTotal = hour.solar + hour.wind + hour.thermal;
  const denom = Math.max(localTotal, supply, 1);
  return (
    <>
      <div style={{ display: 'flex', height: 9, background: 'rgba(26, 38, 64, 0.9)', borderRadius: 2, overflow: 'hidden', marginBottom: 6 }}>
        {SOURCE_KEYS.map((k) => {
          const pct = (hour[k] / denom) * 100;
          if (pct <= 0) return null;
          return (
            <div
              key={k}
              title={`${SOURCE_LABELS[k]} ${pct.toFixed(1)}%`}
              style={{
                width: `${Math.min(100, pct)}%`,
                background: SOURCE_COLORS[k],
                boxShadow: 'inset 0 0 6px rgba(0,0,0,0.3)',
                transition: 'width 0.35s ease',
              }}
            />
          );
        })}
        {hour.tieLine !== undefined && hour.tieLine > 0 && (
          <div
            title={`外来受电 ${((hour.tieLine / denom) * 100).toFixed(1)}%`}
            style={{ width: `${Math.min(100, (hour.tieLine / denom) * 100)}%`, background: '#64748b' }}
          />
        )}
      </div>

      {SOURCE_KEYS.map((k) => {
        const pct = (hour[k] / denom) * 100;
        return (
          <div key={k} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '2.5px 0' }}>
            <span style={{ width: 7, height: 7, background: SOURCE_COLORS[k], boxShadow: `0 0 5px ${SOURCE_COLORS[k]}66` }} />
            <span style={{ fontSize: 12.5, color: 'var(--text-secondary)', width: 34 }}>{SOURCE_LABELS[k]}</span>
            <span style={{ flex: 1, height: 6, background: 'rgba(26, 38, 64, 0.8)', borderRadius: 1, overflow: 'hidden' }}>
              <span style={{
                display: 'block', height: '100%', width: `${Math.min(100, pct)}%`,
                background: SOURCE_COLORS[k], opacity: 0.9,
                transition: 'width 0.35s ease',
              }} />
            </span>
            <span className="tabular-nums" style={{ fontSize: 12.5, fontFamily: 'var(--font-mono)', color: 'var(--text-primary)', width: 68, textAlign: 'right' }}>
              {hour[k].toFixed(0)} MW
            </span>
            <span className="tabular-nums" style={{ fontSize: 11.5, fontFamily: 'var(--font-mono)', color: 'var(--text-dim)', width: 46, textAlign: 'right' }}>
              {pct.toFixed(1)}%
            </span>
          </div>
        );
      })}
      {hour.tieLine !== undefined && Math.abs(hour.tieLine) > 0.1 && (
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: 11.5, color: 'var(--text-dim)', marginTop: 4, fontFamily: 'var(--font-mono)' }}>
          <span>{hour.tieLine >= 0 ? '外来受电' : '外送计划'}: <strong style={{ color: 'var(--text-secondary)' }}>{Math.abs(hour.tieLine).toFixed(0)} MW</strong></span>
          {hour.storage !== undefined && (
            <span>储能: <strong style={{ color: hour.storage > 0 ? '#60a5fa' : hour.storage < 0 ? 'var(--accent-cyan)' : 'var(--text-secondary)' }}>
              {hour.storage > 0 ? `放电 ${hour.storage.toFixed(0)}` : hour.storage < 0 ? `充电 ${Math.abs(hour.storage).toFixed(0)}` : '待机 0'} MW
            </strong></span>
          )}
        </div>
      )}
    </>
  );
}

interface Props {
  cityName: string;
  externalDate?: string;
  onDateSelect?: (date: string) => void;
  overrideData?: SupplyDemandAllData | null;
  sandboxLabel?: string;
}

export default function SupplyDemandPanel({
  cityName,
  externalDate,
  onDateSelect,
  overrideData = null,
  sandboxLabel,
}: Props) {
  const { data: fetchedData, loading: fetchLoading, error: fetchError } = useDataFetch<SupplyDemandAllData>(DATA_URL);
  const data = overrideData ?? fetchedData;
  const loading = overrideData ? false : fetchLoading;
  const error = overrideData ? null : fetchError;

  const city = useMemo<SupplyDemandCity | null>(
    () => data?.cities.find((c) => c.city === cityName) ?? null,
    [data, cityName],
  );

  const days = useMemo(
    () => (city?.days ?? []).slice().sort((a, b) => a.date.localeCompare(b.date)),
    [city],
  );

  const [selectedDate, setSelectedDate] = useState<string>('');
  const [selectedHour, setSelectedHour] = useState(() => Math.min(23, Math.max(0, new Date().getHours())));
  const lastCityRef = useRef<string>('');

  // 默认对齐今日/最近日 (无外部联动日期时才在内部初始化)
  useEffect(() => {
    if (days.length === 0 || externalDate) return;
    if (lastCityRef.current === cityName && selectedDate) return;
    lastCityRef.current = cityName;
    const todayKey = toDateKey(new Date());
    const day = nearestDay(days, todayKey);
    const nextDate = day.date;
    const nextHour = defaultHourForDay(day, nextDate === todayKey, new Date().getHours());
    queueMicrotask(() => {
      setSelectedDate(nextDate);
      setSelectedHour(nextHour);
    });
  }, [days, cityName, selectedDate, externalDate]);

  // 外部日期有效时直接采用外部日期, 避免在 effect 内同步 setState
  const activeDate = useMemo(() => {
    if (externalDate && days.some((d) => d.date === externalDate)) return externalDate;
    if (selectedDate && days.some((d) => d.date === selectedDate)) return selectedDate;
    if (days.length === 0) return '';
    return nearestDay(days, toDateKey(new Date())).date;
  }, [externalDate, selectedDate, days]);

  const selectedDay = useMemo(
    () => days.find((d) => d.date === activeDate) ?? null,
    [days, activeDate],
  );

  const hour = useMemo(() => {
    if (!selectedDay) return null;
    return selectedDay.hours.find((h) => h.hour === selectedHour) ?? selectedDay.hours[0] ?? null;
  }, [selectedDay, selectedHour]);

  const handleDateChange = (date: string) => {
    setSelectedDate(date);
    onDateSelect?.(date);
    const day = days.find((d) => d.date === date);
    if (day) setSelectedHour(defaultHourForDay(day, date === toDateKey(new Date()), new Date().getHours()));
  };

  const panelTitle = `${cityName} · 供需快照`;

  if (loading) {
    return (
      <DataPanel title={panelTitle} accent="amber">
        <div style={{ fontSize: 12, color: 'var(--text-dim)', textAlign: 'center', padding: 26 }}>加载中...</div>
      </DataPanel>
    );
  }

  if (error) {
    return (
      <DataPanel title={panelTitle} accent="amber">
        <div style={{ fontSize: 12, color: 'var(--accent-red)', textAlign: 'center', padding: 26 }}>
          供需数据加载失败：{error}
        </div>
      </DataPanel>
    );
  }

  if (!data || !city || days.length === 0) {
    return (
      <DataPanel title={panelTitle} accent="amber">
        <div style={{ fontSize: 12, color: 'var(--text-dim)', textAlign: 'center', padding: 26 }}>
          该市暂无供需数据
        </div>
      </DataPanel>
    );
  }

  if (!selectedDay || !hour) {
    return (
      <DataPanel title={panelTitle} accent="amber">
        <div style={{ fontSize: 12, color: 'var(--text-dim)', textAlign: 'center', padding: 26 }}>加载中...</div>
      </DataPanel>
    );
  }

  const supply = hour.supply;
  const gap = hour.gap;
  const gapBalanced = Math.abs(gap) < 1;
  const gapColor = gapBalanced ? 'var(--accent-cyan)' : gap > 0 ? POSITIVE_COLOR : NEGATIVE_COLOR;
  const gapSub = gapBalanced ? '闭环平衡 · MW' : gap > 0 ? '弃风光余电 · MW' : '缺口切负荷 · MW';
  const generatedAt = data.generatedAt ? data.generatedAt.slice(0, 16) : '—';

  const todayKey = toDateKey(new Date());
  const isToday = selectedDay.date === todayKey;
  const periodLabel = isToday ? '今日' : (selectedDay.source === 'past' ? '过去日' : '未来日');
  const dayRisk = selectedDay.risk;
  const dayCarbon = selectedDay.carbon;

  let sourceNote: string;
  if (hour.source === 'placeholder') {
    sourceNote = '该时段暂无数据';
  } else if (hour.source === 'carried') {
    sourceNote = '该时段沿用/插值补全';
  } else if (hour.solarSource === 'api') {
    sourceNote = '和风太阳辐射预报→28° POA';
  } else if (selectedDay.source === 'past') {
    sourceNote = '过去日云量估算→28° POA';
  } else if (isSolarAllZero(selectedDay)) {
    sourceNote = '辐照数据不足';
  } else {
    sourceNote = '云量估算→28° POA';
  }

  return (
    <DataPanel
      title={panelTitle}
      accent="amber"
      extra={
        <span className={`hud-badge ${sandboxLabel ? 'hud-badge-amber' : city.irradianceSource === 'api' ? 'hud-badge-cyan' : 'hud-badge-amber'}`}>
          {sandboxLabel ? `沙盘 · ${sandboxLabel}` : (city.zone || (city.irradianceSource === 'api' ? '实测辐射源' : '云量估算源'))}
        </span>
      }
    >
      {/* Installed capacity strip */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 4,
        marginBottom: 10, padding: '6px 8px',
        background: 'rgba(13, 21, 39, 0.55)',
        border: '1px solid rgba(30, 46, 78, 0.75)',
        borderRadius: 2,
        fontSize: 11.5, fontFamily: 'var(--font-mono)',
      }}>
        <div style={{ color: 'var(--text-secondary)' }}>
          光 <span className="tabular-nums" style={{ color: SOURCE_COLORS.solar, fontWeight: 600 }}>{(city.capacity.pv / 1000).toFixed(2)}</span>G
        </div>
        <div style={{ color: 'var(--text-secondary)', textAlign: 'center' }}>
          风 <span className="tabular-nums" style={{ color: SOURCE_COLORS.wind, fontWeight: 600 }}>{(city.capacity.wind / 1000).toFixed(2)}</span>G
        </div>
        <div style={{ color: 'var(--text-secondary)', textAlign: 'center' }}>
          火 <span className="tabular-nums" style={{ color: SOURCE_COLORS.thermal, fontWeight: 600 }}>{(city.capacity.thermal / 1000).toFixed(2)}</span>G
        </div>
        <div style={{ color: 'var(--text-secondary)', textAlign: 'right' }}>
          储 <span className="tabular-nums" style={{ color: '#60a5fa', fontWeight: 600 }}>{((city.capacity.storage ?? 0) / 1000).toFixed(2)}</span>G
        </div>
      </div>

      {/* Time-of-interest selector */}
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, marginBottom: 10 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <span style={{ fontSize: 11.5, color: 'var(--text-dim)', letterSpacing: 0.8 }}>数据时点 · 选择日期 / 时刻</span>
          <span style={{ fontSize: 11.5, color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
            {hour.temp !== undefined ? `${hour.temp}°C · ${hour.windSpeed ?? '-'} m/s` : ''}
          </span>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <select
            className="hud-select"
            value={activeDate}
            onChange={(e) => handleDateChange(e.target.value)}
            style={{ flex: 2 }}
          >
            {days.map((d) => (
              <option
                key={d.date}
                value={d.date}
                style={{ color: d.source === 'past' ? '#8497b0' : 'var(--accent-amber)' }}
              >
                {d.date.slice(5)} {d.source === 'past' ? '(历史)' : '(预报)'}
              </option>
            ))}
          </select>
          <select
            className="hud-select hud-select-cyan"
            value={selectedHour}
            onChange={(e) => setSelectedHour(Number(e.target.value))}
            style={{ flex: 1 }}
          >
            {Array.from({ length: 24 }, (_, h) => h).map((h) => (
              <option key={h} value={h}>{String(h).padStart(2, '0')}:00</option>
            ))}
          </select>
        </div>
      </div>

      {/* Snapshot hero */}
      <div style={{ display: 'grid', gridTemplateColumns: '1.28fr 1fr 1fr', gap: 8, marginBottom: 10 }}>
        <SnapshotMetric
          label="供需净额 ΔP"
          value={gapBalanced ? '0.0' : `${gap > 0 ? '+' : ''}${gap.toFixed(1)}`}
          sub={gapSub}
          color={gapColor}
        />
        <SnapshotMetric label="预测负荷" value={hour.load.toFixed(1)} sub="MW" color="var(--text-primary)" />
        <SnapshotMetric label="有效供给" value={supply.toFixed(1)} sub="MW" color="var(--accent-cyan)" />
      </div>

      {/* ALARP Dual-Risk & Carbon metrics strip */}
      {dayRisk && dayCarbon && (
        <div style={{
          padding: '8px 10px',
          marginBottom: 10,
          background: 'rgba(13, 21, 39, 0.55)',
          border: '1px solid rgba(30, 46, 78, 0.8)',
          borderRadius: 2,
          display: 'flex',
          flexDirection: 'column',
          gap: 5,
          fontSize: 12,
        }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
            <span style={{ color: 'var(--text-secondary)' }}>
              保供 <strong style={{ color: ALARP_ZONE_META[dayRisk.cutZone].color }}>[{ALARP_ZONE_META[dayRisk.cutZone].label}]</strong>
              <span className="tabular-nums" style={{ color: 'var(--text-dim)', marginLeft: 5, fontFamily: 'var(--font-mono)' }}>
                备用≥{(dayRisk.minReserveRatio * 100).toFixed(1)}%
              </span>
            </span>
            <span style={{ color: 'var(--text-secondary)' }}>
              消纳 <strong style={{ color: ALARP_ZONE_META[dayRisk.necZone].color }}>[{ALARP_ZONE_META[dayRisk.necZone].label}]</strong>
              <span className="tabular-nums" style={{ color: 'var(--text-dim)', marginLeft: 5, fontFamily: 'var(--font-mono)' }}>
                弃率{(dayRisk.curtRatio * 100).toFixed(1)}%
              </span>
            </span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11.5, color: 'var(--text-dim)', fontFamily: 'var(--font-mono)' }}>
            <span>绿电占比 <strong style={{ color: 'var(--accent-cyan)' }}>{dayCarbon.greenPenetrationPct.toFixed(1)}%</strong></span>
            <span>节煤 <strong style={{ color: 'var(--accent-amber)' }}>{dayCarbon.coalSavedTce.toFixed(0)}</strong> tce</span>
            <span>减碳 <strong style={{ color: '#22c55e' }}>{dayCarbon.co2AvoidedT.toFixed(0)}</strong> tCO₂</span>
          </div>
        </div>
      )}

      {/* Generation source mix */}
      <div style={{ marginBottom: 4 }}>
        <div style={{ fontSize: 11.5, color: 'var(--text-dim)', letterSpacing: 0.8, marginBottom: 5 }}>
          电源结构占比 <span style={{ color: 'var(--text-secondary)' }}>· 含闭环调峰</span>
        </div>
        <SourceStackRow hour={hour} supply={supply} />
        <div style={{ fontSize: 11, color: 'var(--text-dim)', marginTop: 5 }}>
          {sandboxLabel ? `沙盘推演 (${sandboxLabel})` : periodLabel} · {generatedAt} · {sourceNote}
        </div>
      </div>

      {/* 24h curve */}
      <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid rgba(30, 46, 78, 0.8)' }}>
        <div style={{
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          fontSize: 11.5, color: 'var(--text-dim)', letterSpacing: 0.8,
          marginBottom: 4,
        }}>
          <span>24h 闭环供需曲线 <span style={{ color: 'var(--text-secondary)' }}>· {selectedDay.date}</span></span>
          <span style={{ color: 'var(--accent-cyan)', fontFamily: 'var(--font-mono)' }}>游标 {String(selectedHour).padStart(2, '0')}:00</span>
        </div>
        <ReactECharts option={buildChartOption(selectedDay, selectedHour)} style={{ height: 220 }} />
      </div>
    </DataPanel>
  );
}

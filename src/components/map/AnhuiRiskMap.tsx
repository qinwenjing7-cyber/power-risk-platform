import { useEffect, useRef } from 'react';
import * as echarts from 'echarts';
import type { RiskLevel, NewEnergyCapacity } from '../../types';
import { RISK_COLORS, RISK_LABELS } from '../../types';
import { ANHUI_CENTER } from '../../utils/constants';

interface CityRisk {
  name: string;
  riskScore: number;
  riskLevel: RiskLevel;
}

interface Props {
  data: CityRisk[];
  onCityClick?: (city: CityRisk) => void;
  selectedCity?: string;
  height?: number;
  neutral?: boolean;
  pieData?: NewEnergyCapacity[] | null;
}

/* ------------------------------------------------------------------
 * GeoJSON 模块级缓存：整个应用生命周期只下载、注册一次。
 * (之前每次点击城市都会重新 fetch + 重建图表)
 * ------------------------------------------------------------------ */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
let geoPromise: Promise<any> | null = null;

function loadAnhuiGeo() {
  if (!geoPromise) {
    geoPromise = fetch('/data/anhui-geo.json')
      .then((r) => {
        if (!r.ok) throw new Error(`GeoJSON HTTP ${r.status}`);
        return r.json();
      })
      .then((geo) => {
        echarts.registerMap('anhui', geo);
        return geo;
      })
      .catch((err) => {
        geoPromise = null; // 失败后允许下次重试
        throw err;
      });
  }
  return geoPromise;
}

function renderCapacityTooltipHtml(cityName: string, item: NewEnergyCapacity): string {
  const existing = Math.max(0, item.existing);
  const underConst = Math.max(0, item.underConstruction);
  const total = existing + underConst;
  const existPct = total > 0 ? (existing / total) * 100 : 0;
  const r = 27;
  const circ = 2 * Math.PI * r;
  const existLen = (existPct / 100) * circ;
  const constLen = circ - existLen;
  const isOfficial = item.sourceTag === '官方披露';
  const badgeStyle = isOfficial
    ? 'color:#0ef6be;background:rgba(14,246,190,0.12);border:1px solid rgba(14,246,190,0.42);'
    : 'color:#94a3b8;background:rgba(132,151,176,0.1);border:1px solid rgba(132,151,176,0.3);';

  return `
    <div style="min-width:254px;max-width:296px;padding:12px 14px;background:rgba(7,13,26,0.96);border:1px solid rgba(14,246,190,0.45);border-radius:3px;box-shadow:0 10px 28px rgba(0,0,0,0.6),0 0 14px rgba(14,246,190,0.14);font-family:'HarmonyOS Sans','Microsoft YaHei',sans-serif;color:#e2e8f0;white-space:normal;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding-bottom:8px;margin-bottom:10px;border-bottom:1px solid rgba(30,46,78,0.85);">
        <span style="font-size:14px;font-weight:700;letter-spacing:0.6px;color:#f0a500;">${cityName}</span>
        ${item.sourceTag ? `<span style="font-size:10.5px;padding:1px 6px;border-radius:2px;font-family:Consolas,monospace;${badgeStyle}">${item.sourceTag}</span>` : ''}
      </div>
      <div style="display:flex;align-items:center;gap:14px;">
        <svg width="72" height="72" viewBox="0 0 72 72" style="flex-shrink:0;">
          <circle cx="36" cy="36" r="${r}" fill="none" stroke="rgba(26,38,64,0.9)" stroke-width="8"></circle>
          <circle cx="36" cy="36" r="${r}" fill="none" stroke="#0ef6be" stroke-width="8" stroke-dasharray="${existLen.toFixed(2)} ${circ.toFixed(2)}" transform="rotate(-90 36 36)"></circle>
          <circle cx="36" cy="36" r="${r}" fill="none" stroke="#f0a500" stroke-width="8" stroke-dasharray="${constLen.toFixed(2)} ${circ.toFixed(2)}" stroke-dashoffset="${(-existLen).toFixed(2)}" transform="rotate(-90 36 36)"></circle>
          <text x="36" y="34" text-anchor="middle" dominant-baseline="central" fill="#e2e8f0" font-size="13" font-weight="700" font-family="Consolas,monospace">${existPct.toFixed(0)}%</text>
          <text x="36" y="48" text-anchor="middle" dominant-baseline="central" fill="#8497b0" font-size="8.5">已有占比</text>
        </svg>
        <div style="flex:1;display:flex;flex-direction:column;gap:6px;font-size:12px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
            <span style="display:inline-flex;align-items:center;gap:5px;color:#8497b0;"><span style="width:7px;height:7px;background:#0ef6be;display:inline-block;"></span>已有装机</span>
            <span style="font-family:Consolas,monospace;font-weight:700;color:#0ef6be;">${Math.round(existing)} MW</span>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;">
            <span style="display:inline-flex;align-items:center;gap:5px;color:#8497b0;"><span style="width:7px;height:7px;background:#f0a500;display:inline-block;"></span>在建/规划</span>
            <span style="font-family:Consolas,monospace;font-weight:700;color:#f0a500;">${Math.round(underConst)} MW</span>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;padding-top:4px;border-top:1px dashed rgba(38,57,95,0.85);">
            <span style="color:#8497b0;">合计规模</span>
            <span style="font-family:Consolas,monospace;font-weight:700;color:#e2e8f0;">${Math.round(total)} MW</span>
          </div>
        </div>
      </div>
      ${item.sourceNote ? `<div style="margin-top:9px;padding-top:6px;border-top:1px solid rgba(30,46,78,0.65);font-size:10.5px;color:#64748b;line-height:1.45;">${item.sourceNote}</div>` : ''}
    </div>
  `;
}

/* eslint-disable @typescript-eslint/no-explicit-any */
function buildOption(
  _geoJson: any,
  data: CityRisk[],
  neutral: boolean,
  pieData: NewEnergyCapacity[] | null,
  selectedCity?: string,
) {
  const hasCapacityTooltip = Boolean(pieData && pieData.length > 0);
  const capacityMap = new Map<string, NewEnergyCapacity>();
  if (pieData) {
    for (const item of pieData) {
      capacityMap.set(item.city, item);
    }
  }

  const mapData = data.map((d) => {
    const isSelected = Boolean(selectedCity && d.name === selectedCity);
    return {
      name: d.name,
      value: neutral ? 0 : d.riskScore,
      itemStyle: isSelected
        ? {
            borderColor: neutral ? '#0ef6be' : '#f0a500',
            borderWidth: 2.6,
            shadowColor: neutral ? 'rgba(14, 246, 190, 0.5)' : 'rgba(240, 165, 0, 0.55)',
            shadowBlur: 14,
            ...(neutral ? { areaColor: '#15243e' } : {}),
          }
        : undefined,
      label: isSelected
        ? {
            show: true,
            color: neutral ? '#0ef6be' : '#ffffff',
            fontWeight: 700,
            fontSize: 12,
          }
        : undefined,
    };
  });

  const option: any = {
    tooltip: hasCapacityTooltip
      ? {
          trigger: 'item',
          triggerOn: 'mousemove|click',
          confine: true,
          padding: 0,
          borderWidth: 0,
          backgroundColor: 'transparent',
          extraCssText: 'box-shadow:none;',
          formatter: (params: any) => {
            if (!params.name) return '';
            const cap = capacityMap.get(params.name);
            if (!cap) return `<strong>${params.name}</strong>`;
            return renderCapacityTooltipHtml(params.name, cap);
          },
        }
      : {
          trigger: 'item',
          backgroundColor: 'rgba(13, 19, 33, 0.95)',
          borderColor: '#1a2640',
          textStyle: { color: '#e2e8f0', fontSize: 12 },
          formatter: (params: any) => {
            if (!params.name) return '';
            const city = data.find((d) => d.name === params.name);
            if (!city) return params.name;
            if (neutral) return `<strong>${city.name}</strong>`;
            return `<strong>${city.name}</strong><br/>
              风险评分: <span style="color:${RISK_COLORS[city.riskLevel]}">${city.riskScore.toFixed(1)}</span><br/>
              风险等级: <span style="color:${RISK_COLORS[city.riskLevel]}">${RISK_LABELS[city.riskLevel]}</span>`;
          },
        },
    geo: {
      map: 'anhui',
      roam: false,
      center: ANHUI_CENTER,
      zoom: 1.15,
      label: {
        show: true,
        color: neutral ? '#c8d6e5' : '#1a1a2e',
        fontSize: 11,
        fontWeight: neutral ? 500 : 600,
      },
      itemStyle: {
        areaColor: neutral ? '#0d1321' : 'transparent',
        borderColor: 'rgba(255, 255, 255, 0.5)',
        borderWidth: 1.5,
      },
      emphasis: { disabled: true },
    },
    series: [{
      type: 'map',
      map: 'anhui',
      geoIndex: 0,
      roam: false,
      data: mapData,
      itemStyle: {
        areaColor: neutral ? '#0d1321' : undefined,
        borderColor: 'rgba(255, 255, 255, 0.5)',
        borderWidth: 1.5,
      },
      emphasis: neutral ? {
        itemStyle: { areaColor: '#1a2640', borderColor: 'var(--accent-cyan)', borderWidth: 2 },
        label: { color: 'var(--accent-cyan)', fontSize: 13, fontWeight: 700 },
      } : {
        itemStyle: { borderColor: '#f0a500', borderWidth: 2 },
        label: { color: '#f0a500', fontSize: 13, fontWeight: 700 },
      },
      label: {
        show: true,
        color: neutral ? '#c8d6e5' : '#1a1a2e',
        fontSize: 11,
        fontWeight: neutral ? 500 : 600,
      },
    }],
  };

  if (!neutral) {
    option.visualMap = {
      type: 'piecewise',
      pieces: [
        { gte: 80, color: '#ef4444' },
        { gte: 60, lt: 80, color: '#f97316' },
        { gte: 40, lt: 60, color: '#f0a500' },
        { gte: 20, lt: 40, color: '#84cc16' },
        { lt: 20, color: '#22c55e' },
      ],
      show: false,
    };
  }

  return option;
}
/* eslint-enable @typescript-eslint/no-explicit-any */

export default function AnhuiRiskMap({ data, onCityClick, selectedCity, height, neutral = false, pieData = null }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<HTMLDivElement>(null);
  const instanceRef = useRef<echarts.ECharts | null>(null);

  // 用 ref 保存最新的回调和数据：点击事件只绑定一次，
  // 父组件传入内联箭头函数也不会再导致图表重建。
  const onCityClickRef = useRef(onCityClick);
  const dataRef = useRef(data);
  useEffect(() => {
    onCityClickRef.current = onCityClick;
    dataRef.current = data;
  });

  // ① 图表实例：仅在挂载时创建一次，卸载时销毁
  useEffect(() => {
    if (!chartRef.current) return;
    const inst = echarts.init(chartRef.current, undefined, { renderer: 'canvas' });
    instanceRef.current = inst;

    inst.on('click', (params) => {
      if (params.componentType === 'series' && params.name) {
        const city = dataRef.current.find((d) => d.name === params.name);
        if (city) onCityClickRef.current?.(city);
      }
    });

    const handleResize = () => inst.resize();
    window.addEventListener('resize', handleResize);

    // Block ECharts wheel zoom at the DOM level
    const el = containerRef.current;
    const blockWheel = (e: WheelEvent) => {
      e.preventDefault();
      e.stopPropagation();
    };
    el?.addEventListener('wheel', blockWheel, { passive: false });

    return () => {
      window.removeEventListener('resize', handleResize);
      el?.removeEventListener('wheel', blockWheel);
      inst.dispose();
      instanceRef.current = null;
    };
  }, []);

  // ② 数据变化：只更新配置，不重建实例
  useEffect(() => {
    let cancelled = false;
    loadAnhuiGeo()
      .then((geoJson) => {
        if (cancelled || !instanceRef.current) return;
        instanceRef.current.setOption(buildOption(geoJson, data, neutral, pieData, selectedCity), true);
      })
      .catch((err) => console.error('Map load error:', err));
    return () => { cancelled = true; };
  }, [data, neutral, pieData, selectedCity]);

  return (
    <div ref={containerRef} style={{ width: '100%', height: height || '100%', flex: height ? undefined : 1, minHeight: height ? undefined : 0 }}>
      <div ref={chartRef} style={{ width: '100%', height: '100%' }} />
    </div>
  );
}

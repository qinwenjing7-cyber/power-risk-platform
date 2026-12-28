import type { SupplyDemandCity, SupplyDemandDay } from '../types';
import { COAL_FACTOR_TCE_PER_MWH, CO2_FACTOR_T_PER_MWH } from './v3SandboxEngine';

export interface StrategyAction {
  side: '荷侧节能' | '源侧调峰' | '网侧互济' | '储能协同';
  color: string;
  action: string;
  impactTag: string;
}

export interface StrategyPrescription {
  alertTier: 'tier1_emergency' | 'tier2_alarp' | 'tier3_normal';
  badgeText: string;
  badgeColor: string;
  headline: string;
  actions: StrategyAction[];
}

function formatHourRange(hours: number[]): string {
  if (hours.length === 0) return '全时段';
  const sorted = [...hours].sort((a, b) => a - b);
  return `${sorted[0]}:00–${sorted[sorted.length - 1] + 1}:00`;
}

/**
 * 基于导师技术报告 3.2.4–3.2.5 节（表 4.2.1/4.2.2 与第 141–145 页策略体系）
 * 根据城市当前日期的 ALARP 双维风险动态生成「源-网-荷-储分级保供与节能减排处方」。
 */
export function generateStrategyPrescription(
  city: SupplyDemandCity,
  day: SupplyDemandDay,
  scenarioLabel?: string,
): StrategyPrescription {
  const risk = day.risk;
  const score = risk?.riskScore ?? 3;
  const dominant = risk?.dominantRisk ?? 'safe';
  const hours = day.hours.filter((h) => h.source !== 'placeholder');

  const deficitHours = hours.filter((h) => (h.sheddingMw ?? 0) > 1);
  const peakShedMw = Math.max(...deficitHours.map((h) => h.sheddingMw ?? 0), 0);
  const curtHours = hours.filter((h) => (h.curtailmentMw ?? 0) > 5);
  const peakCurtMw = Math.max(...curtHours.map((h) => h.curtailmentMw ?? 0), 0);
  const totalCurtMwh = hours.reduce((s, h) => s + (h.curtailmentMw ?? 0), 0);
  const peakLoadMw = Math.max(...hours.map((h) => h.load), 0);

  const storageMw = city.capacity.storage ?? 0;
  const thermalMw = city.capacity.thermal;
  const ctxPrefix = scenarioLabel ? `【${scenarioLabel}】` : '';

  const alertTier: StrategyPrescription['alertTier'] =
    score >= 60 ? 'tier1_emergency' : score >= 20 ? 'tier2_alarp' : 'tier3_normal';
  const badgeText =
    alertTier === 'tier1_emergency'
      ? '一级应急响应 · ALARP 不可接受区'
      : alertTier === 'tier2_alarp'
        ? '二级协同调控 · ALARP 优化区'
        : '三级常规运行 · 可忽略低风险区';
  const badgeColor =
    alertTier === 'tier1_emergency'
      ? '#ef4444'
      : alertTier === 'tier2_alarp'
        ? '#f0a500'
        : '#22c55e';

  // 分支 1：保供缺口主导
  if (dominant === 'supply' && peakShedMw > 1) {
    const drPotentialMw = Math.round(peakLoadMw * 0.1);
    const drWindow = formatHourRange(deficitHours.map((h) => h.hour));
    const estDrMwh = drPotentialMw * Math.max(2, deficitHours.length);
    const tieSupportMw = Math.round(Math.max(120, peakShedMw * 0.55));
    const coalReserveMw = Math.round(thermalMw * 0.1);

    return {
      alertTier,
      badgeText,
      badgeColor,
      headline: `${ctxPrefix}${city.city}在 ${drWindow} 预计出现保供缺口（峰值 ${peakShedMw.toFixed(0)} MW），建议优先启动需求侧柔性削峰并联动跨市支援。`,
      actions: [
        {
          side: '荷侧节能',
          color: '#0ef6be',
          action: `启动楼宇空调温控上调 1–2°C 与高耗能工业错峰避峰，覆盖 ${drWindow} 尖峰时段。`,
          impactTag: `削峰 ≈ ${drPotentialMw} MW / 减碳 ${(estDrMwh * CO2_FACTOR_T_PER_MWH).toFixed(0)} tCO₂`,
        },
        {
          side: '源侧调峰',
          color: '#f97316',
          action: '解除煤电机组非计划压降限制，提前开启热备用容量，严控晚峰 18:00 爬坡响应速度。',
          impactTag: `释放顶峰 ≈ ${coalReserveMw} MW`,
        },
        {
          side: '网侧互济',
          color: '#3b82f6',
          action: '向两淮煤电基地及富余邻市申请临时跨区应急受电通道增援，动态校核断面重载。',
          impactTag: `建议增援 ${tieSupportMw} MW`,
        },
        {
          side: '储能协同',
          color: '#f0a500',
          action: `提前在午间/低谷充满本地 ${storageMw.toFixed(0)} MW 抽蓄与新型储能，于晚峰缺口集中放电顶峰。`,
          impactTag: `顶峰放电 ${(storageMw * 2).toFixed(0)} MWh`,
        },
      ],
    };
  }

  // 分支 2：弃风光消纳主导
  if (dominant === 'curtailment' && peakCurtMw > 5) {
    const curtWindow = formatHourRange(curtHours.map((h) => h.hour));
    const deepCoalMw = Math.round(thermalMw * 0.135); // 45% -> 30% * 0.9可用率
    const extraAbsorbMwh = Math.min(totalCurtMwh, deepCoalMw * Math.max(2, curtHours.length));
    const loadShiftMw = Math.round(Math.min(peakCurtMw * 0.3, peakLoadMw * 0.08));

    return {
      alertTier,
      badgeText,
      badgeColor,
      headline: `${ctxPrefix}${city.city}在 ${curtWindow} 出现绿电消纳受阻（峰值弃电 ${peakCurtMw.toFixed(0)} MW，当日弃电 ${totalCurtMwh.toFixed(0)} MWh），需强化源储协同降碳。`,
      actions: [
        {
          side: '源侧调峰',
          color: '#f97316',
          action: '引导煤电开展灵活性深度调峰改造，将最小技术出力由 45% 下探至 30%，为风光让路。',
          impactTag: `腾出空间 ≈ ${deepCoalMw} MW`,
        },
        {
          side: '储能协同',
          color: '#f0a500',
          action: `在 ${curtWindow} 引导储能、抽蓄与电车有序充电满功率吸纳富裕绿电，晚峰反送电网。`,
          impactTag: `单日多消纳 ${(extraAbsorbMwh * 0.6).toFixed(0)} MWh`,
        },
        {
          side: '网侧互济',
          color: '#3b82f6',
          action: '动态调减受端外购电基荷，或通过跨市通道将富余绿电外送至皖江负荷中心就近消纳。',
          impactTag: `消纳节煤 ${(extraAbsorbMwh * COAL_FACTOR_TCE_PER_MWH).toFixed(0)} tce`,
        },
        {
          side: '荷侧节能',
          color: '#0ef6be',
          action: '下发午间谷价引导信号，组织蓄冰空调、冷链与电解类负荷移峰填谷增加绿电利用。',
          impactTag: `增纳 ≈ ${loadShiftMw} MW / 减碳 ${(extraAbsorbMwh * CO2_FACTOR_T_PER_MWH).toFixed(0)} tCO₂`,
        },
      ],
    };
  }

  // 分支 3：ALARP 备用偏紧或三级常规运行
  const minResPct = ((risk?.minReserveRatio ?? 1) * 100).toFixed(1);
  return {
    alertTier,
    badgeText,
    badgeColor,
    headline:
      alertTier === 'tier3_normal'
        ? `${ctxPrefix}${city.city}全天源荷闭环平衡（最低备用率 ${minResPct}%），绿电实现高效就地消纳。`
        : `${ctxPrefix}${city.city}未发生切负荷但部分时段备用偏紧（最低备用率 ${minResPct}%），建议保持预防性监视。`,
    actions: [
      {
        side: '源侧调峰',
        color: '#f97316',
        action: '维持火电常规经济调度与合理热备用，关注气象预报云量突变带来的光伏爬坡。',
        impactTag: `备用率 ≥ ${minResPct}%`,
      },
      {
        side: '储能协同',
        color: '#f0a500',
        action: `保持 ${storageMw.toFixed(0)} MW 储能 SOC 处于 45%–65% 居中区间，兼顾随时充电与放电备用。`,
        impactTag: '双向灵活调节',
      },
      {
        side: '网侧互济',
        color: '#3b82f6',
        action: '按日计划正常执行省内联络线交换，保障输电断面无重载越限。',
        impactTag: '通道运行平稳',
      },
      {
        side: '荷侧节能',
        color: '#0ef6be',
        action: '无需启动强制干预，维持常态化分时电价引导用户绿色错峰用电。',
        impactTag: `当日减碳 ${(day.carbon?.co2AvoidedT ?? 0).toFixed(0)} tCO₂`,
      },
    ],
  };
}

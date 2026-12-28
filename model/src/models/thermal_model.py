"""
火力发电与源-网-荷-储闭环调度模型

说明:
  · 保留 V2 开环日曲线函数 calc_thermal_power_v2 (向后兼容 export_supply_demand.py)。
  · 新增 V3 闭环调峰调度 dispatch_thermal_storage_24h (对应导师报告图 4.4.5):
      外来电基荷 → 风光优先消纳 → 火电受最小技术出力(45%)与爬坡率(30%/h)约束闭环调节
      → 储能削峰填谷 → 精确输出失负荷 MW、弃风光 MW、上旋备用率及 SOC 轨迹。
"""

# ========== 火电参数 (可配置, 默认典型值) ==========
THERMAL_CAPACITY = 4000.0   # 火电装机容量 (MW) — 合肥示例值
AVAILABILITY = 0.90         # 可用率 (考虑检修、非计划停运)
MIN_TECH_RATIO = 0.45       # 深度调峰最小技术出力系数 (占可用容量 45%)
MAX_RAMP_RATIO = 0.30       # 单小时最大爬坡率 (占可用容量 30%/h)

# V2 24小时固定出力系数 (向后兼容)
HOURLY_OUTPUT_RATIO = [
    0.55, 0.50, 0.48, 0.48, 0.50, 0.55,   # 0-5点 深夜低谷
    0.62, 0.72, 0.85, 0.88, 0.86, 0.80,   # 6-11点 早高峰
    0.75, 0.72, 0.70, 0.72, 0.78, 0.85,   # 12-17点 白天腰荷
    0.92, 0.95, 0.90, 0.85, 0.78, 0.65,   # 18-23点 晚高峰回落
]


def calc_thermal_available(
    capacity: float = THERMAL_CAPACITY,
    availability: float = AVAILABILITY,
) -> float:
    """火电可用容量 (MW): P_avail = 装机容量 × 可用率"""
    return capacity * availability


def calc_output_ratio(hour: int) -> float:
    """某小时的出力系数 (0~1, V2 固定日曲线)"""
    return HOURLY_OUTPUT_RATIO[hour % 24]


def calc_thermal_power_v2(
    hour: int,
    capacity: float = THERMAL_CAPACITY,
    availability: float = AVAILABILITY,
) -> float:
    """火电实时出力 (MW) — V2 开环日曲线 (向后兼容)"""
    return calc_thermal_available(capacity, availability) * calc_output_ratio(hour)


def dispatch_thermal_storage_24h(
    loads: list[float],
    solars: list[float],
    winds: list[float],
    thermal_capacity: float,
    availability: float = AVAILABILITY,
    min_tech_ratio: float = MIN_TECH_RATIO,
    ramp_ratio: float = MAX_RAMP_RATIO,
    tie_line_mw: float = 0.0,
    flexible_tie: bool = True,
    tie_min_ratio: float = 0.50,
    storage_power_mw: float = 0.0,
    storage_energy_mwh: float = 0.0,
    storage_eff: float = 0.92,
) -> list[dict]:
    """V3 源-网-荷-储 24h 闭环净负荷调峰调度 (对应导师报告图 4.4.5)

    约定符号:
      storage > 0  表示储能放电补缺口
      storage < 0  表示储能充电消纳富裕新能源
      gap < 0      表示供不应求 (gap = -shedding_mw, 失负荷)
      gap > 0      表示新能源无法完全消纳 (gap = +curtailment_mw, 弃风光)
    """
    n = min(len(loads), len(solars), len(winds))
    if n == 0:
        return []

    p_max = calc_thermal_available(thermal_capacity, availability)
    p_min = p_max * min_tech_ratio
    ramp_max = p_max * ramp_ratio

    if storage_power_mw > 0.0 and storage_energy_mwh <= 0.0:
        storage_energy_mwh = storage_power_mw * 2.0

    soc = 0.5 * storage_energy_mwh
    init_net = loads[0] - solars[0] - winds[0] - tie_line_mw
    prev_th = min(p_max, max(p_min, init_net))

    avg_load = sum(max(0.0, x) for x in loads[:n]) / max(1, n)

    records: list[dict] = []
    for t in range(n):
        load_t = max(0.0, loads[t])
        pv_t = max(0.0, solars[t])
        w_t = max(0.0, winds[t])

        # 受端城市灵活外来电: 午间新能源高发时优先适当压降外来受电, 避免无谓弃风光
        # 送端基地外送计划: 随负荷日内峰谷弹性调节 (低谷 65% ~ 高峰 105%)
        if tie_line_mw > 0.0 and flexible_tie:
            tie_t = min(tie_line_mw, max(tie_line_mw * tie_min_ratio, load_t - pv_t - w_t - p_min))
        elif tie_line_mw < 0.0 and flexible_tie:
            export_factor = min(1.05, max(0.65, 0.65 + 0.35 * (load_t / max(1.0, avg_load))))
            tie_t = tie_line_mw * export_factor
        else:
            tie_t = tie_line_mw

        # 净负荷: 扣除不可控风光与外来电后需本地火电承担的功率
        net_load = load_t - pv_t - w_t - tie_t
        target_th = min(p_max, max(p_min, net_load))
        # 叠加爬坡率约束与出力上下限
        th_t = min(prev_th + ramp_max, max(prev_th - ramp_max, target_th))
        th_t = min(p_max, max(p_min, th_t))
        prev_th = th_t

        raw_bal = pv_t + w_t + tie_t + th_t - load_t
        storage_p = 0.0
        shedding_mw = 0.0
        curtailment_mw = 0.0

        if raw_bal > 0.0:
            # 富裕绿电 → 优先给储能充电, 充不下则计入弃风光
            if storage_power_mw > 0.0 and storage_energy_mwh > 0.0:
                ch = min(raw_bal, storage_power_mw, (storage_energy_mwh - soc) / storage_eff)
                soc += ch * storage_eff
                storage_p = -ch
                curtailment_mw = max(0.0, raw_bal - ch)
            else:
                curtailment_mw = raw_bal
        elif raw_bal < 0.0:
            # 供电缺口 → 优先由储能放电顶峰, 仍不够则计入失负荷
            if storage_power_mw > 0.0 and storage_energy_mwh > 0.0:
                dis = min(-raw_bal, storage_power_mw, soc * storage_eff)
                soc -= dis / storage_eff
                storage_p = dis
                shedding_mw = max(0.0, -raw_bal - dis)
            else:
                shedding_mw = -raw_bal

        # 有效供给与净缺口
        supply_t = pv_t + w_t + tie_t + th_t + max(0.0, storage_p) - curtailment_mw
        gap_t = (pv_t + w_t + tie_t + th_t + storage_p) - load_t

        # 向上旋转备用容量 (火电可增发 + 储能当前可瞬时放出功率)
        avail_dis = min(storage_power_mw, soc * storage_eff) if storage_power_mw > 0.0 else 0.0
        reserve_up_mw = (p_max - th_t) + avail_dis
        reserve_ratio = reserve_up_mw / load_t if load_t > 0.0 else 1.0

        records.append({
            'hour': t,
            'solar': round(pv_t, 1),
            'wind': round(w_t, 1),
            'thermal': round(th_t, 1),
            'tie_line': round(tie_t, 1),
            'storage': round(storage_p, 1),
            'load': round(load_t, 1),
            'supply': round(supply_t, 1),
            'gap': round(gap_t, 1),
            'shedding_mw': round(shedding_mw, 1),
            'curtailment_mw': round(curtailment_mw, 1),
            'reserve_up_mw': round(reserve_up_mw, 1),
            'reserve_ratio': round(reserve_ratio, 4),
            'soc_mwh': round(soc, 1),
        })

    return records


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    # 简单闭环测试: 午间光伏高发 + 晚高峰缺口
    loads = [5000 + 2500 * (1 if 18 <= h <= 21 else 0) for h in range(24)]
    solars = [max(0.0, 3200 * (1 - ((h - 12) / 5) ** 2)) if 7 <= h <= 17 else 0.0 for h in range(24)]
    winds = [600.0] * 24
    res = dispatch_thermal_storage_24h(loads, solars, winds, thermal_capacity=4500.0, tie_line_mw=2000.0, storage_power_mw=500.0)
    print(f"闭环调度测试: 24h 最大失负荷={max(r['shedding_mw'] for r in res):.1f} MW, "
          f"最大弃风光={max(r['curtailment_mw'] for r in res):.1f} MW, "
          f"最小备用率={min(r['reserve_ratio'] for r in res)*100:.1f}%")

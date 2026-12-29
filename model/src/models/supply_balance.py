"""
供需平衡与 ALARP 双维风险评估、双碳核算模型

核心内容:
  · 保留 V2 基础函数 calc_supply / calc_gap / classify_risk (向后兼容 export_supply_demand.py)。
  · 新增 V3 导师报告 3.2.3 节 ALARP 准则双维风险评价 (表 4.2.1 失负荷风险 + 表 4.2.2 弃风光风险):
      - 失负荷风险 R_cut = P_r_cut × 削减负荷比例 (4% / 30% 双分界线)
      - 弃风光风险 R_NEC = P_r_NEC × 弃风光比例   (2% / 10% 双分界线)
      - 连续 0~100 综合风险评分 (CRI) + 与前端统一的五级风险等级
  · 新增双碳减排核算 calc_carbon_metrics (服务节能减排大赛量化展示):
      - 绿电替代节约标煤 (tce) 与减少 CO2 排放量 (tCO2)
"""

# ========== 导师报告 3.2.3 节 ALARP 风险常量 (第 117~119 页) ==========
CONTINGENCY_PROB = 5.98e-5    # 区域电网基准元件失效概率水平
R_CUT_LOW = 2.39e-6           # 失负荷可忽略线 (减供负荷 4%)
R_CUT_HIGH = 1.79e-5          # 失负荷不可接受线 (减供负荷 30%)
R_NEC_LOW = 1.20e-6           # 弃风光可忽略线 (弃率 2%)
R_NEC_HIGH = 5.98e-6          # 弃风光不可接受线 (弃率 10%)

# ========== 双碳核算系数 (全国煤电平均水平) ==========
COAL_FACTOR_TCE_PER_MWH = 0.302     # 标准煤耗 302 gce/kWh = 0.302 tce/MWh
CO2_FACTOR_T_PER_MWH = 0.5366       # 生态环境部&国家统计局公告(2024年第33号)2022年全国电力平均碳排放因子 0.5366 tCO2/MWh


def calc_supply(solar: float, wind: float, thermal: float) -> float:
    """总供给出力 (MW) = 光伏 + 风电 + 火电"""
    return solar + wind + thermal


def calc_gap(supply: float, load: float) -> float:
    """供需缺口 (MW): ΔP = 供给 - 负荷"""
    return supply - load


def classify_risk(gap: float, load: float) -> dict:
    """V2 单小时缺口比例五级分级 (保留向后兼容)"""
    if load <= 0:
        return {'level': 'safe', 'label': '安全', 'ratio': 0.0}

    ratio = abs(gap) / load * 100.0
    if gap >= 0:
        return {'level': 'safe', 'label': '富余/平衡', 'ratio': ratio}
    if ratio < 2:
        return {'level': 'safe', 'label': '安全', 'ratio': ratio}
    if ratio < 5:
        return {'level': 'blue', 'label': '关注', 'ratio': ratio}
    if ratio < 10:
        return {'level': 'yellow', 'label': '预警', 'ratio': ratio}
    if ratio < 20:
        return {'level': 'orange', 'label': '较高', 'ratio': ratio}
    return {'level': 'red', 'label': '严重', 'ratio': ratio}


def _score_to_level(score: float) -> tuple[str, str]:
    """与前端 RISK_LABELS 统一的五级风险映射"""
    if score >= 80:
        return 'critical', '极高风险'
    if score >= 60:
        return 'high', '高风险'
    if score >= 40:
        return 'medium', '中等风险'
    if score >= 20:
        return 'moderate', '较低风险'
    return 'low', '低风险'


def evaluate_alarp_day_risk(day_records: list[dict]) -> dict:
    """V3 基于 ALARP 准则的单日双维供需风险评估 (导师报告表 4.2.1 & 表 4.2.2)

    day_records: dispatch_thermal_storage_24h 返回的逐小时记录列表
    """
    if not day_records:
        return {
            'max_cut_ratio': 0.0, 'r_cut': 0.0, 'cut_zone': 'low',
            'curt_ratio': 0.0, 'r_nec': 0.0, 'nec_zone': 'low',
            'deficit_hours': 0, 'tight_hours': 0, 'min_reserve_ratio': 1.0,
            'supply_risk_score': 3.0, 'curtail_risk_score': 0.0,
            'dominant_risk': 'safe',
            'risk_score': 3.0, 'risk_level': 'low', 'risk_label': '低风险',
        }

    # 1. 失负荷风险 (表 4.2.1)
    max_cut_ratio = max(r.get('shedding_mw', 0.0) / max(1.0, r.get('load', 0.0)) for r in day_records)
    r_cut = CONTINGENCY_PROB * max_cut_ratio
    if r_cut > R_CUT_HIGH:
        cut_zone = 'high'
    elif r_cut >= R_CUT_LOW:
        cut_zone = 'alarp'
    else:
        cut_zone = 'low'

    # 2. 弃风光消纳风险 (表 4.2.2)
    total_re = sum(r.get('solar', 0.0) + r.get('wind', 0.0) for r in day_records)
    total_curt = sum(r.get('curtailment_mw', 0.0) for r in day_records)
    curt_ratio = total_curt / max(1.0, total_re) if total_re > 0 else 0.0
    r_nec = CONTINGENCY_PROB * curt_ratio
    if r_nec > R_NEC_HIGH:
        nec_zone = 'high'
    elif r_nec >= R_NEC_LOW:
        nec_zone = 'alarp'
    else:
        nec_zone = 'low'

    # 3. 持续时长与备用裕度
    deficit_hours = sum(1 for r in day_records if r.get('shedding_mw', 0.0) > 1.0)
    tight_hours = sum(1 for r in day_records if r.get('reserve_ratio', 1.0) < 0.08)
    min_reserve_ratio = min(r.get('reserve_ratio', 1.0) for r in day_records)

    # 4. 双维分项风险评分与综合风险指数 CRI (0~100)
    # 4a) 保供失负荷风险评分 (备用紧张度 + 切负荷深度 + 缺电持续时长)
    comp_reserve = max(0.0, (0.15 - min_reserve_ratio) / 0.15) * 32.0
    comp_cut = min(54.0, (max_cut_ratio / 0.25) * 54.0)
    comp_dur = min(14.0, deficit_hours * 2.5)
    supply_risk_score = round(min(98.0, comp_reserve + comp_cut + comp_dur), 1)

    # 4b) 弃风光消纳风险评分 (对齐 ALARP 表 4.2.2: 2%→20分, 10%→62分高风险线)
    if curt_ratio < 0.02:
        curtail_risk_raw = (curt_ratio / 0.02) * 18.0
    elif curt_ratio < 0.10:
        curtail_risk_raw = 20.0 + ((curt_ratio - 0.02) / 0.08) * 42.0
    else:
        curtail_risk_raw = min(82.0, 62.0 + ((curt_ratio - 0.10) / 0.20) * 20.0)
    curtail_risk_score = round(curtail_risk_raw, 1)

    # 综合评分取保供与消纳双风险的主导项 (避免"70%弃光却判成低风险")
    risk_score = round(min(98.0, max(3.0, supply_risk_score, curtail_risk_score)), 1)
    risk_level, risk_label = _score_to_level(risk_score)
    if supply_risk_score >= curtail_risk_score and supply_risk_score >= 20.0:
        dominant_risk = 'supply'
    elif curtail_risk_score >= 20.0:
        dominant_risk = 'curtailment'
    else:
        dominant_risk = 'safe'

    return {
        'max_cut_ratio': round(max_cut_ratio, 4),
        'r_cut': r_cut,
        'cut_zone': cut_zone,
        'curt_ratio': round(curt_ratio, 4),
        'r_nec': r_nec,
        'nec_zone': nec_zone,
        'deficit_hours': deficit_hours,
        'tight_hours': tight_hours,
        'min_reserve_ratio': round(min_reserve_ratio, 4),
        'supply_risk_score': supply_risk_score,
        'curtail_risk_score': curtail_risk_score,
        'dominant_risk': dominant_risk,
        'risk_score': risk_score,
        'risk_level': risk_level,
        'risk_label': risk_label,
    }


def calc_carbon_metrics(day_records: list[dict], dt_hours: float = 1.0) -> dict:
    """绿电消纳与节能减排量化指标 (服务节能减排大赛)"""
    green_gen = sum((r.get('solar', 0.0) + r.get('wind', 0.0)) * dt_hours for r in day_records)
    curtailed = sum(r.get('curtailment_mw', 0.0) * dt_hours for r in day_records)
    green_absorbed = max(0.0, green_gen - curtailed)
    total_load = sum(r.get('load', 0.0) * dt_hours for r in day_records)

    coal_saved_tce = green_absorbed * COAL_FACTOR_TCE_PER_MWH
    co2_avoided_t = green_absorbed * CO2_FACTOR_T_PER_MWH
    co2_lost_t = curtailed * CO2_FACTOR_T_PER_MWH
    penetration_pct = (green_absorbed / total_load * 100.0) if total_load > 0 else 0.0

    return {
        'green_gen_mwh': round(green_gen, 1),
        'green_absorbed_mwh': round(green_absorbed, 1),
        'curtailed_mwh': round(curtailed, 1),
        'coal_saved_tce': round(coal_saved_tce, 1),
        'co2_avoided_t': round(co2_avoided_t, 1),
        'co2_lost_curtailment_t': round(co2_lost_t, 1),
        'green_penetration_pct': round(penetration_pct, 1),
    }


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    sample = [
        {'hour': h, 'solar': 1500.0 if 8 <= h <= 16 else 0.0, 'wind': 600.0,
         'load': 5500.0, 'shedding_mw': 400.0 if h in (19, 20) else 0.0,
         'curtailment_mw': 0.0, 'reserve_ratio': 0.0 if h in (19, 20) else 0.15}
        for h in range(24)
    ]
    risk = evaluate_alarp_day_risk(sample)
    carbon = calc_carbon_metrics(sample)
    print(f"ALARP 风险: CRI={risk['risk_score']} ({risk['risk_label']}) | "
          f"R_cut={risk['r_cut']:.2e} [{risk['cut_zone']}] | "
          f"R_NEC={risk['r_nec']:.2e} [{risk['nec_zone']}]")
    print(f"节能减排: 消纳绿电={carbon['green_absorbed_mwh']} MWh | "
          f"节煤={carbon['coal_saved_tce']} tce | 减碳={carbon['co2_avoided_t']} tCO2")

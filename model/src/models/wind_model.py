"""
风电出力模型 — 公式代码化与 V3 安徽低风速区域校准

公式来源：
  · 导师报告公式(1-21) 风速影响系数: η_F = ((V - V_cut_in) / (V_r - V_cut_in))³
  · 实际风机功率曲线 (立方差):       P_W(v) = P_WT · (v³ - V_cut_in³) / (V_r³ - V_cut_in³)
  · V3 新增区域校准:
      1) Hellmann 风切变高度修正: v_hub = v_10m × (H_hub / 10)^α  (解决地面风速严重低估问题)
      2) 安徽内陆低风速风机参数:  H_hub=100m, α=0.16, V_r=11.0 m/s, 阵列综合效率=0.90
      3) 环境折减因子 K_W,env:    低温覆冰 + 极端大风渐进切出保护 (对应导师报告图 4.1.12)
"""

# ========== 典型风机参数常量 (保持向后兼容) ==========
V_CUT_IN = 3.0    # 切入风速 m/s (风机开始发电)
V_RATED = 13.0    # 通用额定风速 m/s (达到额定功率)
V_CUT_OUT = 25.0  # 切出风速 m/s (超过则停机保护)

# ========== 安徽内陆低风速风电场校准参数 (V3新增) ==========
HUB_HEIGHT_M = 120.0       # 安徽主流高塔架陆上风机轮毂高度 (m)
REF_HEIGHT_M = 10.0        # 气象站/和风 API 城区网格风速参考高度 (m)
WIND_SHEAR_ALPHA = 0.24    # 城郊过渡带风切变指数 (10m 城区站 → 120m 轮毂)
SITING_SPEEDUP = 1.12      # 风电场选址风廊增益系数 (WAsP 郊区/山脊微尺度加速)
V_CUT_IN_LOW_WIND = 2.5    # IEC IIIB 超低风速机型切入风速 (m/s)
V_RATED_LOW_WIND = 10.2    # IEC IIIB 超低风速机型额定风速 (m/s)
ARRAY_EFFICIENCY = 0.90    # 尾流损耗、变电与可用率综合折减系数
STD_PRESSURE_HPA = 1013.25 # 标准大气压 (hPa)
STD_TEMP_K = 288.15        # 标准温度 (15°C = 288.15 K)

# 测风点地形预设: (风切变指数 α, 选址风廊增益系数)
SITE_TERRAIN_PRESETS = {
    'urban_met_station': (0.24, 1.12),
    'open_wind_mast': (0.12, 1.00),
}


def calc_air_density_factor(
    temp_air: float = 20.0,
    pressure_hpa: float = STD_PRESSURE_HPA,
) -> float:
    """空气密度修正比 ρ / ρ₀ (IEC 61400-12-1 理想气体修正)"""
    ratio = (pressure_hpa / STD_PRESSURE_HPA) * (STD_TEMP_K / (temp_air + 273.15))
    return max(0.5, min(1.3, ratio))


def calc_wind_coefficient(
    wind_speed: float,
    v_cut_in: float = V_CUT_IN,
    v_rated: float = V_RATED,
) -> float:
    """公式(1-21): 风速影响系数 η_F (三次方形式, 用于影响指标评估)

    η_F = ((V - V_cut_in) / (V_r - V_cut_in))³
    仅适用于 V_cut_in < V ≤ V_r 区间
    """
    return ((wind_speed - v_cut_in) / (v_rated - v_cut_in)) ** 3


def calc_wind_power(
    p_wt: float,
    wind_speed: float,
    v_cut_in: float = V_CUT_IN,
    v_rated: float = V_RATED,
    v_cut_out: float = V_CUT_OUT,
) -> float:
    """实际风电输出功率 P_W(v) (MW, 立方差公式)

    四段分段函数:
      v ≤ V_cut_in       → 0
      V_cut_in < v < V_r → P_WT · (v³ - V_cut_in³) / (V_r³ - V_cut_in³)
      V_r ≤ v ≤ V_cut_out→ P_WT (满发)
      v > V_cut_out      → 0 (停机保护)
    """
    if wind_speed <= v_cut_in or wind_speed > v_cut_out:
        return 0.0
    if wind_speed >= v_rated:
        return p_wt
    return p_wt * (wind_speed ** 3 - v_cut_in ** 3) / (v_rated ** 3 - v_cut_in ** 3)


def calc_wind_power_factor(
    wind_speed: float,
    v_cut_in: float = V_CUT_IN,
    v_rated: float = V_RATED,
    v_cut_out: float = V_CUT_OUT,
) -> float:
    """风机出力比例系数 (0~1, 用于影响指标)"""
    if wind_speed <= v_cut_in or wind_speed > v_cut_out:
        return 0.0
    if wind_speed > v_rated:
        return 1.0
    return calc_wind_coefficient(wind_speed, v_cut_in, v_rated)


def calc_wind_impact_index(
    p_w_n: float,
    wind_speed: float,
    v_cut_in: float = V_CUT_IN,
    v_rated: float = V_RATED,
    v_cut_out: float = V_CUT_OUT,
) -> float:
    """风速对风电出力的总影响指标 I_W = P_W^N × 出力比例系数"""
    factor = calc_wind_power_factor(wind_speed, v_cut_in, v_rated, v_cut_out)
    return p_w_n * factor


def correct_wind_height(
    v_ref: float,
    h_hub: float = HUB_HEIGHT_M,
    h_ref: float = REF_HEIGHT_M,
    shear_alpha: float = WIND_SHEAR_ALPHA,
    siting_factor: float = SITING_SPEEDUP,
) -> float:
    """Hellmann 幂律风切变 + 选址风廊加速修正: 10m 地面站风速 → 轮毂高度风速 (m/s)"""
    if v_ref <= 0.0 or h_ref <= 0.0:
        return 0.0
    return max(0.0, v_ref) * ((h_hub / h_ref) ** shear_alpha) * siting_factor


def calc_wind_env_factor(
    temp_air: float = 20.0,
    v_hub: float = 6.0,
    precip_mm: float = 0.0,
) -> float:
    """极端环境折减系数 K_W,env (对应导师报告图 4.1.12)

    · 叶片覆冰风险: T<=-2°C 且降水>0.2mm → 0.72; T<=-4°C 干冷降效 → 0.85
    · 极端大风渐进切出: 22 < v_hub <= 25 m/s 区域机组梯次停机 (1.0 → 0.35)
    """
    k_ice = 1.0
    if temp_air <= -2.0 and precip_mm > 0.2:
        k_ice = 0.72
    elif temp_air <= -4.0:
        k_ice = 0.85

    k_gale = 1.0
    if 22.0 < v_hub <= V_CUT_OUT:
        # 22 m/s 时 1.0，25 m/s 时线性降至 0.35（>25 m/s 时功率曲线归零）
        frac = (v_hub - 22.0) / (V_CUT_OUT - 22.0)
        k_gale = 1.0 - 0.65 * frac

    return k_ice * k_gale


def calc_wind_power_calibrated(
    p_wt: float,
    wind_speed_10m: float,
    temp_air: float = 20.0,
    precip_mm: float = 0.0,
    h_hub: float = HUB_HEIGHT_M,
    shear_alpha: float = WIND_SHEAR_ALPHA,
    siting_factor: float = SITING_SPEEDUP,
    v_cut_in: float = V_CUT_IN_LOW_WIND,
    v_rated: float = V_RATED_LOW_WIND,
    array_eff: float = ARRAY_EFFICIENCY,
    pressure_hpa: float = STD_PRESSURE_HPA,
    use_air_density: bool = True,
) -> float:
    """V3 区域校准风电实际出力 (MW)

    流程: 10m 地面风速 → 轮毂风速 → IEC 61400-12-1 空气密度等效风速 → 立方差曲线 → 阵列效率 × 环境折减
    说明: 强风机械切出保护仍严格按真实轮毂风速 v_hub > V_CUT_OUT 判定。
    """
    v_hub = correct_wind_height(
        wind_speed_10m,
        h_hub=h_hub,
        shear_alpha=shear_alpha,
        siting_factor=siting_factor,
    )
    if v_hub > V_CUT_OUT:
        return 0.0
    if use_air_density:
        rho_ratio = calc_air_density_factor(temp_air=temp_air, pressure_hpa=pressure_hpa)
        v_eff = v_hub * (rho_ratio ** (1.0 / 3.0))
    else:
        v_eff = v_hub
    p_base = calc_wind_power(p_wt, v_eff, v_cut_in=v_cut_in, v_rated=v_rated, v_cut_out=V_CUT_OUT)
    k_env = calc_wind_env_factor(temp_air=temp_air, v_hub=v_hub, precip_mm=precip_mm)
    return p_base * array_eff * k_env


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    p_wt = 1000.0
    print(f"风速综合换算倍数 (10m站 → {HUB_HEIGHT_M:.0f}m轮毂, α={WIND_SHEAR_ALPHA}, 选址={SITING_SPEEDUP}): "
          f"{((HUB_HEIGHT_M / REF_HEIGHT_M) ** WIND_SHEAR_ALPHA) * SITING_SPEEDUP:.3f}x")
    print("v10(m/s) -> v120(m/s) -> 旧模型(MW) -> V3校准(MW) -> 低温覆冰(MW)")
    for v10 in [2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 12.0, 16.0, 18.0]:
        v100 = correct_wind_height(v10)
        p_old = calc_wind_power(p_wt, v10)
        p_new = calc_wind_power_calibrated(p_wt, v10)
        p_ice = calc_wind_power_calibrated(p_wt, v10, temp_air=-3.0, precip_mm=1.0)
        print(f"  {v10:4.1f}   ->   {v100:5.2f}   ->   {p_old:6.1f}   ->   {p_new:6.1f}   ->   {p_ice:6.1f}")

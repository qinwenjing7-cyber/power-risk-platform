"""
光伏出力模型 — 公式代码化与 V3 环境修正

公式来源（导师技术报告）：
  公式(1)    阴雨天气影响系数:   η_y = D_y / 365
  公式(2)    光伏实际出力:       P_v = P_STC · η_PV(T_cell) · (G_c / G_STC) · (1 - LOSS) · K_PV,weather
  公式(1-19) 高温天气影响系数:   η_T = Σ_{T>25}^{Tmax} δ_T · (D_T / 365),  δ_T = 1 - η_PV(T) (效率损失量)
  公式(1-20) 综合影响指标:       I_PV = P_PV^N · (η_y + η_T)

V3 修复说明：
  · 修复 calc_gao_wen_coefficient 中把剩余效率 η_PV 误当效率损失 δ_T 的符号反转 Bug；
  · 新增极端雨雪环境折减因子 calc_pv_weather_factor (对应报告图 4.1.12 的 K_PV,weather)。
"""

import math

# ========== 标准测试条件(STC)常量 ==========
G_STC = 1000.0   # 额定辐照度 W/m²
T_STC = 25.0     # 标准测试温度 °C
BETA_T = -0.004  # 光伏温度系数 (/°C), 温度每升高1°C效率下降约0.4%

# ========== 系统级参数 (V2新增, 可配置) ==========
NOCT = 45.0      # 组件额定工作温度 NOCT (°C), 行业典型值
LOSS_PCT = 14.0  # 系统损耗百分比 (%, PVGIS默认14), 含逆变器/线损/灰尘等


def calc_yin_yu_coefficient(d_y: float) -> float:
    """公式(1): 阴雨天气对光伏出力的影响系数

    η_y = D_y / 365
    d_y: 该市一年内发生阴雨天气的天数
    """
    return d_y / 365.0


def calc_eta_pv(temp: float) -> float:
    """光伏组件效率 η_PV (随温度变化, 基准效率为1)

    η_PV(T) = 1                     (T ≤ 25°C, 保持基准)
    η_PV(T) = 1 - 0.004 × (T - 25)  (T > 25°C, 每升1°C降0.4%)
    """
    if temp <= T_STC:
        return 1.0
    return max(0.0, 1.0 + BETA_T * (temp - T_STC))


def calc_cell_temperature(temp_air: float, g_c: float) -> float:
    """组件工作温度 T_cell (NOCT模型)

    T_cell = T_amb + (NOCT - 20) × (G_c / 800)

    temp_air: 环境气温 (°C)
    g_c     : 辐照度 (W/m²)
    """
    if g_c <= 0:
        return temp_air
    return temp_air + (NOCT - 20.0) * (g_c / 800.0)


def calc_pv_weather_factor(
    precip_mm: float = 0.0,
    temp_air: float = 20.0,
    snow: bool = False,
) -> float:
    """极端降水/覆雪天气修正系数 K_PV,weather (对应导师报告图 4.1.12)

    · 降雪/低温覆雪 (snow 或 T<=0°C 且降水>=2mm): 0.65
    · 暴雨/强降雨 (>=15mm/h): 0.90
    · 常规天气: 1.00
    """
    if snow or (temp_air <= 0.0 and precip_mm >= 2.0):
        return 0.65
    if precip_mm >= 15.0:
        return 0.90
    return 1.0


def calc_inverter_part_load_eff(g_c: float) -> float:
    """逆变器轻载效率修正曲线 η_inv(G) = 1 - 0.12 · exp(-G / 120)

    模拟低辐照时段逆变器空载损耗占比上升导致的效率折减。
    """
    if g_c <= 0.0:
        return 0.0
    return 1.0 - 0.12 * math.exp(-g_c / 120.0)


def calc_pv_output_v2(
    p_stc: float,
    g_c: float,
    temp_air: float,
    weather_factor: float = 1.0,
    include_part_load: bool = True,
) -> float:
    """公式(2) V2/V3: 光伏系统实际有功出力 (含组件温度修正 + 系统损耗 + 轻载逆变器折减 + 极端天气修正)

    P_v = P_STC · η_PV(T_cell) · (G_c / G_STC) · (1 - LOSS_PCT/100) · η_inv(G_c) · weather_factor

    p_stc            : 光伏额定功率 (MW)
    g_c              : 实际辐照度 (W/m², 推荐传入倾角斜面 POA)
    temp_air         : 环境气温 (°C)
    weather_factor   : 极端天气折减系数 K_PV,weather (默认 1.0)
    include_part_load: 是否计入低辐照逆变器轻载效率折减 (默认 True)
    """
    if g_c <= 0.0 or p_stc <= 0.0:
        return 0.0
    t_cell = calc_cell_temperature(temp_air, g_c)
    eta_pv = calc_eta_pv(t_cell)
    loss_factor = 1.0 - LOSS_PCT / 100.0
    part_load = calc_inverter_part_load_eff(g_c) if include_part_load else 1.0
    return p_stc * eta_pv * (g_c / G_STC) * loss_factor * part_load * weather_factor


def calc_gao_wen_coefficient(temp_days: dict) -> float:
    """公式(1-19): 高温天气影响系数 (V3 修复符号反转 Bug)

    η_T = Σ_{T>25}^{Tmax} δ_T · (D_T / 365)
    其中 δ_T = 1 - η_PV(T) = 0.004 × (T - 25) 为高温导致的效率损失量，
    温度越高、持续天数越长，η_T 越大。
    """
    total = 0.0
    for t, d_t in temp_days.items():
        if t <= T_STC:
            continue  # 只统计 25°C 以上产生效率损失的高温段
        delta_t = max(0.0, 1.0 - calc_eta_pv(t))
        total += delta_t * (d_t / 365.0)
    return total


def calc_pv_impact_index(
    p_pv_n: float,
    eta_y: float,
    eta_t: float,
) -> float:
    """公式(1-20): 极端天气对该地区光伏发电的影响指标

    I_PV = P_PV^N · (η_y + η_T)

    p_pv_n: 该市光伏装机容量的标么值(归一化值)
    eta_y : 阴雨天气影响系数 (公式1结果)
    eta_t : 高温天气影响系数 (公式1-19结果)
    """
    return p_pv_n * (eta_y + eta_t)


# ===== 别名: calc_pv_output 默认用 V2/V3 (含组件温度+损耗+可选天气修正) =====
calc_pv_output = calc_pv_output_v2


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    eta_y = calc_yin_yu_coefficient(d_y=90)
    print(f"η_y(阴雨系数) = {eta_y:.4f}")

    p_v = calc_pv_output(p_stc=1000, g_c=500, temp_air=35)
    print(f"P_v(实际出力, 含损耗+组件温度) = {p_v:.2f} MW")
    print(f"P_v(覆雪天气 K=0.65) = {calc_pv_output(1000, 500, -1, calc_pv_weather_factor(3.0, -1.0)):.2f} MW")

    # 验证高温系数单调递增 (修复前 40°C < 30°C 是反转 Bug!)
    c30 = calc_gao_wen_coefficient({30: 30})
    c35 = calc_gao_wen_coefficient({35: 30})
    c40 = calc_gao_wen_coefficient({40: 30})
    print(f"高温系数单调性检查(30天): 30°C={c30:.5f} < 35°C={c35:.5f} < 40°C={c40:.5f}")
    assert c30 < c35 < c40, "高温影响系数未单调递增!"

    i_pv = calc_pv_impact_index(p_pv_n=0.5, eta_y=eta_y, eta_t=calc_gao_wen_coefficient({30: 60, 35: 40, 40: 10}))
    print(f"I_PV(综合影响指标) = {i_pv:.4f}")

"""
负荷预测模型 — V2 旧版气候敏感模型 + V3 日内双峰平滑饱和温湿耦合模型

公式来源（导师技术报告）：
  · V2 (保留供消融实验对照):
      公式(1-14) I_L = T - (V - 1.0) / 3.0
      公式(1-15) P_L = P_L0 × exp(α_L × g(I_L))
  · V3 (图 4.1.11 + 图 4.1.12 + 图 4.4.5 + 图 4.4.15):
      P_L(t) = P_L0 × D_base(t) × W_day × K_climate(T, RH, V, city)
      1) D_base(t): 归一化 24h 日内双峰基线曲线 (均值 1.000, 峰谷差率 39.3%)
      2) K_climate: 以 10~24°C 舒适区为底的 C¹ 平滑双侧 tanh 饱和 U 型响应，
         消除旧版指数无界爆炸 (40°C→4.48x) 与边界跳变问题，并计入夏季闷热湿度效应
      3) CITY_TEMP_SENSITIVITY: 严格取自导师报告图 4.4.15 的安徽 16 市温度敏感系数
"""
import math

# ========== V2 旧版参数 (保留供消融对比) ==========
ALPHA_HIGH = 0.1    # I_L ≥ 25.0 (夏季高负荷档)
ALPHA_MILD = 0.001  # 8.0 < I_L < 25.0 (温和档)
ALPHA_LOW = 0.05    # I_L ≤ 8.0 (冬季低温档)

# ========== V3 归一化 24h 日内双峰负荷基线 (均值=24.00/24=1.000, 峰谷差率=39.3%) ==========
DIURNAL_LOAD_PROFILE = [
    0.82, 0.78, 0.75, 0.74, 0.74, 0.77,   # 00-05 深夜低谷
    0.85, 0.96, 1.07, 1.13, 1.14, 1.10,   # 06-11 早高峰
    1.03, 1.02, 1.06, 1.08, 1.10, 1.14,   # 12-17 午间与下午腰荷
    1.19, 1.22, 1.21, 1.14, 1.03, 0.93,   # 18-23 晚高峰与回落
]

# ========== 导师报告图 4.4.15: 安徽省 16 市温度负荷敏感系数 ==========
CITY_TEMP_SENSITIVITY = {
    '淮北市': 5.614, '亳州市': 5.600, '宿州市': 5.330, '蚌埠市': 5.163,
    '阜阳市': 5.093, '滁州市': 4.909, '淮南市': 4.813, '六安市': 4.715,
    '合肥市': 4.531, '马鞍山市': 4.046, '芜湖市': 4.040, '宣城市': 3.951,
    '黄山市': 3.913, '铜陵市': 3.880, '池州市': 3.873, '安庆市': 3.737,
}
HEFEI_REF_SENSITIVITY = 4.531


def calc_weather_index(temp: float, wind_speed: float) -> float:
    """公式(1-14): 用电需求气象条件指数

    I_L = T - (V - 1.0) / 3.0
    """
    return temp - (wind_speed - 1.0) / 3.0


def calc_load_factor(i_l: float) -> float:
    """负荷敏感度系数 α_L (V2 分三段)"""
    if i_l >= 25.0:
        return ALPHA_HIGH
    if i_l > 8.0:
        return ALPHA_MILD
    return ALPHA_LOW


def calc_load_v2(
    p_l0: float,
    temp: float,
    wind_speed: float,
) -> float:
    """公式(1-15) V2 旧版 (保留用于向后兼容及消融实验对比)"""
    i_l = calc_weather_index(temp, wind_speed)

    if i_l >= 25.0:
        g_i = i_l - 25.0
    elif i_l > 8.0:
        g_i = abs(i_l - 16.5)
    else:
        g_i = 8.0 - i_l

    alpha = calc_load_factor(i_l)
    return p_l0 * math.exp(alpha * g_i)


def calc_climate_load_multiplier(
    temp: float,
    humidity: float = 60.0,
    wind_speed: float = 2.0,
    city_name: str = '合肥市',
) -> float:
    """V3 气候负荷响应倍率 K_climate (C¹ 平滑双侧饱和 U 型曲线)

    · 舒适中性区: 10°C ~ 24°C (核心舒适点 22°C 附近, 倍率=1.0)
    · 高温制冷区: t_eff > 24°C, 采用 tanh 饱和上界 (+0.62 * city_scale), 模拟空调满载饱和
    · 低温采暖区: t_eff < 10°C, 采用 tanh 饱和上界 (+0.38 * city_scale), 模拟电采暖投入
    · 城市差异化: 按报告图 4.4.15 皖北/皖江/皖南敏感系数柔和调制 (±12% 左右)
    """
    s_city = CITY_TEMP_SENSITIVITY.get(city_name, HEFEI_REF_SENSITIVITY) / HEFEI_REF_SENSITIVITY
    city_scale = 0.5 + 0.5 * s_city

    if temp > 24.0:
        t_eff = temp + 0.055 * max(0.0, humidity - 55.0) - 0.15 * max(0.0, wind_speed - 2.0)
    elif temp < 12.0:
        t_eff = temp - 0.25 * max(0.0, wind_speed - 1.0)
    else:
        t_eff = temp

    delta_cool = 0.0
    delta_heat = 0.0
    if t_eff > 24.0:
        delta_cool = 0.62 * city_scale * math.tanh(((t_eff - 24.0) / 11.5) ** 1.35)
    elif t_eff < 10.0:
        delta_heat = 0.38 * city_scale * math.tanh(((10.0 - t_eff) / 12.0) ** 1.30)

    return 1.0 + delta_cool + delta_heat


def calc_load_calibrated(
    p_l0: float,
    temp: float,
    wind_speed: float = 2.0,
    hour: int = 12,
    humidity: float = 60.0,
    city_name: str = '合肥市',
    is_weekend: bool = False,
) -> float:
    """V3 校准逐小时负荷模型 (MW)

    P_L(t) = P_L0 × D_base(t) × W_day × K_climate(T, RH, V, city)
    """
    diurnal = DIURNAL_LOAD_PROFILE[hour % 24]
    week_factor = 0.94 if is_weekend else 1.0
    climate = calc_climate_load_multiplier(temp, humidity=humidity, wind_speed=wind_speed, city_name=city_name)
    return p_l0 * diurnal * week_factor * climate


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    p_l0 = 7200.0  # 合肥日均基础负荷校准参考值 (MW)
    avg_prof = sum(DIURNAL_LOAD_PROFILE) / len(DIURNAL_LOAD_PROFILE)
    pv_ratio = (max(DIURNAL_LOAD_PROFILE) - min(DIURNAL_LOAD_PROFILE)) / max(DIURNAL_LOAD_PROFILE) * 100
    print(f"日内曲线均值={avg_prof:.4f} (期望1.0000), 峰谷差率={pv_ratio:.1f}%")
    print("\n温度(°C) -> V2旧版(12时,无饱和) -> V3气候倍率 -> V3校准19时晚峰(MW)")
    for t in [-5, 0, 8, 10, 16.5, 22, 24, 30, 35, 38, 40, 42]:
        old_v = calc_load_v2(p_l0, t, 2.0)
        mult = calc_climate_load_multiplier(t, humidity=65.0, wind_speed=2.0, city_name='合肥市')
        new_peak = calc_load_calibrated(p_l0, t, 2.0, hour=19, humidity=65.0, city_name='合肥市')
        print(f"  {t:4.1f}   ->   {old_v:9.1f} MW   ->   {mult:5.3f}x   ->   {new_peak:8.1f} MW")

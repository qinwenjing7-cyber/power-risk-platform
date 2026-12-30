"""
辐照度估算与斜面转换模型

背景：
  · 和风太阳辐射接口按次收费，只给合肥调用真实水平面总辐照度 GHI；其余城市用本模型估算。
  · 实际光伏电站通常按最佳倾角（安徽约 28° 朝南）安装，因此采用
    Erbs 散射分解 + Hay-Davies (1980) 各向异性斜面转换（GHI → POA），消除“水平面直算倾角电站”的系统偏差。

核心模块：
  ① 太阳几何与时差方程 (_solar_geometry / solar_elevation)
  ② 晴空辐照度 —— Haurwitz 模型 (clear_sky_ghi)
  ③ 云量衰减   —— Kasten-Czeplak 模型 (cloud_attenuation)
  ④ 斜面转换   —— Erbs 分解 + Hay-Davies (1980) 各向异性模型 (ghi_to_poa / estimate_poa)

参考文献：
  Haurwitz, B. (1945). Insolation in relation to cloudiness and cloud density.
  Kasten, F. & Czeplak, G. (1980). Solar and terrestrial radiation dependent on cloud.
  Erbs, D. G., Klein, S. A. & Duffie, J. A. (1982). Estimation of the diffuse radiation fraction.
  Liu, B. Y. H. & Jordan, R. C. (1960). Interrelationship and characteristic distribution of radiation.
  Hay, J. E. & Davies, J. A. (1980). Calculation of the solar radiation incident on an inclined surface.
"""
import math
from datetime import datetime

# ========== 常量 ==========
SOLAR_CONSTANT_W = 1098.0   # Haurwitz 模型系数 (W/m²)
SOLAR_EXTRA_W = 1367.0      # 大气层外太阳常数 (W/m²)
EAST_LONGITUDE_STD = 120.0  # 东八区标准经线
DEFAULT_TILT_DEG = 28.0     # 安徽光伏阵列典型最佳倾角 (度)
DEFAULT_ALBEDO = 0.20       # 地面反射率 (反照率)
AEROSOL_TRANSMITTANCE = 0.82  # 华东气溶胶/大气浑浊度综合透过率修正系数 (校准 Haurwitz 乡村晴空偏高)

# 天气现象码 → 云量档位 (0~1)，用于历史数据兜底
# 和风 icon 编码规范: 1xx晴/多云, 3xx雨, 4xx雪, 5xx雾霾
ICON_CLOUD_MAP = [
    (100, 0.10),  # 晴
    (102, 0.25),  # 少云
    (103, 0.40),  # 晴间多云
    (101, 0.60),  # 多云
    (104, 0.90),  # 阴
    (150, 0.10),  # 晴(夜)
    (152, 0.25),  # 少云(夜)
    (153, 0.40),  # 晴间多云(夜)
    (151, 0.60),  # 多云(夜)
    (154, 0.90),  # 阴(夜)
]


def cloud_from_icon(icon_code) -> float:
    """由和风 icon 编码推算云量档位 (0~1)"""
    try:
        code = int(icon_code)
    except (TypeError, ValueError):
        return 0.5

    for c, v in ICON_CLOUD_MAP:
        if code == c:
            return v
    if 300 <= code < 400:      # 雨
        return 0.90
    if 400 <= code < 500:      # 雪
        return 0.90
    if 500 <= code < 600:      # 雾霾
        return 0.85
    return 0.5                 # 未知 → 中间值


def cloud_from_text(text: str) -> float:
    """由天气描述文字推算云量档位 (0~1), 作为 icon 不可用时的兜底"""
    if not text:
        return 0.5
    t = str(text)
    if '晴' in t and ('间' in t or '多云' in t):
        return 0.40
    if '晴' in t:
        return 0.10
    if '少云' in t:
        return 0.25
    if '多云' in t:
        return 0.60
    if '阴' in t:
        return 0.90
    if any(k in t for k in ('雨', '雪', '雾', '霾', '沙', '尘')):
        return 0.88
    return 0.5


def _solar_geometry(lat: float, lon: float, dt: datetime) -> tuple[float, float, float]:
    """计算太阳几何参数 (含时差方程 EoT 修正)

    返回: (太阳赤纬 deg, 时角 deg, 太阳高度角 deg)
    """
    n = dt.timetuple().tm_yday

    # 太阳赤纬 (度)
    decl_deg = 23.45 * math.sin(math.radians(360.0 * (284 + n) / 365.0))

    # 近似时差方程 EoT (分钟)
    b = math.radians(360.0 * (n - 81) / 364.0)
    eot_min = 9.87 * math.sin(2.0 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)

    # 真太阳时(小时) = 地方时 + 经度修正 + 时差方程修正
    solar_time = dt.hour + dt.minute / 60.0 + (lon - EAST_LONGITUDE_STD) / 15.0 + eot_min / 60.0

    # 时角 (度) : 正午为0, 每小时15度
    ha_deg = (solar_time - 12.0) * 15.0

    lat_r = math.radians(lat)
    decl_r = math.radians(decl_deg)
    ha_r = math.radians(ha_deg)

    sin_h = (
        math.sin(lat_r) * math.sin(decl_r)
        + math.cos(lat_r) * math.cos(decl_r) * math.cos(ha_r)
    )
    elev_deg = math.degrees(math.asin(max(-1.0, min(1.0, sin_h))))
    return decl_deg, ha_deg, elev_deg


def solar_elevation(lat: float, lon: float, dt: datetime) -> float:
    """计算太阳高度角 (度)

    lat/lon: 纬度/经度 (度)
    dt     : 北京时间 datetime
    """
    _, _, elev_deg = _solar_geometry(lat, lon, dt)
    return elev_deg


def clear_sky_ghi(elevation_deg: float) -> float:
    """晴空水平面辐照度 (W/m²) —— Haurwitz 模型

    GHI_clear = 1098 × cos(z) × exp(-0.059 / cos(z))
    其中 z 为天顶角 = 90° - 高度角
    """
    if elevation_deg <= 0:
        return 0.0
    cos_z = math.cos(math.radians(90.0 - elevation_deg))
    if cos_z <= 0.01:
        return 0.0
    return SOLAR_CONSTANT_W * cos_z * math.exp(-0.059 / cos_z)


def cloud_attenuation(cloud_frac: float) -> float:
    """云量衰减系数 (0~1) —— Kasten-Czeplak 模型

    GHI = GHI_clear × (1 - 0.75 × C^3.4)
    C 为云量比例 0~1
    """
    c = max(0.0, min(1.0, cloud_frac))
    return 1.0 - 0.75 * (c ** 3.4)


def estimate_ghi(lat: float, lon: float, dt: datetime, cloud_frac: float) -> float:
    """估算水平面总辐照度 GHI (W/m²)

    lat/lon    : 城市经纬度
    dt         : 北京时间
    cloud_frac : 云量比例 0~1 (可由 cloud 字段/icon/text 得到)
    """
    elev = solar_elevation(lat, lon, dt)
    ghi_clear = clear_sky_ghi(elev)
    return ghi_clear * AEROSOL_TRANSMITTANCE * cloud_attenuation(cloud_frac)


def ghi_to_poa(
    ghi: float,
    lat: float,
    lon: float,
    dt: datetime,
    tilt_deg: float = DEFAULT_TILT_DEG,
    albedo: float = DEFAULT_ALBEDO,
) -> float:
    """水平面总辐照度 GHI → 正南最佳倾角斜面总辐照度 POA (W/m²)

    采用 Erbs 散射分解 + Duffie-Beckman 直射倾角因子 + Hay-Davies (1980) 各向异性天空散射模型。
    """
    if ghi <= 0.0:
        return 0.0

    decl_deg, ha_deg, elev_deg = _solar_geometry(lat, lon, dt)
    if elev_deg <= 2.0:
        return max(0.0, ghi)

    cos_z = math.sin(math.radians(elev_deg))

    # 北半球正南倾斜平面入射角余弦 (Duffie & Beckman 精确解析式)
    lat_eff_r = math.radians(lat - tilt_deg)
    decl_r = math.radians(decl_deg)
    ha_r = math.radians(ha_deg)
    cos_theta_i = max(
        0.0,
        math.sin(lat_eff_r) * math.sin(decl_r)
        + math.cos(lat_eff_r) * math.cos(decl_r) * math.cos(ha_r),
    )

    # 直射倾角放大系数 (限制低太阳高度角奇异值)
    r_b = min(2.8, cos_theta_i / max(0.08, cos_z))

    # 大气层外水平辐照度 & 晴朗指数 Kt
    n = dt.timetuple().tm_yday
    i_ext = SOLAR_EXTRA_W * (1.0 + 0.033 * math.cos(math.radians(360.0 * n / 365.0))) * cos_z
    k_t = min(1.0, max(0.0, ghi / max(1.0, i_ext)))

    # Erbs 散射比例 f_d
    if k_t <= 0.22:
        f_d = 1.0 - 0.09 * k_t
    elif k_t <= 0.80:
        f_d = (
            0.9511
            - 0.1604 * k_t
            + 4.388 * (k_t ** 2)
            - 16.638 * (k_t ** 3)
            + 12.336 * (k_t ** 4)
        )
    else:
        f_d = 0.165

    g_b = (1.0 - f_d) * ghi
    g_d = f_d * ghi

    # Hay-Davies (1980) 各向异性指数 A_i (环日散射分量与各向同性天空散射加权)
    a_i = min(1.0, max(0.0, g_b / max(1.0, i_ext)))
    cos_beta = math.cos(math.radians(tilt_deg))
    poa = (
        g_b * r_b
        + g_d * (a_i * r_b + (1.0 - a_i) * (1.0 + cos_beta) / 2.0)
        + ghi * albedo * (1.0 - cos_beta) / 2.0
    )
    return max(0.0, poa)


def estimate_poa(
    lat: float,
    lon: float,
    dt: datetime,
    cloud_frac: float,
    tilt_deg: float = DEFAULT_TILT_DEG,
) -> float:
    """估算正南倾角光伏阵列的斜面总辐照度 POA (W/m²)"""
    ghi = estimate_ghi(lat, lon, dt, cloud_frac)
    return ghi_to_poa(ghi, lat, lon, dt, tilt_deg=tilt_deg)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

    print('=== 合肥 2026-01-15 vs 2026-07-15 正午 GHI → 28° POA 对比 (晴天云量0.1) ===')
    for m, d in [(1, 15), (4, 15), (7, 15), (10, 15)]:
        dt = datetime(2026, m, d, 12, 0)
        elev = solar_elevation(31.82, 117.23, dt)
        ghi = estimate_ghi(31.82, 117.23, dt, 0.1)
        poa = estimate_poa(31.82, 117.23, dt, 0.1, tilt_deg=28.0)
        ratio = (poa / ghi - 1.0) * 100 if ghi > 0 else 0.0
        print(f'  2026-{m:02d}-{d:02d} 12:00  高度角={elev:5.1f}°  GHI={ghi:6.1f}  POA(28°)={poa:6.1f} W/m² ({ratio:+5.1f}%)')

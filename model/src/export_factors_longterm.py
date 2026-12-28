"""
导出安徽省 16 市影响因素与中长期 (2026–2035) 多阶段演化风险数据
→ 前端 public/data/factors-longterm.json

数据与模型依据（导师技术报告 3.1/3.2.3/3.3/4.3/4.4 节）:
  1. 16 市电源结构 / 负荷结构 / 新能源已有与在建装机 (对标 cities.py 统计公报, 核电=0)
  2. 理论气象影响指标:
       · 阴雨影响系数 η_y = D_y / 365 (公式 1, 结合皖北→皖南气候梯度)
       · 高温影响系数 η_T = Σ δ_T·(D_T/365) (公式 1-19, V3 修复单调递增)
       · 光伏综合影响指标 I_PV = P_PV^N · (η_y + η_T) (公式 1-20)
       · 风电影响指标 I_W = P_W^N · η_F(v_hub) (公式 1-21)
       · 负荷温度敏感系数 S_T (报告图 4.4.15 原值)
  3. 典型月度气候基线 & 2016–2025 极端天气事件频次 (融合 data_archive/weather_daily 归档)
  4. 2026–2035 三路径电源演化闭环 ALARP 风险评估:
       · baseline    基准规划路径
       · high_re     高比例新能源路径
       · coordinated 源网荷储协同路径
     每个 (路径, 城市, 年份) 分别通过夏季高温 / 冬季寒潮 / 春季风光大发 3 个典型设计日
     执行 V3 24h 闭环调度与 ALARP 双维风险评估。

用法: python model/src/export_factors_longterm.py
"""
import csv
import json
import math
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'src'))

from config.cities import CITIES
from models.irradiance_model import estimate_poa
from models.load_model import (
    CITY_TEMP_SENSITIVITY,
    calc_climate_load_multiplier,
    calc_load_calibrated,
)
from models.pv_model import (
    calc_gao_wen_coefficient,
    calc_pv_impact_index,
    calc_pv_output_v2,
    calc_pv_weather_factor,
    calc_yin_yu_coefficient,
)
from models.supply_balance import (
    CO2_FACTOR_T_PER_MWH,
    evaluate_alarp_day_risk,
)
from models.thermal_model import dispatch_thermal_storage_24h
from models.wind_model import (
    V_CUT_IN_LOW_WIND,
    V_RATED_LOW_WIND,
    calc_wind_impact_index,
    calc_wind_power_calibrated,
    correct_wind_height,
)

REPO_ROOT = ROOT.parent
OUT_FILE = REPO_ROOT / 'public' / 'data' / 'factors-longterm.json'
ARCHIVE_DAILY_DIR = REPO_ROOT / 'data_archive' / 'weather_daily'

# ========== 安徽省 16 市实证水电/抽蓄装机 (MW, 核电全部为 0) ==========
CITY_HYDRO_MW = {
    '六安市': 1850.0, '宣城市': 1350.0, '安庆市': 950.0, '池州市': 420.0,
    '黄山市': 380.0, '滁州市': 180.0, '合肥市': 120.0, '蚌埠市': 110.0,
    '芜湖市': 100.0, '铜陵市': 90.0, '阜阳市': 80.0, '淮南市': 70.0,
    '马鞍山市': 60.0, '宿州市': 60.0, '亳州市': 50.0, '淮北市': 40.0,
}

# ========== 16 市负荷产业结构占比 (工业, 居民, 商业, 农业; 和为 1.0) ==========
CITY_LOAD_RATIOS = {
    '合肥市':   (0.46, 0.25, 0.25, 0.04),
    '芜湖市':   (0.60, 0.19, 0.17, 0.04),
    '马鞍山市': (0.68, 0.16, 0.13, 0.03),
    '滁州市':   (0.58, 0.20, 0.14, 0.08),
    '阜阳市':   (0.36, 0.37, 0.16, 0.11),
    '宿州市':   (0.39, 0.34, 0.15, 0.12),
    '亳州市':   (0.35, 0.36, 0.17, 0.12),
    '蚌埠市':   (0.50, 0.25, 0.18, 0.07),
    '淮南市':   (0.63, 0.21, 0.12, 0.04),
    '淮北市':   (0.64, 0.20, 0.12, 0.04),
    '安庆市':   (0.47, 0.27, 0.18, 0.08),
    '六安市':   (0.40, 0.32, 0.17, 0.11),
    '宣城市':   (0.54, 0.22, 0.17, 0.07),
    '铜陵市':   (0.67, 0.17, 0.13, 0.03),
    '池州市':   (0.52, 0.24, 0.17, 0.07),
    '黄山市':   (0.28, 0.29, 0.36, 0.07),
}

# ========== 2024–2025 安徽省 16 市新能源已有/在建规划容量 (MW) ==========
# 10 市有公开官方披露数值; 其余 6 市按省级风光总额 ~65,100 MW 守恒校准。
CITY_RENEWABLE_CAPACITY = {
    # ── 10 个官方披露地市 ──
    '滁州市': {'existing': 8170, 'underConstruction': 1850, 'sourceTag': '官方披露', 'sourceNote': '2025年底可再生能源累计 817万kW（官方披露）'},
    '合肥市': {'existing': 7491, 'underConstruction': 1620, 'sourceTag': '官方披露', 'sourceNote': '2025年底新能源装机 749.14万kW（官方披露）'},
    '阜阳市': {'existing': 6871, 'underConstruction': 1780, 'sourceTag': '官方披露', 'sourceNote': '2025.08 非水可再生 687.08万kW（官方披露）'},
    '宿州市': {'existing': 5700, 'underConstruction': 1680, 'sourceTag': '官方披露', 'sourceNote': '2025年底可再生能源目标 570万kW（市发改委）'},
    '亳州市': {'existing': 4888, 'underConstruction': 1450, 'sourceTag': '官方披露', 'sourceNote': '2024年底可再生能源 488.8万kW（市计划报告）'},
    '芜湖市': {'existing': 4313, 'underConstruction':  600, 'sourceTag': '官方披露', 'sourceNote': '2024年底 431.3万kW · 2025计划新增 60万kW'},
    '蚌埠市': {'existing': 4014, 'underConstruction': 1120, 'sourceTag': '官方披露', 'sourceNote': '市发改委累计可再生 401.37万kW（风电超106万kW）'},
    '六安市': {'existing': 3950, 'underConstruction':  980, 'sourceTag': '官方披露', 'sourceNote': '2024.11 并网光伏 327.13万kW（含风电/抽蓄口径）'},
    '淮北市': {'existing': 1972, 'underConstruction':  620, 'sourceTag': '官方披露', 'sourceNote': '2024年底新能源装机 197.2万kW（官方披露）'},
    '铜陵市': {'existing': 1680, 'underConstruction':  700, 'sourceTag': '官方披露', 'sourceNote': '2025年底 168万kW · 十五五规划新增 70万kW'},
    # ── 6 个省级总额守恒校准地市 (16市合计 65,099 MW ≈ 2025.10 全省风光 6,510万kW) ──
    '淮南市': {'existing': 3920, 'underConstruction': 1150, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（含沉陷区光伏）'},
    '安庆市': {'existing': 3680, 'underConstruction':  920, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（含分布式光伏）'},
    '宣城市': {'existing': 2950, 'underConstruction':  760, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（含茶光互补）'},
    '马鞍山市': {'existing': 2280, 'underConstruction': 540, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（含屋顶光伏）'},
    '池州市': {'existing': 1980, 'underConstruction':  480, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（含渔光互补）'},
    '黄山市': {'existing': 1240, 'underConstruction':  320, 'sourceTag': '公报校准', 'sourceNote': '按省级风光总额 6510万kW 守恒校准（生态分布式）'},
}

# ========== 气候区划参数 (皖北 / 江淮 / 皖南, 对应报告图 4.4.7 & 4.4.10) ==========
CITY_RAIN_DAYS = {
    '淮北市': 86, '亳州市': 89, '宿州市': 92, '蚌埠市': 98, '阜阳市': 102,
    '淮南市': 104, '滁州市': 109, '合肥市': 114, '六安市': 121, '马鞍山市': 120,
    '芜湖市': 124, '铜陵市': 129, '安庆市': 134, '宣城市': 137, '池州市': 142,
    '黄山市': 158,
}

CITY_MEAN_WIND_10M = {
    '宿州市': 3.3, '滁州市': 3.2, '阜阳市': 3.1, '亳州市': 3.1, '蚌埠市': 3.0,
    '淮北市': 2.9, '淮南市': 2.8, '合肥市': 2.7, '六安市': 2.9, '芜湖市': 2.5,
    '马鞍山市': 2.5, '安庆市': 2.7, '宣城市': 2.4, '铜陵市': 2.4, '池州市': 2.5,
    '黄山市': 2.2,
}


def now_bj() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def score_to_level(score: float) -> str:
    if score >= 80:
        return 'critical'
    if score >= 60:
        return 'high'
    if score >= 40:
        return 'medium'
    if score >= 20:
        return 'moderate'
    return 'low'


def region_of(lat: float) -> str:
    if lat >= 32.8:
        return 'north'
    if lat >= 31.2:
        return 'central'
    return 'south'


def build_temp_days(reg: str) -> dict[int, int]:
    """区域全年 >25°C 高温分布天数 (供公式 1-19 计算 η_T)"""
    if reg == 'north':
        return {28: 34, 31: 28, 34: 22, 36: 16, 38: 10, 40: 4}
    if reg == 'central':
        return {28: 36, 31: 30, 34: 24, 36: 18, 38: 12, 40: 5}
    return {28: 38, 31: 28, 34: 19, 36: 12, 38: 6, 40: 2}


def build_monthly_climatology(city_name: str, reg: str) -> dict:
    """安徽分区域典型月度气候基线 (含江淮梅雨 6-7 月降水峰)"""
    if reg == 'north':
        temps = [1.2, 3.8, 9.6, 16.0, 21.6, 26.2, 28.0, 27.1, 22.6, 16.8, 9.8, 3.4]
        precs = [22, 28, 42, 54, 72, 118, 196, 138, 76, 48, 36, 20]
    elif reg == 'central':
        temps = [2.8, 5.2, 10.4, 16.7, 22.1, 25.8, 28.8, 28.1, 23.6, 17.8, 11.2, 5.0]
        precs = [38, 52, 74, 88, 102, 168, 218, 132, 82, 56, 52, 30]
    else:
        temps = [4.0, 6.2, 11.0, 17.0, 22.0, 25.2, 28.4, 27.8, 23.4, 17.8, 11.8, 6.0]
        precs = [58, 78, 116, 142, 168, 246, 208, 144, 96, 68, 62, 42]

    records = []
    for i in range(12):
        avg = temps[i]
        records.append({
            'date': f'{i + 1:02d}月',
            'avgTemp': round(avg, 1),
            'maxTemp': round(avg + 4.8, 1),
            'minTemp': round(avg - 4.4, 1),
            'precipitation': precs[i],
        })
    return {'city': city_name, 'records': records}


def load_archived_extremes() -> dict[tuple[str, int, str], int]:
    """从 data_archive/weather_daily/*.csv 读取已归档极端天气计数 (如存在)"""
    counts: dict[tuple[str, int, str], int] = {}
    if not ARCHIVE_DAILY_DIR.is_dir():
        return counts
    for csv_path in sorted(ARCHIVE_DAILY_DIR.glob('*.csv')):
        try:
            with csv_path.open('r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    city = row.get('city', '').strip()
                    date_str = row.get('date', '').strip()
                    if not city or len(date_str) < 4:
                        continue
                    yr = int(date_str[:4])
                    if not (2016 <= yr <= 2025):
                        continue
                    try:
                        t_max = float(row.get('temp_max', 20) or 20)
                        t_min = float(row.get('temp_min', 10) or 10)
                        precip = float(row.get('precip', 0) or 0)
                        wind = float(row.get('wind_speed', 0) or 0)
                    except ValueError:
                        continue
                    if t_max >= 35.0:
                        counts[(city, yr, '高温')] = counts.get((city, yr, '高温'), 0) + 1
                    if t_min <= -4.0:
                        counts[(city, yr, '寒潮')] = counts.get((city, yr, '寒潮'), 0) + 1
                    if precip >= 50.0:
                        counts[(city, yr, '暴雨')] = counts.get((city, yr, '暴雨'), 0) + 1
                    if wind >= 62.0:
                        counts[(city, yr, '台风')] = counts.get((city, yr, '台风'), 0) + 1
        except OSError:
            continue
    return counts


def build_extreme_weather_history(
    city_name: str,
    reg: str,
    archived: dict[tuple[str, int, str], int],
) -> list[dict]:
    """构建 2016–2025 安徽分区域极端天气频次序列 (反映真实典型气候年)"""
    # 典型极端年修正 (如 2020 超强梅雨、2022/2024 极端高温、2018/2024 强寒潮、2019 利奇马)
    rain_peak = {2016: 2, 2020: 4, 2024: 2}
    heat_peak = {2017: 2, 2022: 5, 2024: 4, 2025: 3}
    cold_peak = {2016: 1, 2018: 2, 2021: 2, 2024: 2}
    typhoon_peak = {2018: 1, 2019: 2, 2021: 1, 2024: 1}
    snow_peak = {2018: 3, 2024: 2}
    drought_peak = {2019: 2, 2022: 4}

    base = {
        'north':   {'暴雨': 2, '高温': 4, '寒潮': 3, '台风': 0, '暴雪': 2, '干旱': 2},
        'central': {'暴雨': 3, '高温': 5, '寒潮': 2, '台风': 1, '暴雪': 1, '干旱': 1},
        'south':   {'暴雨': 5, '高温': 3, '寒潮': 1, '台风': 1, '暴雪': 1, '干旱': 1},
    }[reg]

    # 城市内微弱确定性扰动 (0 或 1), 避免同一气候区完全重合
    jitter_bit = sum(ord(ch) for ch in city_name) % 2
    types = ['暴雨', '高温', '寒潮', '台风', '暴雪', '干旱']
    result = []

    for yr in range(2016, 2026):
        yr_trend = 1 if yr >= 2022 else 0
        for t in types:
            cnt = base[t]
            if t == '暴雨':
                cnt += rain_peak.get(yr, 0) + (jitter_bit if yr % 2 == 0 else 0)
            elif t == '高温':
                cnt += heat_peak.get(yr, 0) + yr_trend + (jitter_bit if yr % 3 == 0 else 0)
            elif t == '寒潮':
                cnt += cold_peak.get(yr, 0) + (1 if reg == 'north' and yr % 2 == 1 else 0)
            elif t == '台风':
                cnt += typhoon_peak.get(yr, 0) if reg != 'north' else (1 if yr == 2019 else 0)
            elif t == '暴雪':
                cnt += snow_peak.get(yr, 0)
            elif t == '干旱':
                cnt += drought_peak.get(yr, 0)

            arch_val = archived.get((city_name, yr, t), 0)
            cnt = max(cnt, arch_val)
            sev = round(min(9.5, 1.5 + cnt * 0.65 + (0.6 if yr in (2020, 2022, 2024) else 0.0)), 1)
            result.append({'type': t, 'city': city_name, 'year': yr, 'count': int(cnt), 'severity': sev})
    return result


def build_factors_data() -> list[dict]:
    archived = load_archived_extremes()
    max_pv = max(c['pv_capacity'] for c in CITIES)
    max_wind = max(c['wind_capacity'] for c in CITIES)

    # 第一遍算原始理论指标用于 0.18~0.96 归一化
    raw_rows = []
    for c in CITIES:
        name = c['name']
        reg = region_of(c['lat'])
        pv = c['pv_capacity']
        wind = c['wind_capacity']
        thermal = c['thermal_capacity']
        storage = c['storage_capacity']
        tie = c['tie_line_mw']
        base_load = c['p_l0']

        d_y = CITY_RAIN_DAYS[name]
        eta_y = calc_yin_yu_coefficient(d_y)
        eta_t = calc_gao_wen_coefficient(build_temp_days(reg))
        p_pv_n = pv / max_pv
        i_pv = calc_pv_impact_index(p_pv_n, eta_y, eta_t)

        v_10_mean = CITY_MEAN_WIND_10M[name]
        v_hub_mean = correct_wind_height(v_10_mean)
        p_w_n = wind / max_wind
        i_w = calc_wind_impact_index(
            p_w_n, v_hub_mean, v_cut_in=V_CUT_IN_LOW_WIND, v_rated=V_RATED_LOW_WIND
        )

        temp_sens = CITY_TEMP_SENSITIVITY.get(name, 4.531)
        summer_mult = calc_climate_load_multiplier(38.0, humidity=65.0, wind_speed=1.5, city_name=name)

        hydro = CITY_HYDRO_MW[name]
        total_gen = thermal + hydro + wind + pv
        re_share = (pv + wind) / max(1.0, total_gen)
        tie_dep = max(0.0, tie) / (base_load * 1.45)
        reserve_pressure = 1.0 - min(1.0, (thermal * 0.90 + storage * 2.0) / (base_load * 1.65))

        raw_rows.append({
            'city': c, 'reg': reg, 'hydro': hydro, 'total_gen': total_gen,
            'd_y': d_y, 'eta_y': eta_y, 'eta_t': eta_t, 'i_pv': i_pv,
            'v_hub_mean': v_hub_mean, 'i_w': i_w,
            'temp_sens': temp_sens, 'summer_mult': summer_mult,
            're_share': re_share, 'tie_dep': tie_dep, 'reserve_pressure': reserve_pressure,
        })

    def norm(vals: list[float], x: float) -> float:
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-9:
            return 0.55
        return round(0.18 + 0.78 * (x - lo) / (hi - lo), 2)

    ipv_vals = [r['i_pv'] for r in raw_rows]
    iw_vals = [r['i_w'] for r in raw_rows]
    ts_vals = [r['temp_sens'] for r in raw_rows]
    re_vals = [r['re_share'] for r in raw_rows]
    tie_vals = [r['tie_dep'] for r in raw_rows]
    res_vals = [r['reserve_pressure'] for r in raw_rows]

    out = []
    for r in raw_rows:
        c = r['city']
        name = c['name']
        pv = c['pv_capacity']
        wind = c['wind_capacity']
        thermal = c['thermal_capacity']
        hydro = r['hydro']
        base_load = c['p_l0']

        ind_r, res_r, com_r, agri_r = CITY_LOAD_RATIOS[name]
        tot_load = round(base_load)
        ind = round(tot_load * ind_r)
        res = round(tot_load * res_r)
        com = round(tot_load * com_r)
        agri = tot_load - ind - res - com

        cap_info = CITY_RENEWABLE_CAPACITY[name]
        existing = cap_info['existing']
        under_const = cap_info['underConstruction']

        w_pv = norm(ipv_vals, r['i_pv'])
        w_w = norm(iw_vals, r['i_w'])
        w_t = norm(ts_vals, r['temp_sens'])
        w_re = norm(re_vals, r['re_share'])
        w_tie = norm(tie_vals, r['tie_dep'])
        w_res = norm(res_vals, r['reserve_pressure'])

        factors = [
            {'factor': '光伏气象影响', 'weight': w_pv, 'description': f"I_PV={r['i_pv']:.3f}", 'trend': 'up'},
            {'factor': '风电出力影响', 'weight': w_w, 'description': f"I_W={r['i_w']:.3f}", 'trend': 'stable'},
            {'factor': '负荷温敏压力', 'weight': w_t, 'description': f"S_T={r['temp_sens']:.3f}", 'trend': 'up'},
            {'factor': '绿电渗透波动', 'weight': w_re, 'description': f"占比{r['re_share']*100:.1f}%", 'trend': 'up'},
            {'factor': '受端外电依赖', 'weight': w_tie, 'description': f"联络线{c['tie_line_mw']:+.0f}MW", 'trend': 'stable'},
            {'factor': '调节备用压力', 'weight': w_res, 'description': f"火储比{(thermal+c['storage_capacity'])/base_load:.2f}", 'trend': 'down'},
        ]

        # 综合影响因子评分 (0~100)
        factor_score = round(
            (0.18 * w_pv + 0.12 * w_w + 0.22 * w_t + 0.16 * w_re + 0.16 * w_tie + 0.16 * w_res) * 100.0,
            1,
        )

        out.append({
            'city': name,
            'zone': c['zone'],
            'factorScore': factor_score,
            'factorLevel': score_to_level(factor_score),
            'powerStructure': {
                'city': name,
                'thermal': round(thermal),
                'hydro': round(hydro),
                'wind': round(wind),
                'solar': round(pv),
                'nuclear': 0,
                'total': round(thermal + hydro + wind + pv),
            },
            'loadStructure': {
                'city': name,
                'industrial': ind,
                'residential': res,
                'commercial': com,
                'agricultural': agri,
                'total': tot_load,
            },
            'newEnergyCapacity': {
                'city': name,
                'existing': existing,
                'underConstruction': under_const,
                'sourceTag': cap_info['sourceTag'],
                'sourceNote': cap_info['sourceNote'],
            },
            'indices': {
                'dY': r['d_y'],
                'etaY': round(r['eta_y'], 4),
                'etaT': round(r['eta_t'], 4),
                'iPv': round(r['i_pv'], 4),
                'iW': round(r['i_w'], 4),
                'tempSensitivity': round(r['temp_sens'], 3),
                'summerLoadMultiplier': round(r['summer_mult'], 3),
            },
            'factorAnalysis': factors,
            'weatherHistory': build_monthly_climatology(name, r['reg']),
            'extremeWeather': build_extreme_weather_history(name, r['reg'], archived),
        })
    return out


# ========== 2026–2035 三路径电源演化与 ALARP 闭环风险评估 ==========
PATHWAYS = {
    'baseline': {
        'id': 'baseline',
        'label': '基准规划路径',
        'shortDesc': '按现行规划同步扩建电源、电网与常规储能',
        'load_g_start': 0.042, 'load_g_end': 0.030,
        'pv_g_start': 0.105, 'pv_g_end': 0.065,
        'wind_g_start': 0.090, 'wind_g_end': 0.055,
        'firm_g_start': 0.032, 'firm_g_end': 0.020,
        'storage_g': 0.16,
        'tie_g': 0.048,
        'min_tech_start': 0.45, 'min_tech_end': 0.39,
        'ramp_start': 0.30, 'ramp_end': 0.35,
        'avail_start': 0.90, 'avail_end': 0.91,
        'dr_start': 0.01, 'dr_end': 0.04,
    },
    'high_re': {
        'id': 'high_re',
        'label': '高比例新能源路径',
        'shortDesc': '风光高速渗透且煤电退坡，消纳与晚峰双承压',
        'load_g_start': 0.042, 'load_g_end': 0.030,
        'pv_g_start': 0.155, 'pv_g_end': 0.105,
        'wind_g_start': 0.130, 'wind_g_end': 0.085,
        'firm_g_start': 0.005, 'firm_g_end': -0.025,
        'storage_g': 0.14,
        'tie_g': 0.035,
        'min_tech_start': 0.45, 'min_tech_end': 0.42,
        'ramp_start': 0.30, 'ramp_end': 0.32,
        'avail_start': 0.90, 'avail_end': 0.90,
        'dr_start': 0.0, 'dr_end': 0.02,
    },
    'coordinated': {
        'id': 'coordinated',
        'label': '源网荷储协同路径',
        'shortDesc': '高比例绿电叠加火电深调、共享储能与柔性削峰',
        'load_g_start': 0.042, 'load_g_end': 0.030,
        'pv_g_start': 0.155, 'pv_g_end': 0.105,
        'wind_g_start': 0.130, 'wind_g_end': 0.085,
        'firm_g_start': 0.028, 'firm_g_end': 0.015,
        'storage_g': 0.25,
        'tie_g': 0.072,
        'min_tech_start': 0.45, 'min_tech_end': 0.28,
        'ramp_start': 0.30, 'ramp_end': 0.45,
        'avail_start': 0.90, 'avail_end': 0.95,
        'dr_start': 0.03, 'dr_end': 0.14,
    },
}


def lerp(a: float, b: float, frac: float) -> float:
    return a + (b - a) * frac


def simulate_design_day(
    city: dict,
    pv_cap: float,
    wind_cap: float,
    thermal_cap: float,
    storage_cap: float,
    tie_mw: float,
    base_load: float,
    month: int,
    day: int,
    temp_max: float,
    wind_10m: float,
    cloud_pct: float,
    humidity: float,
    precip_mm: float,
    min_tech: float,
    ramp: float,
    avail: float,
    dr_ratio: float,
) -> tuple[dict, list[dict]]:
    lat, lon = city['lat'], city['lon']
    lat_off = lat - 31.82
    is_w = month <= 2 or month == 12
    is_s = 6 <= month <= 9
    lt_max = temp_max + (-0.65 * lat_off if is_w else (0.45 if is_s and lat < 32.2 else -0.15 * max(0.0, lat_off)))
    lwb = wind_10m * (1.0 + (0.04 if is_w else 0.02) * lat_off)

    solars, winds, loads = [], [], []
    for h in range(24):
        temp = lt_max - 4.0 + 4.0 * math.cos((h - 15) * math.pi / 12.0)
        ww = max(0.2, lwb)
        poa = estimate_poa(lat, lon, datetime(2026, month, day, h), cloud_pct / 100.0)
        pv = calc_pv_output_v2(pv_cap, poa, temp) * calc_pv_weather_factor(precip_mm, temp)
        wp = calc_wind_power_calibrated(wind_cap, ww, temp, precip_mm)
        raw_ld = calc_load_calibrated(base_load, temp, ww, h, humidity, city['name'])
        is_peak = (11 <= h <= 14) or (18 <= h <= 22)
        ld = raw_ld * (1.0 - dr_ratio) if is_peak and dr_ratio > 0 else raw_ld
        solars.append(pv)
        winds.append(wp)
        loads.append(ld)

    res = dispatch_thermal_storage_24h(
        loads, solars, winds,
        thermal_capacity=thermal_cap,
        availability=avail,
        min_tech_ratio=min_tech,
        ramp_ratio=ramp,
        tie_line_mw=tie_mw,
        storage_power_mw=storage_cap,
    )
    risk = evaluate_alarp_day_risk(res)
    return risk, res


def build_longterm_pathway(cfg: dict) -> dict:
    records = []
    prov_by_year: dict[str, dict] = {}

    # 预先演化各市逐年装机与负荷
    states = {
        c['name']: {
            'pv': c['pv_capacity'],
            'wind': c['wind_capacity'],
            'thermal': c['thermal_capacity'],
            'storage': c['storage_capacity'],
            'tie': c['tie_line_mw'],
            'load': c['p_l0'],
        }
        for c in CITIES
    }

    for yi, year in enumerate(range(2026, 2036)):
        frac = yi / 9.0
        if yi > 0:
            lg = lerp(cfg['load_g_start'], cfg['load_g_end'], frac)
            pg = lerp(cfg['pv_g_start'], cfg['pv_g_end'], frac)
            wg = lerp(cfg['wind_g_start'], cfg['wind_g_end'], frac)
            fg = lerp(cfg['firm_g_start'], cfg['firm_g_end'], frac)
            for st in states.values():
                st['load'] *= (1.0 + lg)
                st['pv'] *= (1.0 + pg)
                st['wind'] *= (1.0 + wg)
                st['thermal'] *= (1.0 + fg)
                st['storage'] *= (1.0 + cfg['storage_g'])
                # 受端通道增容, 外送基地仅小幅调整保持能源基地特性
                if st['tie'] > 0:
                    st['tie'] *= (1.0 + cfg['tie_g'])
                else:
                    st['tie'] *= (1.0 + cfg['tie_g'] * 0.25)

        min_tech = lerp(cfg['min_tech_start'], cfg['min_tech_end'], frac)
        ramp = lerp(cfg['ramp_start'], cfg['ramp_end'], frac)
        avail = lerp(cfg['avail_start'], cfg['avail_end'], frac)
        dr = lerp(cfg['dr_start'], cfg['dr_end'], frac)
        # 典型气象年 (TMY) 常态规划设计日: 避免基年 2026 全省饱和, 清晰展现 2026–2035 演化分化
        summer_tmax = 32.0 + 0.16 * yi

        year_scores = []
        high_cnt = 0
        year_co2_wan_t = 0.0
        year_re_pcts = []

        for c in CITIES:
            st = states[c['name']]
            r_sum, d_sum = simulate_design_day(
                c, st['pv'], st['wind'], st['thermal'], st['storage'], st['tie'], st['load'],
                month=8, day=10, temp_max=summer_tmax, wind_10m=2.2, cloud_pct=22,
                humidity=64, precip_mm=0.0, min_tech=min_tech, ramp=ramp, avail=avail, dr_ratio=dr,
            )
            r_win, _ = simulate_design_day(
                c, st['pv'], st['wind'], st['thermal'], st['storage'], st['tie'], st['load'],
                month=1, day=20, temp_max=0.0, wind_10m=3.2, cloud_pct=78,
                humidity=76, precip_mm=1.0, min_tech=min_tech, ramp=ramp, avail=avail, dr_ratio=dr,
            )
            r_spr, _ = simulate_design_day(
                c, st['pv'], st['wind'], st['thermal'], st['storage'], st['tie'], st['load'],
                month=4, day=15, temp_max=20.0, wind_10m=3.3, cloud_pct=28,
                humidity=52, precip_mm=0.0, min_tech=min_tech, ramp=ramp, avail=avail, dr_ratio=0.0,
            )

            supply_score = max(r_sum['supply_risk_score'], r_win['supply_risk_score'])
            curtail_score = r_spr['curtail_risk_score']
            cri = round(min(98.0, max(3.0, supply_score, curtail_score)), 1)
            dominant = (
                'supply' if supply_score >= curtail_score and supply_score >= 20
                else ('curtailment' if curtail_score >= 20 else 'safe')
            )

            # 夏季高峰时刻净缺口 (>0 表示缺口, <0 表示余电富裕)
            peak_shed = max(x['shedding_mw'] for x in d_sum)
            min_gap = min(x['gap'] for x in d_sum)
            gap_mw = round(peak_shed if peak_shed > 1.0 else min_gap)

            # 估算年度绿电渗透率与减排量 (利用小时 PV 1180h, Wind 2050h, 扣除春季弃电折减)
            gross_re_mwh = st['pv'] * 1180.0 + st['wind'] * 2050.0
            curt_frac_est = min(0.35, r_spr['curt_ratio'] * 0.55)
            absorbed_re_mwh = gross_re_mwh * (1.0 - curt_frac_est)
            annual_load_mwh = st['load'] * 8760.0
            re_pct = round(min(95.0, absorbed_re_mwh / max(1.0, annual_load_mwh) * 100.0), 1)
            co2_wan_t = round(absorbed_re_mwh * CO2_FACTOR_T_PER_MWH / 10000.0, 1)

            # 置信度随预测年限递减 (2026 ~93% → 2035 ~76%)
            city_jitter = ((sum(ord(ch) for ch in c['name']) % 5) - 2) * 0.6
            confidence = round(max(70.0, min(96.0, 93.0 - yi * 1.9 + city_jitter)), 1)

            records.append({
                'city': c['name'],
                'forecastYear': year,
                'riskLevel': score_to_level(cri),
                'riskScore': cri,
                'supplyRiskScore': round(supply_score, 1),
                'curtailRiskScore': round(curtail_score, 1),
                'dominantRisk': dominant,
                'supplyDemandGap': int(gap_mw),
                'rePenetrationPct': re_pct,
                'annualCo2AvoidedWanT': co2_wan_t,
                'confidence': confidence,
            })
            year_scores.append(cri)
            if cri >= 60.0:
                high_cnt += 1
            year_co2_wan_t += co2_wan_t
            year_re_pcts.append(re_pct)

        prov_by_year[str(year)] = {
            'avgRiskScore': round(sum(year_scores) / len(year_scores), 1),
            'highRiskCount': high_cnt,
            'totalCo2AvoidedWanT': round(year_co2_wan_t, 1),
            'avgRePenetrationPct': round(sum(year_re_pcts) / len(year_re_pcts), 1),
        }

    return {
        'id': cfg['id'],
        'label': cfg['label'],
        'shortDesc': cfg['shortDesc'],
        'records': records,
        'provinceByYear': prov_by_year,
    }


def main():
    print('正在生成安徽省 16 市影响因素与 2026–2035 中长期演化数据...')
    factors = build_factors_data()
    long_term = {pid: build_longterm_pathway(cfg) for pid, cfg in PATHWAYS.items()}

    payload = {
        'generatedAt': now_bj().strftime('%Y-%m-%dT%H:%M:%S+08:00'),
        'modelVersion': 'V3-EVOLUTION',
        'factors': factors,
        'longTerm': long_term,
    }

    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'已写入: {OUT_FILE} ({OUT_FILE.stat().st_size / 1024:.1f} KB)')

    print('\n=== 2026–2035 三路径演化对比 (全省平均 CRI / 高风险市 / 绿电渗透% / 年减排 万吨CO₂) ===')
    for pid in ('baseline', 'high_re', 'coordinated'):
        pw = long_term[pid]
        print(f"\n[{pw['label']}]")
        for yr in ('2026', '2030', '2035'):
            p = pw['provinceByYear'][yr]
            print(
                f"  {yr}: CRI={p['avgRiskScore']:5.1f}  高风险={p['highRiskCount']:2d}市  "
                f"渗透率={p['avgRePenetrationPct']:4.1f}%  减碳={p['totalCo2AvoidedWanT']:6.1f}万吨"
            )

    print('\n=== 理论影响指标示例 (Top 5 I_PV) ===')
    for f in sorted(factors, key=lambda x: x['indices']['iPv'], reverse=True)[:5]:
        idx = f['indices']
        print(
            f"  {f['city']}: I_PV={idx['iPv']:.4f} (η_y={idx['etaY']:.3f}, η_T={idx['etaT']:.4f}), "
            f"I_W={idx['iW']:.4f}, S_T={idx['tempSensitivity']:.3f}, 核电={f['powerStructure']['nuclear']}"
        )


if __name__ == '__main__':
    main()

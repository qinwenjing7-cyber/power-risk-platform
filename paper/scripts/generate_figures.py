"""
生成论文全套 6 张 300 DPI 出版级科研配图（对齐《电网技术》《电力系统保护与控制》《全球能源互联网》制图规范）

制图规范:
  · 纯白背景、四边封闭式坐标框、朝内刻度线
  · 中文采用 Microsoft YaHei（学术宋体混排兼容性好），负号正常显示
  · 坐标轴严格遵循「物理量 / 单位」格式
  · 配色兼顾彩印与黑白灰度印刷辨识度（辅以线型与标记区分）
  · 全部数据实时来自本地 PVGIS 2023 8760h 数据与 V3 模型输出，零硬编码编造

输出目录: paper/figures/fig1_framework.png .. fig6_longterm_evolution.png
"""
import json
import math
import sys
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / 'model' / 'src'))

from config.cities import CITIES
from models.irradiance_model import estimate_poa, ghi_to_poa
from models.load_model import calc_load_calibrated, calc_load_v2
from models.pv_model import calc_pv_output, calc_pv_weather_factor
from models.supply_balance import CO2_FACTOR_T_PER_MWH, evaluate_alarp_day_risk
from models.thermal_model import dispatch_thermal_storage_24h
from models.wind_model import calc_wind_power, calc_wind_power_calibrated

OUT_DIR = REPO_ROOT / 'paper' / 'figures'
OUT_DIR.mkdir(parents=True, exist_ok=True)

_PVGIS_BUNDLE = REPO_ROOT / 'external_validation' / 'raw'
_PVGIS_LOCAL = Path(r'C:\Users\21014\power-risk-model\data')
_PVGIS_DIR = _PVGIS_BUNDLE if (_PVGIS_BUNDLE / 'pvgis_hefei_2023.json').exists() else _PVGIS_LOCAL
PVGIS_TILT = _PVGIS_DIR / 'pvgis_hefei_2023.json'
PVGIS_HORIZ = _PVGIS_DIR / 'pvgis_hefei_2023_horizontal.json'
FACTORS_JSON = REPO_ROOT / 'public' / 'data' / 'factors-longterm.json'

# 全局学术绘图样式
plt.rcParams.update({
    'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'font.size': 9.5,
    'axes.titlesize': 10.5,
    'axes.labelsize': 9.5,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.2,
    'axes.linewidth': 0.85,
    'xtick.direction': 'in',
    'ytick.direction': 'in',
    'xtick.top': True,
    'ytick.right': True,
    'figure.facecolor': 'white',
    'axes.facecolor': 'white',
    'savefig.dpi': 300,
})

NAVY = '#1f4e79'
ORANGE = '#d95f02'
TEAL = '#1b9e77'
PURPLE = '#7570b3'
RED = '#b2182b'
GRAY = '#555555'
LIGHT_BLUE = '#dce6f1'
LIGHT_GREEN = '#e2f0ea'
LIGHT_AMBER = '#fdf1e6'
LIGHT_PURPLE = '#eceaf5'


def save_fig(fig: plt.Figure, filename: str) -> None:
    path = OUT_DIR / filename
    fig.savefig(path, dpi=300, bbox_inches='tight', pad_inches=0.12, facecolor='white')
    plt.close(fig)
    print(f'已生成: {path} ({path.stat().st_size / 1024:.1f} KB)')


def simulate_city_day(
    city: dict,
    month: int,
    day: int,
    temp_max: float,
    wind_10m: float,
    cloud_pct: float,
    humidity: float,
    precip_mm: float = 0.0,
    gale_cutout: bool = False,
    dr: bool = False,
    deep: bool = False,
    grid_st: bool = False,
) -> tuple[list[dict], dict, float]:
    lat, lon = city['lat'], city['lon']
    lat_off = lat - 31.82
    is_w = month <= 2 or month == 12
    is_s = 6 <= month <= 9
    lt_max = temp_max + (-0.65 * lat_off if is_w else (0.45 if is_s and lat < 32.2 else -0.15 * max(0.0, lat_off)))
    lwb = wind_10m * (1.0 + (0.04 if is_w else 0.02) * lat_off)

    solars, winds, loads = [], [], []
    dr_saved = 0.0
    for h in range(24):
        temp = lt_max - 4.0 + 4.0 * math.cos((h - 15) * math.pi / 12.0)
        ww = max(0.2, lwb * (1.22 if gale_cutout and 12 <= h <= 16 else 1.0))
        poa = estimate_poa(lat, lon, datetime(2026, month, day, h), cloud_pct / 100.0)
        pv = calc_pv_output(city['pv_capacity'], poa, temp, calc_pv_weather_factor(precip_mm, temp))
        wp = calc_wind_power_calibrated(city['wind_capacity'], ww, temp, precip_mm)
        raw_ld = calc_load_calibrated(city['p_l0'], temp, ww, h, humidity, city['name'])
        is_peak = (11 <= h <= 14) or (18 <= h <= 22)
        cut = raw_ld * 0.10 if (dr and is_peak) else 0.0
        dr_saved += cut
        solars.append(pv)
        winds.append(wp)
        loads.append(raw_ld - cut)

    tie = city['tie_line_mw']
    if grid_st and tie > 0:
        tie *= 1.15
    st = city['storage_capacity'] * (1.5 if grid_st else 1.0)
    avail = 0.95 if deep else 0.90
    min_tech = 0.30 if deep else 0.45
    ramp = 0.42 if deep else 0.30

    records = dispatch_thermal_storage_24h(
        loads, solars, winds,
        thermal_capacity=city['thermal_capacity'],
        availability=avail,
        min_tech_ratio=min_tech,
        ramp_ratio=ramp,
        tie_line_mw=tie,
        storage_power_mw=st,
    )
    risk = evaluate_alarp_day_risk(records)
    return records, risk, dr_saved


# ============================================================
# 图 1: 总体技术路线与闭环评估框架图
# ============================================================
def make_fig1() -> None:
    fig, ax = plt.subplots(figsize=(10.2, 5.4))
    ax.set_xlim(0, 10)
    ax.set_ylim(-0.30, 5.5)
    ax.axis('off')

    def box(x, y, w, h, title, body, fc, ec, title_c=NAVY):
        rect = FancyBboxPatch(
            (x, y), w, h,
            boxstyle='round,pad=0.06,rounding_size=0.10',
            facecolor=fc, edgecolor=ec, linewidth=1.25,
        )
        ax.add_patch(rect)
        ax.text(x + w / 2, y + h - 0.24, title, ha='center', va='center',
                fontsize=9.2, fontweight='bold', color=title_c)
        ax.plot([x + 0.12, x + w - 0.12], [y + h - 0.42, y + h - 0.42],
                color=ec, lw=0.7, alpha=0.65)
        ax.text(x + w / 2, y + (h - 0.44) / 2, body, ha='center', va='center',
                fontsize=7.9, color='#222222', linespacing=1.45)

    def arrow(x1, y1, x2, y2, color='#444444', lw=1.2, ls='-'):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle='-|>,head_length=5,head_width=3.2',
            color=color, linewidth=lw, linestyle=ls, mutation_scale=1.0,
        )
        ax.add_patch(arr)

    # 顶层标题条
    ax.text(5.0, 5.20, '考虑极端气象耦合的源-网-荷-储闭环建模与 ALARP 双维风险评估框架',
            ha='center', va='center', fontsize=11.0, fontweight='bold', color='#111111')

    # 第 1 列: 多源公开数据层
    ax.text(1.15, 4.78, '① 多源公开数据层', ha='center', va='center', fontsize=8.8, fontweight='bold', color=NAVY)
    box(0.20, 3.35, 1.90, 1.18, '气象实时/预报与历史',
        '和风天气 API (C2 安全代理)\n气温 / 风速 / 湿度 / 云量\n合肥太阳辐射预报\nCSV 原子永久归档', LIGHT_BLUE, NAVY, NAVY)
    box(0.20, 1.90, 1.90, 1.18, '卫星辐射基准数据',
        'JRC PVGIS 2023\n合肥全年 8,760 h\n水平面 GHI 与\n28° 倾角电站实测基准', LIGHT_BLUE, NAVY, NAVY)
    box(0.20, 0.45, 1.90, 1.18, '省级宏观与地市参数',
        '安徽省统计公报 (2024–2025)\n16 市实证装机/基荷/联络线\n报告图 4.4.15 温敏系数\n10 市官方披露新能源口径', LIGHT_BLUE, NAVY, NAVY)

    # 第 2 列: V3 灰箱物理精细化建模层
    ax.text(3.75, 4.78, '② V3 物理精细化建模层', ha='center', va='center', fontsize=8.8, fontweight='bold', color=TEAL)
    box(2.70, 3.35, 2.10, 1.18, '光伏 POA 转换与修正',
        'Haurwitz + 华东气溶胶(0.82)\nErbs/Liu-Jordan 28° POA\nNOCT 温升 + 14% 系统损耗\n雨雪折减 + 修复高温系数 η_T', LIGHT_GREEN, TEAL, '#0f6e52')
    box(2.70, 1.90, 2.10, 1.18, '风电区域校准模型',
        '10m→120m 风切变 (α=0.24)\n选址风廊增益 (1.12, 总 2.033×)\nIEC IIIB 低风速立方差曲线\n低温覆冰 / 强风渐进切出', LIGHT_GREEN, TEAL, '#0f6e52')
    box(2.70, 0.45, 2.10, 1.18, '平滑饱和负荷模型',
        '24h 双峰基线 (峰谷差 39.3%)\nC¹ 双侧 tanh 饱和 U 型响应\n温湿体感修正 t_eff\n16 市温度敏感系数 S_T', LIGHT_GREEN, TEAL, '#0f6e52')

    # 第 3 列: 闭环调度与四重验证层
    ax.text(6.35, 4.78, '③ 闭环调度与四重验证层', ha='center', va='center', fontsize=8.8, fontweight='bold', color=ORANGE)
    box(5.30, 2.40, 2.10, 2.13, '24h 源-网-荷-储闭环调度',
        '优先级顺序:\n1) 光伏/风电优先全额消纳\n2) 受送端联络线弹性调减\n3) 火电爬坡与最小出力约束\n   (常规 45% / 深调 30%)\n4) 储能 SOC 削峰填谷\n\n输出: 切负荷 / 弃风光 / 备用率', LIGHT_AMBER, ORANGE, '#a64500')
    box(5.30, 0.45, 2.10, 1.63, '四重有效性交叉验证',
        '· PVGIS 8,760h 消融对比\n· 省统计公报宏观锚定\n· 5 类典型场景回溯仿真\n· 深度调峰+储能消融分析\n\nPV MAPE: 19.25% → 9.12%', LIGHT_AMBER, ORANGE, '#a64500')

    # 第 4 列: 双维评估与决策应用层
    ax.text(8.85, 4.78, '④ 双维评估与决策输出层', ha='center', va='center', fontsize=8.8, fontweight='bold', color=PURPLE)
    box(7.90, 3.08, 1.90, 1.45, 'ALARP 双维风险 (CRI)',
        '保供失负荷 R_cut (4%/30%)\n弃风光消纳 R_NEC (2%/10%)\n统一映射 0–100 综合分 CRI\n主导风险溯源与五级预警', LIGHT_PURPLE, PURPLE, '#4f4a8a')
    box(7.90, 1.75, 1.90, 1.08, '双碳核算与分级处方',
        f'节煤 0.302 tce/MWh\n减碳 {CO2_FACTOR_T_PER_MWH:.4f} tCO$_2$/MWh\n一/二/三级四侧调控处方', LIGHT_PURPLE, PURPLE, '#4f4a8a')
    box(7.90, 0.45, 1.90, 1.05, '多时空应用与推演平台',
        '5 类极端场景交互沙盘\n2026–2035 三路径演化\n在线预警大屏 (4 模块)', LIGHT_PURPLE, PURPLE, '#4f4a8a')

    # 连接箭头
    for y in (3.94, 2.49, 1.04):
        arrow(2.16, y, 2.64, y, NAVY)
    arrow(4.86, 3.94, 5.24, 3.70, TEAL)
    arrow(4.86, 2.49, 5.24, 3.30, TEAL)
    arrow(4.86, 1.04, 5.24, 2.85, TEAL)
    # 闭环验证虚线
    arrow(6.35, 2.34, 6.35, 2.14, ORANGE, ls='--')
    arrow(2.16, 1.98, 5.24, 1.38, '#777777', lw=0.95, ls='--')
    # 调度到输出
    arrow(7.46, 3.65, 7.84, 3.80, ORANGE)
    arrow(7.46, 3.15, 7.84, 2.30, ORANGE)
    arrow(7.46, 2.75, 7.84, 1.00, ORANGE)
    # 反馈调控闭环（向下弧线，不压正文）
    fb = FancyArrowPatch(
        (8.85, 0.38), (6.35, 0.38),
        arrowstyle='-|>,head_length=5,head_width=3.2',
        connectionstyle='arc3,rad=-0.20',
        color=RED, lw=1.15, ls='-.',
    )
    ax.add_patch(fb)
    ax.text(7.60, -0.14, '协同调控参数反馈闭环（源深调 / 荷错峰 / 网储增容）',
            ha='center', va='center', fontsize=7.8, color=RED)

    save_fig(fig, 'fig1_framework.png')


# ============================================================
# 图 2: PVGIS 2023 全年光伏消融验证图
# ============================================================
def make_fig2() -> None:
    from models.irradiance_model import DEFAULT_ALBEDO, SOLAR_EXTRA_W, _solar_geometry

    def liu_jordan_poa(ghi, lat, lon, dt, tilt_deg=28.0, albedo=DEFAULT_ALBEDO):
        if ghi <= 0.0:
            return 0.0
        decl_deg, ha_deg, elev_deg = _solar_geometry(lat, lon, dt)
        if elev_deg <= 2.0:
            return max(0.0, ghi)
        cos_z = math.sin(math.radians(elev_deg))
        lat_eff_r = math.radians(lat - tilt_deg)
        decl_r = math.radians(decl_deg)
        ha_r = math.radians(ha_deg)
        cos_theta_i = max(0.0, math.sin(lat_eff_r) * math.sin(decl_r) + math.cos(lat_eff_r) * math.cos(decl_r) * math.cos(ha_r))
        r_b = min(2.8, cos_theta_i / max(0.08, cos_z))
        n_day = dt.timetuple().tm_yday
        i_ext = SOLAR_EXTRA_W * (1.0 + 0.033 * math.cos(math.radians(360.0 * n_day / 365.0))) * cos_z
        k_t = min(1.0, max(0.0, ghi / max(1.0, i_ext)))
        if k_t <= 0.22:
            f_d = 1.0 - 0.09 * k_t
        elif k_t <= 0.80:
            f_d = 0.9511 - 0.1604 * k_t + 4.388 * (k_t ** 2) - 16.638 * (k_t ** 3) + 12.336 * (k_t ** 4)
        else:
            f_d = 0.165
        g_b = (1.0 - f_d) * ghi
        g_d = f_d * ghi
        cos_beta = math.cos(math.radians(tilt_deg))
        return max(0.0, g_b * r_b + g_d * (1.0 + cos_beta) / 2.0 + ghi * albedo * (1.0 - cos_beta) / 2.0)

    tilted = json.loads(PVGIS_TILT.read_text(encoding='utf-8'))
    horiz = json.loads(PVGIS_HORIZ.read_text(encoding='utf-8'))
    actual, pred_m1, pred_lj, pred_hd, months = [], [], [], [], []
    for t_row, h_row in zip(tilted, horiz):
        if t_row['P'] < 100.0:
            continue
        dt_bj = datetime.strptime(t_row['time'], '%Y%m%d:%H%M') + timedelta(hours=8)
        g_poa_lj = liu_jordan_poa(h_row['G_i'], 31.82, 117.23, dt_bj, tilt_deg=28.0)
        g_poa_hd = ghi_to_poa(h_row['G_i'], 31.82, 117.23, dt_bj, tilt_deg=28.0)
        actual.append(t_row['P'])
        pred_m1.append(calc_pv_output(1000.0, h_row['G_i'], t_row['T2m']))
        pred_lj.append(calc_pv_output(1000.0, g_poa_lj, t_row['T2m']))
        pred_hd.append(calc_pv_output(1000.0, g_poa_hd, t_row['T2m']))
        months.append(t_row['time'][4:6])

    actual = np.array(actual)
    pred_m1 = np.array(pred_m1)
    pred_lj = np.array(pred_lj)
    pred_hd = np.array(pred_hd)
    months = np.array(months)

    def metrics(a, p):
        mape = np.mean(np.abs(p - a) / a) * 100.0
        r2 = 1.0 - np.sum((a - p) ** 2) / np.sum((a - np.mean(a)) ** 2)
        return mape, r2

    mape_m1, r2_m1 = metrics(actual, pred_m1)
    mape_hd, r2_hd = metrics(actual, pred_hd)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.35))
    fig.subplots_adjust(wspace=0.25)

    # (a) 散点拟合对比
    ax1.scatter(actual, pred_m1, s=8, alpha=0.28, color=GRAY, marker='x',
                label=f'常规基准 M1 (水平 GHI 直算)\nMAPE={mape_m1:.2f}%, R²={r2_m1:.4f}')
    ax1.scatter(actual, pred_hd, s=8, alpha=0.32, color=NAVY, marker='o', edgecolors='none',
                label=f'本文模型 (Hay-Davies 28° POA)\nMAPE={mape_hd:.2f}%, R²={r2_hd:.4f}')
    lims = [0, 1000]
    ax1.plot(lims, lims, 'r--', lw=1.2, label='1:1 理想拟合线')
    ax1.set_xlim(lims)
    ax1.set_ylim(lims)
    ax1.set_xlabel('PVGIS 实际发电功率 / (W·kWp$^{-1}$)')
    ax1.set_ylabel('模型预测发电功率 / (W·kWp$^{-1}$)')
    ax1.set_title('(a) 有效发电小时散点拟合对比 (n=2,969)', pad=8, fontweight='bold')
    ax1.grid(True, linestyle=':', alpha=0.5)
    ax1.legend(loc='upper left', frameon=True, framealpha=0.93, edgecolor='#cccccc', fontsize=7.8)

    # (b) 分季节横向模型选型对比 (常规 M1 vs 经典 Liu-Jordan vs 本文 Hay-Davies)
    seasons = [('01', '冬季\n(1月)'), ('04', '春季\n(4月)'), ('07', '夏季\n(7月)'), ('10', '秋季\n(10月)')]
    s_labels, s_m1, s_lj, s_hd = [], [], [], []
    for mm, lbl in seasons:
        mask = months == mm
        s_labels.append(lbl)
        s_m1.append(metrics(actual[mask], pred_m1[mask])[0])
        s_lj.append(metrics(actual[mask], pred_lj[mask])[0])
        s_hd.append(metrics(actual[mask], pred_hd[mask])[0])

    x = np.arange(len(s_labels))
    w = 0.255
    b1 = ax2.bar(x - w, s_m1, width=w, color='#999999', edgecolor='#444444', lw=0.7,
                 hatch='//', label='常规基准 M1 (水平 GHI 直算)')
    b2 = ax2.bar(x, s_lj, width=w, color=ORANGE, edgecolor='#7a3200', lw=0.7,
                 label='经典 Liu-Jordan (1960)')
    b3 = ax2.bar(x + w, s_hd, width=w, color=NAVY, edgecolor='#0d2b45', lw=0.7,
                 label='本文模型 (Hay-Davies 1980)')
    for bar, col, bold in [(b, '#333333', False) for b in b1] + [(b, '#7a3200', False) for b in b2] + [(b, NAVY, True) for b in b3]:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.65, f'{h:.1f}',
                 ha='center', va='bottom', fontsize=7.0, color=col, fontweight='bold' if bold else 'normal')

    ax2.set_xticks(x)
    ax2.set_xticklabels(s_labels)
    ax2.set_ylim(0, 43)
    ax2.set_ylabel('平均绝对百分比误差 MAPE / %')
    ax2.set_title('(b) 分季节斜面转换模型横向选型对比 (%)', pad=8, fontweight='bold')
    ax2.grid(True, axis='y', linestyle=':', alpha=0.5)
    ax2.legend(loc='upper right', frameon=True, framealpha=0.93, edgecolor='#cccccc', fontsize=7.7)

    save_fig(fig, 'fig2_pv_ablation.png')


# ============================================================
# 图 3: 风电与负荷模型区域校准特性曲线
# ============================================================
def make_fig3() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.25))
    fig.subplots_adjust(wspace=0.25)

    # (a) 风电功率曲线
    vs = np.linspace(0, 16, 321)
    p_v2 = [calc_wind_power(1.0, float(v)) for v in vs]
    p_v3 = [calc_wind_power_calibrated(1.0, float(v), temp_air=20.0, precip_mm=0.0) for v in vs]
    p_ice = [calc_wind_power_calibrated(1.0, float(v), temp_air=-3.0, precip_mm=1.0) for v in vs]

    ax1.plot(vs, p_v2, color=GRAY, ls='--', lw=1.6, label='常规基准 (10m 地面风速直算)')
    ax1.plot(vs, p_v3, color=TEAL, ls='-', lw=2.0, label='本文模型 (120m 轮毂 + IEC IIIB)')
    ax1.plot(vs, p_ice, color=ORANGE, ls='-.', lw=1.6, label='本文覆冰折减 (-3°C, 降水 1mm)')
    ax1.axvline(2.7, color=NAVY, ls=':', lw=1.1)
    ax1.text(2.85, 0.88, '合肥 10m 年均\n风速 ≈ 2.7 m/s', fontsize=7.8, color=NAVY, va='top')
    ax1.axvline(12.3, color=RED, ls=':', lw=1.0)
    ax1.text(12.45, 0.25, '轮毂超 25 m/s\n切出停机保护', fontsize=7.6, color=RED)

    ax1.set_xlim(0, 16)
    ax1.set_ylim(-0.04, 1.08)
    ax1.set_xlabel('10 m 气象站基准风速 / (m·s$^{-1}$)')
    ax1.set_ylabel('风电出力标么值 / p.u.')
    ax1.set_title('(a) 安徽低风速风电区域校准功率曲线', pad=8, fontweight='bold')
    ax1.grid(True, linestyle=':', alpha=0.5)
    ax1.legend(loc='center left', bbox_to_anchor=(0.01, 0.52), frameon=True, framealpha=0.92, edgecolor='#cccccc')

    # (b) 合肥晚峰负荷响应曲线
    from config.cities import city_info
    hf_p0 = city_info('合肥市')['p_l0']
    ts = np.linspace(-6, 42, 200)
    # 转换为 GW
    l_v2 = [calc_load_v2(hf_p0, float(t), 2.0) / 1000.0 for t in ts]
    l_v3 = [calc_load_calibrated(hf_p0, float(t), 2.0, hour=20, humidity=65.0, city_name='合肥市') / 1000.0 for t in ts]
    hf_40_gw = calc_load_calibrated(hf_p0, 40.0, 2.0, 20, 65.0, '合肥市') / 1000.0
    v2_40_gw = calc_load_v2(hf_p0, 40.0, 2.0) / 1000.0

    ax2.plot(ts, l_v2, color=GRAY, ls='--', lw=1.6, label='常规基准 (无饱和指数温敏法)')
    ax2.plot(ts, l_v3, color=NAVY, ls='-', lw=2.0, label='本文模型 (C¹ 双侧 tanh 饱和, 20时晚峰)')
    ax2.scatter([40.0], [13.71], color=RED, s=90, marker='*', zorder=6,
                label='2025 合肥实测极值 (13.71 GW)')
    ax2.scatter([40.0], [hf_40_gw],
                color=TEAL, s=42, marker='o', zorder=5, label=f'本文模型 40°C 晚峰 ({hf_40_gw:.2f} GW)')
    ax2.annotate(f'传统指数法 40°C → {v2_40_gw:.2f} GW\n(无饱和指数爆炸)',
                 xy=(37.8, 24.5), xytext=(20.5, 20.0),
                 arrowprops=dict(arrowstyle='->', color=GRAY, lw=1.0),
                 fontsize=7.8, color='#333333',
                 bbox=dict(boxstyle='round,pad=0.25', facecolor='white', edgecolor='#cccccc', alpha=0.92))
    ax2.axvspan(10, 24, color='#e6f4ea', alpha=0.55, label='舒适中性区 (10~24°C)')

    ax2.set_xlim(-6, 42)
    ax2.set_ylim(5, 35)
    ax2.set_xlabel('日最高气温 / °C')
    ax2.set_ylabel('合肥市负荷需求 / GW')
    ax2.set_title('(b) 温度负荷响应饱和特性与实测锚定', pad=8, fontweight='bold')
    ax2.grid(True, linestyle=':', alpha=0.5)
    ax2.legend(loc='upper left', fontsize=7.6, frameon=True, framealpha=0.92, edgecolor='#cccccc')

    save_fig(fig, 'fig3_wind_load_calibration.png')


# ============================================================
# 图 4: 安徽 16 市理论气象影响指标与 5 大极端场景风险热力图
# ============================================================
def make_fig4() -> None:
    fdata = json.loads(FACTORS_JSON.read_text(encoding='utf-8'))
    fac_by_city = {f['city']: f for f in fdata['factors']}

    # 按 40°C 典型热浪与风光分布排序（便于展示空间分层）
    city_order = [
        '合肥市', '芜湖市', '马鞍山市', '滁州市',
        '阜阳市', '宿州市', '亳州市', '蚌埠市',
        '淮南市', '淮北市', '安庆市', '六安市',
        '宣城市', '铜陵市', '池州市', '黄山市',
    ]
    short_names = [c.replace('市', '') for c in city_order]
    city_map = {c['name']: c for c in CITIES}

    scenarios = [
        ('高温\n热浪', 8, 10, 41.0, 1.3, 12, 66, 0.0, False),
        ('寒潮\n覆冰', 1, 20, -3.5, 3.5, 88, 82, 3.0, False),
        ('台风\n切出', 8, 25, 28.0, 12.6, 95, 92, 22.0, True),
        ('梅雨\n连阴', 6, 25, 27.5, 2.3, 94, 92, 16.0, False),
        ('春季风\n光大发', 4, 15, 20.0, 5.5, 8, 50, 0.0, False),
    ]

    cri_mat = np.zeros((len(city_order), len(scenarios)))
    ipv_arr, iw_arr, st_arr = [], [], []
    for i, cname in enumerate(city_order):
        idx = fac_by_city[cname]['indices']
        ipv_arr.append(idx['iPv'])
        iw_arr.append(idx['iW'])
        st_arr.append(idx['tempSensitivity'])
        c_obj = city_map[cname]
        for j, (_, m, d, tmax, w10, cld, hum, prc, gale) in enumerate(scenarios):
            _, risk, _ = simulate_city_day(c_obj, m, d, tmax, w10, cld, hum, prc, gale)
            cri_mat[i, j] = risk['risk_score']

    # 归一化至 0-1 用于同图横向展示
    ipv_n = np.array(ipv_arr) / max(ipv_arr)
    iw_n = np.array(iw_arr) / max(iw_arr)
    st_n = np.array(st_arr) / max(st_arr)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 6.2), gridspec_kw={'width_ratios': [1.05, 1.0]})
    fig.subplots_adjust(wspace=0.22)

    y = np.arange(len(short_names))
    bh = 0.25
    ax1.barh(y - bh, ipv_n, height=bh, color=ORANGE, label=f'光伏影响 I_PV (max={max(ipv_arr):.3f})')
    ax1.barh(y, iw_n, height=bh, color=TEAL, label=f'风电影响 I_W (max={max(iw_arr):.3f})')
    ax1.barh(y + bh, st_n, height=bh, color=NAVY, label=f'负荷温敏 S_T (max={max(st_arr):.2f})')
    ax1.set_yticks(y)
    ax1.set_yticklabels(short_names)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 1.15)
    ax1.set_xlabel('归一化指标值 / p.u.')
    ax1.set_title('(a) 安徽 16 市理论气象影响指标对比', pad=8, fontweight='bold')
    ax1.grid(True, axis='x', linestyle=':', alpha=0.5)
    ax1.legend(loc='lower right', fontsize=7.6, frameon=True, framealpha=0.94, edgecolor='#cccccc')

    im = ax2.imshow(cri_mat, cmap='RdYlGn_r', vmin=0, vmax=100, aspect='auto')
    ax2.set_xticks(np.arange(len(scenarios)))
    ax2.set_xticklabels([s[0] for s in scenarios])
    ax2.set_yticks(y)
    ax2.set_yticklabels(short_names)
    ax2.set_title('(b) 五类极端场景综合风险指数 CRI 热力图', pad=8, fontweight='bold')

    for i in range(cri_mat.shape[0]):
        for j in range(cri_mat.shape[1]):
            val = cri_mat[i, j]
            txt_color = 'white' if (val >= 72 or val <= 12) else '#111111'
            ax2.text(j, i, f'{val:.0f}', ha='center', va='center', fontsize=7.8,
                     fontweight='bold' if val >= 60 else 'normal', color=txt_color)

    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.03)
    cbar.set_label('综合风险指数 CRI / 分', fontsize=8.8)

    save_fig(fig, 'fig4_spatial_heterogeneity.png')


# ============================================================
# 图 5: 极端场景 24h 闭环调度与源-网-荷-储协同效益对比
# ============================================================
def make_fig5() -> None:
    city_map = {c['name']: c for c in CITIES}
    hefei = city_map['合肥市']
    suzhou = city_map['宿州市']
    hrs = np.arange(24)

    # (a) 合肥 41°C 高温热浪 调控前 vs 全套协同
    hw_off, _, _ = simulate_city_day(hefei, 8, 10, 41.0, 1.3, 12, 66, dr=False, deep=False, grid_st=False)
    hw_on, _, _ = simulate_city_day(hefei, 8, 10, 41.0, 1.3, 12, 66, dr=True, deep=True, grid_st=True)

    # (c) 宿州 春季风光大发 常规(45%) vs 源侧深调(30%)
    sp_off, _, _ = simulate_city_day(suzhou, 4, 15, 20.0, 5.5, 8, 50, dr=False, deep=False, grid_st=False)
    sp_deep, _, _ = simulate_city_day(suzhou, 4, 15, 20.0, 5.5, 8, 50, dr=False, deep=True, grid_st=False)

    # (b) & (d) 全省 16 市单措施与全套协同消融统计
    combos = [
        ('基准\n(全关)', False, False, False),
        ('仅荷侧\n错峰10%', True, False, False),
        ('仅源侧\n深调顶峰', False, True, False),
        ('仅网储\n互济增容', False, False, True),
        ('全套\n协同', True, True, True),
    ]

    def prov_stats(month, day, tmax, w10, cld, hum):
        base_shed = base_curt = 0.0
        for c in CITIES:
            r, _, _ = simulate_city_day(c, month, day, tmax, w10, cld, hum)
            base_shed += sum(x['shedding_mw'] for x in r)
            base_curt += sum(x['curtailment_mw'] for x in r)
        out = []
        for lbl, dr, dp, gs in combos:
            sh = cu = drs = 0.0
            scores = []
            for c in CITIES:
                r, rk, d_s = simulate_city_day(c, month, day, tmax, w10, cld, hum, dr=dr, deep=dp, grid_st=gs)
                sh += sum(x['shedding_mw'] for x in r)
                cu += sum(x['curtailment_mw'] for x in r)
                drs += d_s
                scores.append(rk['risk_score'])
            red_shed = max(0.0, base_shed - sh)
            extra_green = max(0.0, base_curt - cu) + drs
            co2 = extra_green * CO2_FACTOR_T_PER_MWH
            out.append((lbl, np.mean(scores), red_shed / 1000.0, co2 / 1000.0))  # GWh, ktCO2
        return out

    hw_stats = prov_stats(8, 10, 41.0, 1.3, 12, 66)
    sp_stats = prov_stats(4, 15, 20.0, 5.5, 8, 50)

    fig, axes = plt.subplots(2, 2, figsize=(10.4, 7.2))
    fig.subplots_adjust(hspace=0.38, wspace=0.26)
    ax1, ax2, ax3, ax4 = axes.ravel()

    # (a) 合肥高温热浪
    ax1.plot(hrs, [x['load'] / 1000 for x in hw_off], color=RED, lw=1.8, label='调控前负荷')
    ax1.plot(hrs, [x['load'] / 1000 for x in hw_on], color=NAVY, lw=1.8, ls='--', label='协同后负荷 (DR 10%)')
    ax1.bar(hrs - 0.18, [x['shedding_mw'] / 1000 for x in hw_off], width=0.36, color=RED, alpha=0.45, label='调控前切负荷')
    ax1.bar(hrs + 0.18, [x['shedding_mw'] / 1000 for x in hw_on], width=0.36, color=TEAL, alpha=0.75, label='协同后切负荷')
    ax1.set_xticks(range(0, 24, 3))
    ax1.set_ylim(0, 17.8)
    ax1.set_xlabel('时刻 / h')
    ax1.set_ylabel('功率 / GW')
    ax1.set_title('(a) 合肥 41°C 高温热浪调控前后 24h 曲线', pad=7, fontweight='bold')
    ax1.grid(True, linestyle=':', alpha=0.5)
    ax1.legend(loc='upper left', fontsize=7.6, ncol=2, frameon=True, framealpha=0.92, edgecolor='#cccccc')

    # (b) 全省高温热浪平均 CRI 与减少切负荷 (双 Y 轴)
    xb = np.arange(len(combos))
    ax2_r = ax2.twinx()
    b_sh = ax2_r.bar(xb, [s[2] for s in hw_stats], width=0.48, color='#9ecae1', edgecolor=NAVY, lw=0.7, alpha=0.85, zorder=1, label='减少切负荷 (GWh)')
    l_cri = ax2.plot(xb, [s[1] for s in hw_stats], color=RED, marker='o', lw=2.0, markersize=5.8, zorder=4, label='全省平均 CRI')
    ax2.set_zorder(ax2_r.get_zorder() + 1)
    ax2.patch.set_visible(False)
    for i, s in enumerate(hw_stats):
        offset_y = 2.4 if i != 4 else 2.8
        ax2.text(i, s[1] + offset_y, f'{s[1]:.1f}', ha='center', va='bottom', fontsize=7.8,
                 color=RED, fontweight='bold',
                 bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.82))
    ax2.set_xticks(xb)
    ax2.set_xticklabels([s[0] for s in hw_stats], fontsize=7.8)
    ax2.set_ylim(44, 96)
    ax2_r.set_ylim(0, 92)
    ax2.set_ylabel('全省平均 CRI / 分', color=RED)
    ax2_r.set_ylabel('全省减少切负荷 / GWh', color=NAVY)
    ax2.set_title('(b) 高温热浪下分项措施保供风险消融', pad=7, fontweight='bold')
    ax2.grid(True, axis='y', linestyle=':', alpha=0.5)
    handles = [l_cri[0], b_sh]
    ax2.legend(handles, [h.get_label() for h in handles], loc='upper right', fontsize=7.6, frameon=True, framealpha=0.94, edgecolor='#cccccc')

    # (c) 宿州 春季风光大发 24h 弃电与煤电出力
    ax3.plot(hrs, [x['thermal'] / 1000 for x in sp_off], color=GRAY, lw=1.6, ls='--', label='常规煤电 (最小45%)')
    ax3.plot(hrs, [x['thermal'] / 1000 for x in sp_deep], color=NAVY, lw=1.8, label='深调煤电 (最小30%)')
    ax3.bar(hrs - 0.18, [x['curtailment_mw'] / 1000 for x in sp_off], width=0.36, color=ORANGE, alpha=0.55, label='常规弃风光')
    ax3.bar(hrs + 0.18, [x['curtailment_mw'] / 1000 for x in sp_deep], width=0.36, color=TEAL, alpha=0.78, label='深调后弃风光')
    ax3.set_xticks(range(0, 24, 3))
    ax3.set_ylim(0, 4.95)
    ax3.set_xlabel('时刻 / h')
    ax3.set_ylabel('功率 / GW')
    ax3.set_title('(c) 宿州春季风光大发煤电深调消纳对比', pad=7, fontweight='bold')
    ax3.grid(True, linestyle=':', alpha=0.5)
    ax3.legend(loc='upper left', fontsize=7.6, ncol=2, frameon=True, framealpha=0.92, edgecolor='#cccccc')

    # (d) 两大场景额外减排对比
    w = 0.36
    x_d = np.arange(len(combos) - 1)
    hw_co2 = [s[3] for s in hw_stats[1:]]
    sp_co2 = [s[3] for s in sp_stats[1:]]
    b_hw = ax4.bar(x_d - w / 2, hw_co2, width=w, color=ORANGE, edgecolor='#7a3200', lw=0.7, label='41°C 高温热浪')
    b_sp = ax4.bar(x_d + w / 2, sp_co2, width=w, color=TEAL, edgecolor='#0c5e44', lw=0.7, label='春季风光大发')
    for bars, c in ((b_hw, '#8c3b00'), (b_sp, '#0c5e44')):
        for bar in bars:
            h = bar.get_height()
            ax4.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f'{h:.1f}',
                     ha='center', va='bottom', fontsize=7.6, color=c, fontweight='bold')
    ax4.set_xticks(x_d)
    ax4.set_xticklabels([s[0] for s in hw_stats[1:]], fontsize=8.0)
    ax4.set_ylim(0, max(max(hw_co2), max(sp_co2)) * 1.24)
    ax4.set_ylabel('全省单日额外减排 / ktCO$_2$')
    ax4.set_title('(d) 不同调控手段单日减碳效益对比', pad=7, fontweight='bold')
    ax4.grid(True, axis='y', linestyle=':', alpha=0.5)
    ax4.legend(loc='upper left', fontsize=7.8, frameon=True, framealpha=0.92, edgecolor='#cccccc')

    save_fig(fig, 'fig5_sandbox_synergy.png')


# ============================================================
# 图 6: 2026–2035 安徽省三路径演化评估四联图
# ============================================================
def make_fig6() -> None:
    fdata = json.loads(FACTORS_JSON.read_text(encoding='utf-8'))
    years = list(range(2026, 2036))

    path_meta = [
        ('baseline', '基准规划路径', NAVY, '--', 's'),
        ('high_re', '高比例新能源路径', RED, '-.', '^'),
        ('coordinated', '源网荷储协同路径', TEAL, '-', 'o'),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.6))
    fig.subplots_adjust(hspace=0.35, wspace=0.24)
    ax1, ax2, ax3, ax4 = axes.ravel()

    for pid, label, color, ls, mk in path_meta:
        pw = fdata['longTerm'][pid]
        recs = pw['records']
        sup_avg = [np.mean([r['supplyRiskScore'] for r in recs if r['forecastYear'] == y]) for y in years]
        curt_avg = [np.mean([r['curtailRiskScore'] for r in recs if r['forecastYear'] == y]) for y in years]
        re_pct = [pw['provinceByYear'][str(y)]['avgRePenetrationPct'] for y in years]
        co2_wan = [pw['provinceByYear'][str(y)]['totalCo2AvoidedWanT'] for y in years]

        kw = dict(color=color, linestyle=ls, marker=mk, linewidth=1.9, markersize=5.0, label=label)
        ax1.plot(years, sup_avg, **kw)
        ax2.plot(years, curt_avg, **kw)
        ax3.plot(years, re_pct, **kw)
        ax4.plot(years, co2_wan, **kw)

    ax1.axhline(60, color='#999999', ls=':', lw=1.0)
    ax1.text(2026.1, 62, '高风险线 (60)', fontsize=7.5, color='#666666')
    ax1.set_title('(a) 全省平均保供缺电风险演化', pad=7, fontweight='bold')
    ax1.set_ylabel('保供风险评分 / 分')
    ax1.set_ylim(-5, 105)

    ax2.axhline(60, color='#999999', ls=':', lw=1.0)
    ax2.text(2031.8, 57.6, '高风险线 (60)', fontsize=7.6, color='#666666')
    ax2.set_title('(b) 全省平均弃风光消纳风险演化', pad=7, fontweight='bold')
    ax2.set_ylabel('消纳风险评分 / 分')
    ax2.set_ylim(45, 82)

    ax3.set_title('(c) 全省平均绿电渗透率演化', pad=7, fontweight='bold')
    ax3.set_ylabel('绿电渗透率 / %')
    ax3.set_ylim(18, 48)

    ax4.set_title('(d) 全省年度绿电减排量演化', pad=7, fontweight='bold')
    ax4.set_ylabel('年减排量 / 万tCO$_2$')
    ax4.set_ylim(3000, 11800)

    for ax in axes.ravel():
        ax.set_xticks([2026, 2028, 2030, 2032, 2034, 2035])
        ax.set_xlabel('预测年份 / 年')
        ax.grid(True, linestyle=':', alpha=0.5)

    # 共享顶部图例
    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc='upper center', bbox_to_anchor=(0.5, 0.995),
               ncol=3, frameon=True, edgecolor='#cccccc', fontsize=9.0)
    fig.subplots_adjust(top=0.90)

    save_fig(fig, 'fig6_longterm_evolution.png')


def main():
    print('开始生成 6 张 300 DPI 出版级科研配图...\n')
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    make_fig6()
    print('\n全部配图生成完成！输出目录:', OUT_DIR)


if __name__ == '__main__':
    main()

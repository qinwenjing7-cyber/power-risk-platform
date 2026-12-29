"""
生成图 7: 确定性优先级规则调度 vs 全局低碳 MILP 优化在 24h 与 72h 连续复合高温热浪下的对比
输出: paper/figures/fig7_milp_72h.png (300 DPI, 纯白底出版级科研配图)
注意: 独立脚本，不触碰 fig1_framework.png (HTML+SVG 超清渲染版)
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

sys.stdout.reconfigure(encoding='utf-8')

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / 'model' / 'src'))

from config.cities import CITIES, city_info
from models.milp_dispatch import dispatch_milp_optimal, simulate_72h_heatwave_series
from models.supply_balance import evaluate_alarp_day_risk
from models.thermal_model import dispatch_thermal_storage_24h

OUT_PATH = REPO_ROOT / 'paper' / 'figures' / 'fig7_milp_72h.png'

plt.rcParams.update({
    'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'font.size': 9.5,
    'axes.titlesize': 10.5,
    'axes.labelsize': 9.5,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.0,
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
RED = '#b2182b'
PURPLE = '#5a5ca8'


def main() -> None:
    hf = city_info('合肥市')
    e_max_hf = hf['storage_capacity'] * 2.0

    # --- Panel (a): 合肥 24h 41°C 高温热浪 (全套协同) SOC 与逐时切负荷 ---
    ld24, pv24, w24, _ = simulate_72h_heatwave_series(
        hf, dr=True, day_profiles=[(41.0, 1.3, 12.0, 66.0)]
    )
    tie_hf = hf['tie_line_mw'] * 1.15
    st_hf = hf['storage_capacity'] * 1.5
    e_max_hf_coord = st_hf * 2.0
    rg24 = dispatch_thermal_storage_24h(ld24, pv24, w24, hf['thermal_capacity'], 0.95, 0.30, 0.42, tie_hf, True, 0.50, st_hf)
    rm24, _ = dispatch_milp_optimal(ld24, pv24, w24, hf['thermal_capacity'], 0.95, 0.30, 0.42, tie_hf, True, 0.50, st_hf)

    # --- Panel (b): 全省 16 市典型 24h 场景切负荷 (GWh) 与平均 CRI 对比 ---
    bench_cfgs = [
        ('高温热浪\n(基准)', (2026, 8, 10), [(41.0, 1.3, 12.0, 66.0)], False, False, False),
        ('高温热浪\n(协同)', (2026, 8, 10), [(41.0, 1.3, 12.0, 66.0)], True, True, True),
        ('寒潮覆冰\n(基准)', (2026, 1, 20), [(-6.0, 3.8, 70.0, 72.0)], False, False, False),
    ]
    b_labels, b_g_shed, b_m_shed, b_g_cri, b_m_cri = [], [], [], [], []
    for lbl, dt, profs, dr, dp, gs in bench_cfgs:
        gs_mwh = ms_mwh = 0.0
        g_cris, m_cris = [], []
        for c in CITIES:
            lds, pvs, ws, _ = simulate_72h_heatwave_series(c, dr=dr, start_date=dt, day_profiles=profs)
            tie = c['tie_line_mw'] * (1.15 if gs and c['tie_line_mw'] > 0 else 1.0)
            st = c['storage_capacity'] * (1.5 if gs else 1.0)
            av, mn, rp = (0.95, 0.30, 0.42) if dp else (0.90, 0.45, 0.30)
            rg = dispatch_thermal_storage_24h(lds, pvs, ws, c['thermal_capacity'], av, mn, rp, tie, True, 0.50, st)
            rm, _ = dispatch_milp_optimal(lds, pvs, ws, c['thermal_capacity'], av, mn, rp, tie, True, 0.50, st)
            gs_mwh += sum(x['shedding_mw'] for x in rg)
            ms_mwh += sum(x['shedding_mw'] for x in rm)
            g_cris.append(evaluate_alarp_day_risk(rg)['risk_score'])
            m_cris.append(evaluate_alarp_day_risk(rm)['risk_score'])
        b_labels.append(lbl)
        b_g_shed.append(gs_mwh / 1000.0)
        b_m_shed.append(ms_mwh / 1000.0)
        b_g_cri.append(float(np.mean(g_cris)))
        b_m_cri.append(float(np.mean(m_cris)))

    # --- Panel (c): 合肥 72h 连续复合高温热浪 (协同) SOC 跨日轨迹 ---
    ld72, pv72, w72, _ = simulate_72h_heatwave_series(hf, dr=True)
    rg72_hf = dispatch_thermal_storage_24h(ld72, pv72, w72, hf['thermal_capacity'], 0.95, 0.30, 0.42, tie_hf, True, 0.50, st_hf)
    rm72_hf, _ = dispatch_milp_optimal(ld72, pv72, w72, hf['thermal_capacity'], 0.95, 0.30, 0.42, tie_hf, True, 0.50, st_hf)

    # --- Panel (d): 全省 16 市 72h 连续热浪逐日平均 CRI (基准 & 协同) ---
    def prov_72h_daily(dr, dp, gs):
        g_days = [[] for _ in range(3)]
        m_days = [[] for _ in range(3)]
        for c in CITIES:
            lds, pvs, ws, _ = simulate_72h_heatwave_series(c, dr=dr)
            tie = c['tie_line_mw'] * (1.15 if gs and c['tie_line_mw'] > 0 else 1.0)
            st = c['storage_capacity'] * (1.5 if gs else 1.0)
            av, mn, rp = (0.95, 0.30, 0.42) if dp else (0.90, 0.45, 0.30)
            rg = dispatch_thermal_storage_24h(lds, pvs, ws, c['thermal_capacity'], av, mn, rp, tie, True, 0.50, st)
            rm, _ = dispatch_milp_optimal(lds, pvs, ws, c['thermal_capacity'], av, mn, rp, tie, True, 0.50, st)
            for d in range(3):
                g_days[d].append(evaluate_alarp_day_risk(rg[d * 24:(d + 1) * 24])['risk_score'])
                m_days[d].append(evaluate_alarp_day_risk(rm[d * 24:(d + 1) * 24])['risk_score'])
        return [np.mean(x) for x in g_days], [np.mean(x) for x in m_days]

    g72_base, m72_base = prov_72h_daily(False, False, False)
    g72_coord, m72_coord = prov_72h_daily(True, True, True)

    # ==================== 绘图 ====================
    fig, axes = plt.subplots(2, 2, figsize=(10.6, 7.3))
    fig.subplots_adjust(hspace=0.38, wspace=0.28)
    ax1, ax2, ax3, ax4 = axes.ravel()

    # (a) 合肥 24h SOC + 切负荷
    hrs = np.arange(24)
    ax1.bar(hrs - 0.19, [x['shedding_mw'] / 1000.0 for x in rg24], width=0.36, color=RED, alpha=0.45, label='规则切负荷 (GW)')
    ax1.bar(hrs + 0.19, [x['shedding_mw'] / 1000.0 for x in rm24], width=0.36, color=TEAL, alpha=0.72, label='MILP切负荷 (GW)')
    ax1.set_ylabel('逐时切负荷 / GW')
    ax1.set_xlabel('时刻 / h')
    ax1.set_xticks(range(0, 24, 3))
    ax1.set_ylim(0, max(x['shedding_mw'] for x in rg24) / 1000.0 * 1.45)
    ax1.grid(True, ls=':', alpha=0.45)

    ax1r = ax1.twinx()
    ax1r.plot(hrs, [x['soc_mwh'] / e_max_hf_coord * 100 for x in rg24], color=ORANGE, ls='--', lw=1.8, marker='s', markersize=3.2, label='规则 SOC (%)')
    ax1r.plot(hrs, [x['soc_mwh'] / e_max_hf_coord * 100 for x in rm24], color=NAVY, ls='-', lw=2.0, marker='o', markersize=3.2, label='MILP SOC (%)')
    ax1r.set_ylabel('储能 SOC / %', color=NAVY)
    ax1r.tick_params(axis='y', colors=NAVY)
    ax1r.set_ylim(-5, 134)
    ax1r.set_title('(a) 合肥 41°C 热浪 24h 预充储能与切负荷对比', pad=7, fontweight='bold')
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc='upper left', ncol=2, frameon=True, framealpha=0.95, fontsize=7.4)

    # (b) 全省 16 市典型 24h 场景切负荷对比
    xb = np.arange(len(b_labels))
    w = 0.34
    bars_g = ax2.bar(xb - w / 2, b_g_shed, width=w, color=ORANGE, edgecolor='#7a3200', lw=0.7, label='规则优先级调度')
    bars_m = ax2.bar(xb + w / 2, b_m_shed, width=w, color=TEAL, edgecolor='#0c5e44', lw=0.7, label='全局低碳 MILP')
    for i, (bg, bm, cg, cm) in enumerate(zip(bars_g, bars_m, b_g_cri, b_m_cri)):
        pct = (b_m_shed[i] - b_g_shed[i]) / max(1e-6, b_g_shed[i]) * 100
        ax2.text(bg.get_x() + bg.get_width() / 2, bg.get_height() + 1.8, f'{b_g_shed[i]:.1f}', ha='center', va='bottom', fontsize=7.4, color='#7a3200')
        ax2.text(bm.get_x() + bm.get_width() / 2, bm.get_height() + 1.8, f'{b_m_shed[i]:.1f}\n({pct:.1f}%)', ha='center', va='bottom', fontsize=7.1, fontweight='bold', color='#0c5e44')
    ax2.set_xticks(xb)
    ax2.set_xticklabels(b_labels)
    ax2.set_ylabel('全省单日累计切负荷 / GWh')
    ax2.set_ylim(0, max(b_g_shed) * 1.28)
    ax2.set_title('(b) 全省 16 市典型 24h 场景失负荷对比', pad=7, fontweight='bold')
    ax2.grid(True, axis='y', ls=':', alpha=0.45)
    ax2.legend(loc='upper right', frameon=True, framealpha=0.92)

    # (c) 合肥 72h 连续热浪跨日 SOC 轨迹
    t72 = np.arange(72)
    soc_g72 = [x['soc_mwh'] / e_max_hf_coord * 100 for x in rg72_hf]
    soc_m72 = [x['soc_mwh'] / e_max_hf_coord * 100 for x in rm72_hf]
    ax3.fill_between(t72, 0, soc_m72, color=NAVY, alpha=0.10)
    ax3.plot(t72, soc_g72, color=RED, ls='--', lw=1.9, label='规则调度（Day2–3 耗竭锁零）')
    ax3.plot(t72, soc_m72, color=NAVY, ls='-', lw=2.0, label='全局 MILP（夜间低谷跨日预充）')
    for sep, d_lbl in [(24, 'Day 2 (42°C)'), (48, 'Day 3 (41.5°C)')]:
        ax3.axvline(sep, color='#888888', ls=':', lw=1.0)
        ax3.text(sep + 1.2, 108, d_lbl, fontsize=7.4, color='#555555', va='top')
    ax3.text(1.2, 108, 'Day 1 (41°C)', fontsize=7.4, color='#555555', va='top')
    ax3.set_xlim(0, 71)
    ax3.set_ylim(-4, 118)
    ax3.set_xticks(range(0, 73, 12))
    ax3.set_xlabel('连续仿真时刻 / h')
    ax3.set_ylabel('储能荷电状态 SOC / %')
    ax3.set_title('(c) 合肥 72h 连续热浪储能 SOC 跨日轨迹对比', pad=7, fontweight='bold')
    ax3.grid(True, ls=':', alpha=0.45)
    ax3.legend(loc='center right', bbox_to_anchor=(0.99, 0.72), frameon=True, framealpha=0.92, fontsize=7.4)

    # (d) 全省 16 市 72h 逐日平均 CRI 演进
    days_x = np.array([1, 2, 3])
    ax4.plot(days_x, g72_base, color=RED, ls='--', marker='s', lw=1.9, markersize=5.5, label='基准 · 规则调度')
    ax4.plot(days_x, m72_base, color=ORANGE, ls='-', marker='o', lw=1.9, markersize=5.5, label='基准 · 全局 MILP')
    ax4.plot(days_x, g72_coord, color=PURPLE, ls='--', marker='^', lw=1.9, markersize=5.5, label='协同 · 规则调度')
    ax4.plot(days_x, m72_coord, color=TEAL, ls='-', marker='D', lw=2.1, markersize=5.3, label='协同 · 全局 MILP')
    ax4.axhline(60, color='#999999', ls=':', lw=1.0)
    ax4.text(1.03, 61.5, '高风险线 (60)', fontsize=7.4, color='#666666')
    for dx, vg, vm in zip(days_x, g72_coord, m72_coord):
        y_off_g = 2.4 if dx == 1 else -4.6
        ax4.text(dx, vg + y_off_g, f'{vg:.1f}', ha='center', fontsize=7.5, color=PURPLE, fontweight='bold')
        ax4.text(dx, vm - 4.8, f'{vm:.1f}', ha='center', fontsize=7.5, fontweight='bold', color=TEAL)
    ax4.set_xticks(days_x)
    ax4.set_xticklabels(['Day 1\n(41.0°C)', 'Day 2\n(42.0°C)', 'Day 3\n(41.5°C)'])
    ax4.set_ylabel('全省 16 市平均 CRI / 分')
    ax4.set_ylim(30, 108)
    ax4.set_title('(d) 全省 72h 连续热浪逐日风险演进对比', pad=7, fontweight='bold')
    ax4.grid(True, ls=':', alpha=0.45)
    ax4.legend(loc='upper center', bbox_to_anchor=(0.50, 0.99), ncol=2, frameon=True, framealpha=0.95, fontsize=7.2)

    fig.savefig(OUT_PATH, dpi=300, bbox_inches='tight', pad_inches=0.12, facecolor='white')
    plt.close(fig)
    print(f'已生成: {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)')


if __name__ == '__main__':
    main()

"""
计及碳交易成本与深度调峰惩罚的全局混合整数线性规划 (MILP) 优化调度模型
(基于 scipy.optimize.milp / HiGHS 开源高速求解器)

与 model/src/models/thermal_model.py 中 dispatch_thermal_storage_24h (确定性优先级闭环规则)
保持完全一致的物理参数、输入与返回字典格式，支持 24h 单日与 72h 多日连续复合极端天气全局统筹求解。

核心数学结构:
  · 决策变量 (每小时 9 个, 加全局峰切负荷比标量 z_peak):
      P_th[t], P_deep[t], P_tie[t], P_ch[t], P_dis[t], u_ch[t]∈{0,1}, E[t], P_shed[t], P_curt[t], z_peak
  · 目标函数 (最小化全周期综合运行与环境惩罚成本, 元):
      火电发电成本 + 火电碳交易成本 (0.8325 tCO2/MWh × 90 元/t) + 深度调峰附加煤耗成本 (<45%)
      + 外来受电成本 + 弃风光惩罚 + 切负荷惩罚 (VOLL) + 储能充放电退化成本 + 极值削峰比惩罚 - 末时刻储能余值
  · 硬约束:
      逐时有功功率守恒 / 火电上下限与相邻爬坡率 / 深度调峰辅助下界 / 联络线弹性上下限
      / 储能充放电 0-1 互斥 / 跨时段 SOC 连续动态 (0 ≤ E[t] ≤ E_max) / 极值切负荷比例上界
"""
from datetime import datetime, timedelta
import math
import time

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import csc_matrix

from models.irradiance_model import estimate_poa
from models.load_model import calc_load_calibrated
from models.pv_model import calc_pv_output, calc_pv_weather_factor
from models.thermal_model import AVAILABILITY, MAX_RAMP_RATIO, MIN_TECH_RATIO, calc_thermal_available
from models.wind_model import calc_wind_power_calibrated


def dispatch_milp_optimal(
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
    c_th: float = 320.0,
    c_deep: float = 120.0,
    c_carbon_price: float = 90.0,
    e_coal_co2: float = 0.8325,
    c_tie: float = 380.0,
    c_curt: float = 800.0,
    c_shed: float = 8000.0,
    c_peak: float = 200000.0,
    c_deg: float = 15.0,
    c_end: float = 10.0,
) -> tuple[list[dict], dict]:
    """求解任意时域 T (典型 24h / 72h) 的全局低碳 MILP 优化调度"""
    n = min(len(loads), len(solars), len(winds))
    if n == 0:
        return [], {'status': 'empty', 'solve_time_ms': 0.0, 'total_cost_yuan': 0.0}

    t0 = time.perf_counter()

    loads_arr = [max(0.0, float(x)) for x in loads[:n]]
    pv_arr = [max(0.0, float(x)) for x in solars[:n]]
    w_arr = [max(0.0, float(x)) for x in winds[:n]]
    avg_load = sum(loads_arr) / max(1, n)

    p_max = calc_thermal_available(thermal_capacity, availability)
    p_min = p_max * min_tech_ratio
    p_conv = p_max * 0.45
    ramp_max = p_max * ramp_ratio

    has_storage = storage_power_mw > 0.0
    if has_storage and storage_energy_mwh <= 0.0:
        storage_energy_mwh = storage_power_mw * 2.0
    e_max = storage_energy_mwh if has_storage else 0.0
    p_st = storage_power_mw if has_storage else 0.0
    e_init = 0.5 * e_max

    # 联络线逐时边界 (与规则调度保持公平一致: 送端基地必须履行外送计划)
    tie_lb = []
    tie_ub = []
    for t in range(n):
        if tie_line_mw > 0.0 and flexible_tie:
            tie_lb.append(tie_line_mw * tie_min_ratio)
            tie_ub.append(tie_line_mw)
        elif tie_line_mw < 0.0 and flexible_tie:
            export_factor = min(1.05, max(0.65, 0.65 + 0.35 * (loads_arr[t] / max(1.0, avg_load))))
            val = tie_line_mw * export_factor
            tie_lb.append(val)
            tie_ub.append(val)
        else:
            tie_lb.append(tie_line_mw)
            tie_ub.append(tie_line_mw)

    # 初始火电出力基线 (与 thermal_model.py 完全一致)
    init_net = loads_arr[0] - pv_arr[0] - w_arr[0] - tie_line_mw
    init_th = min(p_max, max(p_min, init_net))

    # 变量索引布局 (共 9*n + 1 个变量)
    off_th = 0
    off_deep = n
    off_tie = 2 * n
    off_ch = 3 * n
    off_dis = 4 * n
    off_u = 5 * n
    off_e = 6 * n
    off_shed = 7 * n
    off_curt = 8 * n
    idx_z = 9 * n
    n_vars = 9 * n + 1

    # 目标系数 (元)
    c = np.zeros(n_vars, dtype=float)
    th_eff_cost = c_th + c_carbon_price * e_coal_co2
    tie_cost = c_tie if tie_line_mw > 0.0 else 0.0
    for t in range(n):
        c[off_th + t] = th_eff_cost
        c[off_deep + t] = c_deep
        c[off_tie + t] = tie_cost
        c[off_ch + t] = c_deg
        c[off_dis + t] = c_deg
        c[off_shed + t] = c_shed
        c[off_curt + t] = c_curt
    c[off_e + n - 1] = -c_end
    c[idx_z] = c_peak

    # 整数变量标志 (仅 u_ch[t] 为 0-1 二进制变量)
    integrality = np.zeros(n_vars, dtype=int)
    if has_storage:
        integrality[off_u:off_u + n] = 1

    # 变量上下界
    lb_var = np.zeros(n_vars, dtype=float)
    ub_var = np.zeros(n_vars, dtype=float)
    for t in range(n):
        lb_var[off_th + t] = p_min
        ub_var[off_th + t] = p_max
        lb_var[off_deep + t] = 0.0
        ub_var[off_deep + t] = max(0.0, p_conv - p_min) if p_min < p_conv else 0.0
        lb_var[off_tie + t] = tie_lb[t]
        ub_var[off_tie + t] = tie_ub[t]
        lb_var[off_ch + t] = 0.0
        ub_var[off_ch + t] = p_st
        lb_var[off_dis + t] = 0.0
        ub_var[off_dis + t] = p_st
        lb_var[off_u + t] = 0.0
        ub_var[off_u + t] = 1.0 if has_storage else 0.0
        lb_var[off_e + t] = 0.0
        ub_var[off_e + t] = e_max
        lb_var[off_shed + t] = 0.0
        ub_var[off_shed + t] = loads_arr[t]
        lb_var[off_curt + t] = 0.0
        ub_var[off_curt + t] = np.inf
    lb_var[idx_z] = 0.0
    ub_var[idx_z] = 1.0

    # 稀疏约束矩阵构造
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    con_lb: list[float] = []
    con_ub: list[float] = []
    r = 0

    def add_row(entries: list[tuple[int, float]], lo: float, hi: float) -> None:
        nonlocal r
        for col, val in entries:
            if val != 0.0:
                rows.append(r)
                cols.append(col)
                vals.append(val)
        con_lb.append(lo)
        con_ub.append(hi)
        r += 1

    for t in range(n):
        # 1) 逐时有功功率守恒: P_th + P_tie + P_dis - P_ch + P_shed - P_curt = Load - PV - Wind
        rhs = loads_arr[t] - pv_arr[t] - w_arr[t]
        add_row([
            (off_th + t, 1.0),
            (off_tie + t, 1.0),
            (off_dis + t, 1.0),
            (off_ch + t, -1.0),
            (off_shed + t, 1.0),
            (off_curt + t, -1.0),
        ], rhs, rhs)

        # 2) 火电深度调峰附加出力 (< 45%): P_deep + P_th >= p_conv
        if p_min < p_conv:
            add_row([(off_deep + t, 1.0), (off_th + t, 1.0)], p_conv, np.inf)

        # 3) 火电爬坡率约束 (t=0 相对 init_th, t>=1 相对 P_th[t-1])
        if t == 0:
            add_row([(off_th, 1.0)], init_th - ramp_max, init_th + ramp_max)
        else:
            add_row([(off_th + t, 1.0), (off_th + t - 1, -1.0)], -ramp_max, ramp_max)

        # 4) 储能动态与充放电 0-1 互斥
        if has_storage:
            if t == 0:
                add_row([
                    (off_e + t, 1.0),
                    (off_ch + t, -storage_eff),
                    (off_dis + t, 1.0 / storage_eff),
                ], e_init, e_init)
            else:
                add_row([
                    (off_e + t, 1.0),
                    (off_e + t - 1, -1.0),
                    (off_ch + t, -storage_eff),
                    (off_dis + t, 1.0 / storage_eff),
                ], 0.0, 0.0)
            # P_ch <= P_st * u_ch
            add_row([(off_ch + t, 1.0), (off_u + t, -p_st)], -np.inf, 0.0)
            # P_dis <= P_st * (1 - u_ch)  =>  P_dis + P_st * u_ch <= P_st
            add_row([(off_dis + t, 1.0), (off_u + t, p_st)], -np.inf, p_st)

        # 5) 极值切负荷比例上界: P_shed[t] / max(1, load[t]) - z_peak <= 0
        if loads_arr[t] > 0.0:
            add_row([(off_shed + t, 1.0 / loads_arr[t]), (idx_z, -1.0)], -np.inf, 0.0)

    A = csc_matrix((vals, (rows, cols)), shape=(r, n_vars))
    res = milp(
        c=c,
        integrality=integrality,
        bounds=Bounds(lb_var, ub_var),
        constraints=LinearConstraint(A, np.array(con_lb), np.array(con_ub)),
        options={'disp': False, 'time_limit': 10.0, 'mip_rel_gap': 1e-4},
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    if not res.success or res.x is None:
        raise RuntimeError(f'MILP 求解失败 (status={res.status}): {res.message}')

    x = res.x
    records: list[dict] = []
    thermal_co2_t = 0.0
    deep_peaking_mwh = 0.0
    shed_cost = 0.0
    curt_cost = 0.0

    for t in range(n):
        load_t = loads_arr[t]
        pv_t = pv_arr[t]
        w_t = w_arr[t]
        th_t = float(x[off_th + t])
        dp_t = max(0.0, float(x[off_deep + t]))
        tie_t = float(x[off_tie + t])
        ch_t = max(0.0, float(x[off_ch + t]))
        dis_t = max(0.0, float(x[off_dis + t]))
        soc_t = max(0.0, float(x[off_e + t]))
        shed_t = max(0.0, float(x[off_shed + t]))
        curt_t = max(0.0, float(x[off_curt + t]))
        # 清理极小浮点残差
        if ch_t < 1e-4:
            ch_t = 0.0
        if dis_t < 1e-4:
            dis_t = 0.0
        if shed_t < 1e-3:
            shed_t = 0.0
        if curt_t < 1e-3:
            curt_t = 0.0

        storage_p = dis_t - ch_t
        supply_t = pv_t + w_t + tie_t + th_t + max(0.0, storage_p) - curt_t
        gap_t = (pv_t + w_t + tie_t + th_t + storage_p) - load_t

        avail_dis = min(p_st, soc_t * storage_eff) if has_storage else 0.0
        reserve_up_mw = max(0.0, (p_max - th_t)) + avail_dis
        reserve_ratio = reserve_up_mw / load_t if load_t > 0.0 else 1.0

        thermal_co2_t += th_t * e_coal_co2
        deep_peaking_mwh += dp_t
        shed_cost += shed_t * c_shed
        curt_cost += curt_t * c_curt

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
            'shedding_mw': round(shed_t, 1),
            'curtailment_mw': round(curt_t, 1),
            'reserve_up_mw': round(reserve_up_mw, 1),
            'reserve_ratio': round(reserve_ratio, 4),
            'soc_mwh': round(soc_t, 1),
        })

    meta = {
        'status': 'optimal' if res.status == 0 else f'status_{res.status}',
        'solve_time_ms': round(elapsed_ms, 2),
        'total_cost_yuan': round(float(res.fun), 1),
        'thermal_co2_t': round(thermal_co2_t, 1),
        'deep_peaking_mwh': round(deep_peaking_mwh, 1),
        'shed_cost_yuan': round(shed_cost, 1),
        'curt_cost_yuan': round(curt_cost, 1),
        'z_peak': round(float(x[idx_z]), 5),
    }
    return records, meta


def simulate_72h_heatwave_series(
    city: dict,
    dr: bool = False,
    start_date: tuple[int, int, int] = (2026, 8, 10),
    day_profiles: list[tuple[float, float, float, float]] | None = None,
) -> tuple[list[float], list[float], list[float], float]:
    """构建连续 3 日 (72h) 复合极端高温少风天气序列 (供规则与 MILP 公平同源对比)

    day_profiles 元素为 (temp_max_c, wind_10m_ms, cloud_pct, humidity_pct)
    默认: Day1 41.0°C/1.3m/s/12%/66% -> Day2 42.0°C/1.1m/s/10%/68% -> Day3 41.5°C/1.2m/s/14%/67%
    """
    if day_profiles is None:
        day_profiles = [
            (41.0, 1.3, 12.0, 66.0),
            (42.0, 1.1, 10.0, 68.0),
            (41.5, 1.2, 14.0, 67.0),
        ]

    lat, lon = city['lat'], city['lon']
    lat_off = lat - 31.82
    base_dt = datetime(*start_date)

    loads: list[float] = []
    solars: list[float] = []
    winds: list[float] = []
    dr_saved_mwh = 0.0

    for d_idx, (t_max, w_10, cld, hum) in enumerate(day_profiles):
        cur_date = base_dt + timedelta(days=d_idx)
        is_w = cur_date.month <= 2 or cur_date.month == 12
        is_s = 6 <= cur_date.month <= 9
        lt_max = t_max + (-0.65 * lat_off if is_w else (0.45 if is_s and lat < 32.2 else -0.15 * max(0.0, lat_off)))
        lwb = w_10 * (1.0 + (0.04 if is_w else 0.02) * lat_off)

        for h in range(24):
            temp = lt_max - 4.0 + 4.0 * math.cos((h - 15) * math.pi / 12.0)
            ww = max(0.2, lwb)
            poa = estimate_poa(lat, lon, datetime(cur_date.year, cur_date.month, cur_date.day, h), cld / 100.0)
            pv = calc_pv_output(city['pv_capacity'], poa, temp, calc_pv_weather_factor(0.0, temp))
            wp = calc_wind_power_calibrated(city['wind_capacity'], ww, temp, 0.0)
            raw_ld = calc_load_calibrated(city['p_l0'], temp, ww, h, hum, city['name'])
            is_peak = (11 <= h <= 14) or (18 <= h <= 22)
            cut = raw_ld * 0.10 if (dr and is_peak) else 0.0
            dr_saved_mwh += cut
            solars.append(pv)
            winds.append(wp)
            loads.append(raw_ld - cut)

    return loads, solars, winds, dr_saved_mwh

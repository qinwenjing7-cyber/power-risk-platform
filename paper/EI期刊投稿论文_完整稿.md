# 极端气象下高比例新能源电力系统供需双维风险评估与源-网-荷-储低碳协同优化——以安徽省为例

**Dual-Dimensional Supply-Demand Risk Assessment and Low-Carbon Source-Grid-Load-Storage Optimal Coordination for High-Renewable Power Systems Under Extreme Weather: A Case Study of Anhui Province**

> **作者**：[第一作者]¹，[第二作者]¹，[通信作者]¹*
> **单位**：¹ [学校全称] [学院全称]，[省份 城市 邮编]
> **基金项目**：[项目来源与编号，如国家级/省级大学生创新创业训练计划项目；国家自然科学基金项目]
> **通信作者**：[通信作者姓名]，[职称]，研究方向为新型电力系统供需平衡、极端气象风险评估与低碳优化调度，E-mail：[投稿时填写官方邮箱]
> **中图分类号**：TM73；TM61　　**文献标志码**：A
> **推荐目标期刊**：《电网技术》 / 《电力系统保护与控制》（中文核心 · EI 收录）

---

## 摘要

**目的**：针对“双碳”转型背景下高比例新能源渗透与极端气象频发叠加引发的省级电网“保供缺电”与“弃风光消纳”并存难题，以及缺乏私有调度数据时开源模型物理失真严重、贪心规则调度跨日储能耗竭等问题，提出一种极端气象耦合的供需闭环校准建模、ALARP 双维风险评估与全局低碳协同优化方法。**方法**：首先，针对公开气象接口仅含水平辐照与 10 m 风速的局限，构建集成华东气溶胶修正（0.82）的 Hay-Davies (1980) 28° 斜面辐照转换与逆变器轻载效率折减、10 m→120 m 边界层风切变与 IEC 61400-12-1 空气密度修正曲线、基于国家发改委安徽工作日典型曲线（峰谷差 26.7%）与法定节假日系数（春节 0.75）的 C¹ 平滑饱和 tanh 温湿负荷模型，修复光伏高温影响系数符号反转缺陷，并建立计及火电最小技术出力、爬坡、弹性联络线与储能荷电状态（SOC）的 24 h 闭环调度模型；其次，基于 ALARP 准则将失负荷风险 R_cut 与弃风光风险 R_NEC 统一映射为 0~100 分综合风险指数（CRI），耦合生态环境部与国家统计局公告 2024 年第 33 号全国平均碳排放因子（0.5366 tCO₂/MWh）量化减排收益；进一步构建计及化石能源碳交易成本（0.8325 tCO₂/MWh × 90 元/tCO₂）、深度调峰附加煤耗及极值削峰比的全局混合整数线性规划（MILP）低碳优化调度模型（HiGHS 求解器），拓展至 72 h 连续复合高温热浪跨日推演；最后联合欧盟 PVGIS 2023 全年 8 760 h 卫星基准、国家电网真实并网风电场/光伏电站 15 min 实测（Nature Scientific Data 2022）、2024—2025 安徽真实创纪录高温日 ERA5 复盘与 2023 全年月度用电开展多维度独立验证。**结果**：经物理校准与 7 模型横向选型后，光伏出力预测 MAPE 由传统水平直算法（M0）的 21.97% 降至 **6.97%**（Bias = -0.31%，R² = 0.9842），全面优于各向同性 Liu-Jordan (9.12%) 与 Klucher (8.60%) 模型；典型 120 m IEC IIIB 风电与区域风廊参数校准下年等效利用小时由 84 h 修正至 2 001 h，合肥 40 °C 晚峰锚定在 13.49 GW（2025 年实测 13.71 GW）。在外部真实数据验证中，场站级功率转化与密度修正检验表明：国网 99 MW 风电场（实测轮毂风速）引入空气密度修正后剔除限电 NMAE 由 9.53% 降至 8.48%、R² 由 0.5490 升至 0.6226（r = 0.8962），50 MW 光伏电站（站内总辐照 TSI 驱动功率转化模块）NMAE 由 8.79% 降至 6.79%、R² 升至 0.7653；宏观复盘 2025 年 8 月 21 日安徽创历史新高日（官方 68.57 GW / 1 405 GWh），模型预测日峰 **69.71 GW（+1.66%）**、日用电量 **1 363.3 GWh（-2.97%）**；2023 全年 12 个月用电占比相关性达 **r = 0.9457（MAPE = 3.40%）**。安徽省 16 市实证表明：41 °C 高温热浪下全套源-网-荷-储协同可使全省平均 CRI 由 77.3 降至 49.9，单日减少切负荷 74 759 MWh、减碳 35 255 tCO₂；春季风光大发日单开煤电深度调峰可纯增纳绿电 63 804 MWh（减碳 34 237 tCO₂），并证实机械叠加午间荷侧削峰将反向加剧弃电（CRI 由 53.3 回弹至 61.2）；相比确定性优先级规则，全局 MILP（本机测试亚百毫秒级，桌面基准 24 h 34.4 ms、72 h 74.1 ms）使 24 h 与 72 h 连续热浪切负荷再降 25.0% 与 24.3%（120 697 → 91 371 MWh），彻底消除规则调度 Day 2—3 储能 SOC 锁零缺陷；2035 年“源网荷储协同路径”**情景模拟**可在保持 46.2% 高绿电渗透率与 9 509.9 万 tCO₂/年避免排放基准（潜在碳市场参考价值 76.1~95.1 亿元/年）的同时将保供风险由 89.1 压降至 6.1。**结论**：所提物理校准、ALARP 双维判据与全局低碳 MILP 框架在无私有调度数据条件下具有高可信度、跨数据源泛化洞察与毫秒级求解效率，可为高比例新能源省级电网应对极端气象保供与双碳协同转型提供定量决策依据。

**关键词**：新型电力系统；极端气象；源-网-荷-储闭环调度；ALARP 准则；双维风险评估；混合整数线性规划（MILP）；低碳协同

---

## Abstract

**Objective**: Under the dual pressures of carbon neutrality targets and intensifying extreme weather events, provincial power systems with high renewable penetration simultaneously face power-supply shortages and renewable-energy curtailment. Moreover, the unavailability of proprietary grid dispatch data commonly causes severe physical bias in open-data models, while myopic greedy dispatch rules suffer from inter-day storage depletion during multi-day disasters. To address these issues, a grey-box calibrated modeling, ALARP dual-dimensional risk assessment, and global low-carbon optimal coordination framework is proposed using Anhui Province as an empirical case. **Methods**: First, to overcome public weather data limitations (horizontal irradiance and 10 m wind speed only), an East-China-aerosol-corrected (0.82) Hay-Davies (1980) GHI-to-28° POA transposition model with low-irradiance inverter part-load efficiency, a 10 m-to-120 m wind-shear and IEC 61400-12-1 air-density-normalized IEC IIIB wind model, and a C¹-smooth saturated tanh thermo-hygrometric load model calibrated against the official Anhui workday profile (peak-valley ratio 26.7%) with statutory holiday factors (Spring Festival 0.75) are established, correcting a sign-inversion defect in the conventional PV high-temperature impact coefficient. Second, load-shedding risk (R_cut) and curtailment risk (R_NEC) derived from a 24 h closed-loop source-grid-load-storage dispatch are unified into a 0–100 Composite Risk Index (CRI) under the ALARP principle, coupled with the official 2022 national grid average emission factor (0.5366 tCO₂/MWh, Announcement No. 33 of 2024). Third, a global mixed-integer linear programming (MILP) dispatch model incorporating fossil carbon trading costs (0.8325 tCO₂/MWh × 90 CNY/tCO₂), deep-peaking coal penalties, binary storage exclusivity, and minimax peak-shedding ratios is solved via HiGHS across both 24 h and 72 h continuous compound heatwaves. Multi-source validation is conducted against full-year 8,760 h PVGIS 2023 satellite benchmarks, real State Grid wind/solar plant measurements (Nature Scientific Data 2022), ERA5-driven 2024–2025 Anhui record-heatwave backtests, and full-year 2023 provincial monthly consumption. **Results**: Through systematic model selection and calibration, PV output MAPE drops from 21.97% (conventional horizontal baseline M0) to **6.97%** (Bias = -0.31%, R² = 0.9842), strictly outperforming isotropic Liu-Jordan (9.12%) and Klucher (8.60%) models; under typical 120 m IEC IIIB turbine and wind-corridor assumptions, wind equivalent utilization hours recover from 84 h to 2,001 h; and Hefei's 40 °C peak load is anchored at 13.49 GW (versus the 2025 observed peak of 13.71 GW). In external station-level power-conversion tests, air-density correction lowers State Grid 99 MW wind-farm non-curtailed NMAE from 9.53% to 8.48% (R² from 0.5490 to 0.6226, using measured hub wind speed), while 50 MW solar-plant irradiance-to-power conversion driven by on-site TSI drops NMAE from 8.79% to 6.79% (R² = 0.7653). Backtesting Anhui's August 21, 2025 record heatwave (official 68.57 GW / 1,405 GWh) yields **69.71 GW (+1.66%)** and **1,363.3 GWh (-2.97%)**, and 2023 full-year monthly share correlation reaches **r = 0.9457 (MAPE = 3.40%)**. Across Anhui's 16 cities, full coordination under a 41 °C heatwave lowers provincial average CRI from 77.3 to 49.9, avoiding 74,759 MWh of load shedding and 35,255 tCO₂ in a single day, whereas deep coal flexibility alone during spring renewable surpluses absorbs an extra 63,804 MWh of clean electricity (34,237 tCO₂ avoided) and confirms that indiscriminate demand shedding worsens curtailment (rebounding CRI from 53.3 to 61.2). Compared with the greedy rule, global MILP (sub-100 ms/city on test machines; desktop reference 34.4 ms for 24 h coordinated and 74.1 ms for 72 h) further cuts coordinated load shedding by 25.0% (24 h) and 24.3% (72 h, from 120,697 to 91,371 MWh) by pre-charging storage overnight and eliminating Day 2–3 SOC depletion collapse. Over 2026–2035 **scenario simulations**, the coordinated pathway sustains 46.2% green penetration and 95.10 MtCO₂/yr avoided-emission baseline (7.61–9.51 billion CNY/yr reference carbon-market value) while suppressing supply-shortage risk from 89.1 to 6.1. **Conclusions**: The proposed framework achieves high physical fidelity, transparent cross-region applicability, strong weight robustness (Spearman ρ_s = 1.0000), and millisecond-level optimization efficiency without proprietary grid data.

**Keywords**: new power system; extreme weather; closed-loop source-grid-load-storage dispatch; ALARP principle; dual-dimensional risk assessment; mixed-integer linear programming (MILP); low-carbon coordination

---

## 主要符号与缩略语表（Nomenclature）

| 符号 / 缩略语 | 物理意义与单位 | 符号 / 缩略语 | 物理意义与单位 |
|---|---|---|---|
| $G_{\text{GHI}},\ G_{\text{POA}}$ | 水平面总辐照度与 28° 斜面辐照度 / (W·m⁻²) | $R_{\text{cut}},\ R_{\text{NEC}}$ | ALARP 失负荷风险与弃风光消纳风险 |
| $\tau_a,\ \beta,\ f_d,\ A_i$ | 气溶胶透过率、倾角、散射比与各向异性指数 | $\text{CRI}$ | 供需综合风险指数（0~100） |
| $v_{10},\ v_{\text{hub}},\ \alpha$ | 10 m/120 m 风速 / (m·s⁻¹) 及风切变指数 | $P_{\text{th},t},\ P_{\text{dp},t}$ | 火电总出力与低于 45% 深调分量 / MW |
| $k_{\text{site}},\ S_{T,c}$ | 场址风廊加速系数、城市温敏系数 | $u_{\text{ch},t} \in \{0,1\}$ | 储能充放电互斥 0-1 状态变量 |
| $P_{\text{atm}},\ v_{\text{eff}},\ \eta_{\text{inv}}$ | 大气气压 / hPa、密度修正风速 / (m·s⁻¹)、逆变器轻载效率 | $E_t,\ \eta_{\text{st}}$ | 储能荷电状态 / MWh、充放电单程效率 |
| $P_{L0,c},\ W_{\text{day}},\ t_{\text{eff}}$ | 城市日均基础负荷 / MW、日历效应系数、体感修正温度 / °C | $z_{\text{peak}}$ | 全周期最大小时切负荷比例变量 |
| $P_{\text{shed},t},\ P_{\text{curt},t}$ | 切负荷功率与弃风光功率 / MW | $\rho_{\text{res}}(t),\ e_{\text{CO}_2},\ \text{VOLL}$ | 系统上旋备用率、电网排放因子、失负荷社会成本 |

---

## 1 引言

### 1.1 研究背景

在“碳达峰、碳中和”目标驱动下，我国新能源装机呈现跨越式增长。据安徽省统计局《2024 年国民经济和社会发展统计公报》与安徽省能源局 2025 年公开运行统计数据[1]，截至 2024 年底，安徽省全社会发电装机达 12 404.5 万 kW，可再生能源装机 6 085.3 万 kW（占比 49.1%），历史性超越煤电成为第一大电源；截至 2025 年底，全省可再生能源装机进一步跃升至 7 549 万 kW，占比达 52.7%。作为长三角一体化重要能源基地与“皖电东送”核心枢纽，安徽内部呈现出高度典型的空间异质性：皖北（阜阳、宿州、亳州等）风电与光伏渗透率高而本地负荷偏小，两淮（淮南、淮北）集聚大规模煤电外送基地，皖江（合肥、芜湖、马鞍山等）高度集中制造与居民负荷，皖南及大别山区（六安、宣城、安庆等）则富集抽水蓄能资源。

与此同时，气候变暖导致极端高温热浪、低温寒潮覆冰、台风强风及持续梅雨阴雨等灾害性天气频发且呈现连续复合特征[2-3]。高比例风光的强气象波动性与空调/采暖负荷的气候敏感性叠加，使新型电力系统在迎峰度夏、度冬晚峰面临严峻的**保供电力电量缺口风险**，而在春秋季负荷温和、风光大发时段又面临突出的**新能源弃风弃光（消纳）风险**[4-6]。构建兼具物理准确性、优化先进性与工程可验证性的双维供需风险评估及低碳协同方法，已成为新型电力系统规划与运行领域亟待攻克的关键课题。

### 1.2 国内外研究现状与不足

围绕极端天气下电力系统供需平衡、风险评估与灵活性协同，国内外学者已开展大量富有成效的研究。在极端气象规划与电网弹性方面，文献[2]提出了保障极端高温事件下负荷可靠供应的楼宇综合能源规划方法；文献[3]针对高比例新能源长周期供需不平衡风险建立了多阶段规划模型；文献[7]从故障连锁角度评估了多灾害输电网弹性并辨识关键元件。在风险分级与 ALARP（As Low As Reasonably Practicable，合理可行至尽可能低）准则[8]应用方面，文献[9]将风电连锁脱网风险划分为三区以确定送出能力；文献[10]构建了基于 ALARP 准则的高比例新能源日前运行风险评估体系；文献[11]研究了基于风险理论的元件评估方法。在灵活性协同与低碳响应方面，文献[4-6]探讨了兼顾保供电与消纳的源-荷-储灵活性资源动态规划；文献[12-13]提出了基于碳排放流与动态电碳因子的低碳需求响应机制；文献[14]建立了灵活性供需量化与分布鲁棒优化调度模型。

然而，面向省级多地市精细化实证与开放科研工程落地，既有研究仍存在以下三方面突出不足：

1. **缺乏无私有调度数据条件下的物理可信校准与盲测框架**：多数研究默认具备电网调度中心历史实测出力与负荷数据；而在开放科研场景下，公开气象接口仅提供水平面总辐照度（GHI）与 10 m 地面站风速。若直接套用简化公式，将导致冬季光伏低估超 35%、风电年利用小时低估一个数量级、40 °C 高温负荷指数发散失真等系统性偏差。
2. **风险评估维度割裂且忽视分型调控边界**：部分模型仍以开环固定曲线模拟火电出力，导致温和天气频繁误报缺电；同时多数评价指标局限于单一失负荷维度，缺乏将“保供缺电”与“弃风光消纳”统一映射量化并辨识不同主导风险场景下需求响应适用边界的分析。
3. **局部贪心规则难以应对连续多日复合极端天气**：常规逐时优先级规则仅依据当前时刻缺口决策，面对连续 3 日（72 h）高温少风复合灾害时无法在夜间低谷预先蓄能，极易触发跨日储能荷电状态（SOC）耗竭锁零缺陷；且既有研究较少在同一模型框架下打通 24 h 极端扰动、72 h 连续推演与 2026—2035 中长期双碳演化。

### 1.3 本文主要贡献

针对上述不足，本文以安徽省 16 个地级市为实证对象，主要创新工作如下：

1. **提出面向公开气象数据的灰箱物理精细化校准与四重交叉验证框架**：集成 Erbs + Hay-Davies (1980) 各向异性 28° POA 斜面转换与华东气溶胶修正（0.82）、10 m→120 m 边界层风切变与风廊加速曲线、日内双峰 C¹ 平滑饱和 tanh 负荷模型，修复光伏高温影响系数符号反转缺陷，并以“PVGIS 8 760 h 卫星横向模型选型与逐级消融 + 省统计公报锚定 + 典型场景回溯 + 灵活性消融”确立工程可信度。
2. **建立 ALARP 保供-消纳双维统一风险指数（CRI）并揭示分型调控边界规律**：将 $R_{\text{cut}}$ 与 $R_{\text{NEC}}$ 映射为 0~100 分 CRI 指数并耦合国家最新碳排放因子（0.5366 tCO₂/MWh），通过权重扰动敏感性检验验证排序高度稳健（$\rho_s = 1.0000$）；实证揭示了弃风光主导日机械叠加荷侧削峰将反向加剧弃电的调控边界法则。
3. **构建计及碳交易与深度调峰惩罚的全局低碳 MILP 模型并完成 72 h 跨日推演**：基于 HiGHS 求解器实现单市亚百毫秒级求解（桌面测试基准 24 h 热浪/寒潮 34~45 ms、72 h 74~80 ms；Linux 容器复测约 5~15 ms，随硬件与求解器版本变化），通过夜间低谷跨日预充彻底消除规则调度 Day 2—3 储能耗竭锁零缺陷，量化极端保供期边际煤耗与失负荷间的真实权衡，并与 2026—2035 三路径长期情景模拟贯通。

本文总体技术路线如图 1 所示。

![图 1 考虑极端气象耦合的源-网-荷-储闭环建模与 ALARP 双维风险评估框架](figures/fig1_framework.png)

**图 1  考虑极端气象耦合的源-网-荷-储闭环建模与 ALARP 双维风险评估框架**
**Fig. 1 Overall framework of extreme-weather-coupled closed-loop modeling and ALARP dual-dimensional risk assessment**

---

## 2 考虑极端气象耦合的源-网-荷-储闭环物理建模

### 2.1 太阳辐照度斜面转换与极端天气修正光伏模型

针对公开气象接口仅提供水平面总辐照度（GHI）或总云量的约束，按安徽省地面及屋顶光伏电站普遍采用的最佳倾角 $\beta = 28^\circ$ 朝南布置建立“晴空—气溶胶—云量—斜面转换”四步模型。首先由东八区标准经线 $120^\circ\text{E}$ 时差方程计算时刻 $t$ 的太阳高度角 $h_s(t)$ 与天顶角 $z(t) = 90^\circ - h_s(t)$。基于 Haurwitz 晴空模型[15]与 Kasten-Czeplak 云量衰减模型[16]，引入华东湿润大气气溶胶透过率修正系数 $\tau_a = 0.82$：

$$G_{\text{GHI}}(t) = 1098 \cos z(t) \exp\!\left(-\frac{0.059}{\cos z(t)}\right) \cdot \tau_a \cdot \left(1 - 0.75 C(t)^{3.4}\right) \tag{1}$$

式中：$C(t) \in [0, 1]$ 为总云量比例。随后采用 Erbs 分段模型[17]分解散射比 $f_d$（记直射分量 $G_b = (1 - f_d) G_{\text{GHI}}$、散射分量 $G_d = f_d G_{\text{GHI}}$），经 PVGIS 2023 全年横向模型选型（详见第 4.1 节），本文择优采纳兼顾环日散射与各向同性背景散射的 **Hay-Davies (1980) 各向异性斜面转换模型**[18, 22]投影至 28° 倾角光伏方阵斜面辐照度 $G_{\text{POA}}(t)$：

$$G_{\text{POA}}(t) = G_b R_b + G_d \left[A_i R_b + (1 - A_i)\frac{1 + \cos\beta}{2}\right] + \rho_g G_{\text{GHI}}(t) \frac{1 - \cos\beta}{2} \tag{2}$$

式中：$R_b = \min\!\big(2.8,\ \max(0, \cos\theta_i) / \max(0.08, \cos z)\big)$ 为直射倾斜因子；$A_i = \min(1,\ \max(0, G_b / I_{\text{ext}}))$ 为大气透射各向异性指数（$I_{\text{ext}}$ 为大气层外水平辐照度）；$\rho_g = 0.2$ 为地面反照率。计及 NOCT 电池结温升（$T_{\text{NOCT}} = 45\,^\circ\text{C}$）、组件温度效率衰减系数 $\beta_T = -0.004\,^\circ\text{C}^{-1}$、逆变器与线损综合损耗 $L_{\text{sys}} = 14\%$ 及雨雪折减系数 $K_{\text{PV,weather}}$（低温覆雪 $T_{\text{air}} \le 0\,^\circ\text{C}$ 且降水 $\ge 2\,\text{mm/h}$ 取 0.65；暴雨 $\ge 15\,\text{mm/h}$ 取 0.90；常规取 1.00），光伏实际有功出力 $P_{\text{PV}}(t)$ 为：

$$T_{\text{cell}}(t) = T_{\text{air}}(t) + \frac{T_{\text{NOCT}} - 20}{800} G_{\text{POA}}(t) \tag{3}$$

$$\eta_{\text{PV}}(T) = \begin{cases} 1, & T \le 25\,^\circ\text{C} \\ \max\!\big(0,\ 1 + \beta_T (T - 25)\big), & T > 25\,^\circ\text{C} \end{cases} \tag{4}$$

$$P_{\text{PV}}(t) = P_{\text{STC}} \cdot \eta_{\text{PV}}\!\big(T_{\text{cell}}(t)\big) \cdot \frac{G_{\text{POA}}(t)}{G_{\text{STC}}} \cdot (1 - L_{\text{sys}}) \cdot \eta_{\text{inv}}\!\big(G_{\text{POA}}(t)\big) \cdot K_{\text{PV,weather}}(t) \tag{5}$$

式中：$\eta_{\text{inv}}(G) = 1 - 0.12\exp(-G/120)$ 为逆变器低辐照轻载效率修正项（$G > 0$ 时生效），用以抑制晨昏低光时段空载损耗引起的正偏差。

针对用于区域气象脆弱性评估的高温影响系数，早期工程实现误将剩余效率 $\eta_{\text{PV}}(T)$ 直接作损失权重导致符号反转。本文严格修正为效率损失量 $1 - \eta_{\text{PV}}(T)$，结合阴雨天数 $D_y$ 与标么装机 $P_{\text{PV}}^N$ 定义理论气象影响指标 $I_{\text{PV}}$：

$$\eta_y = \frac{D_y}{365},\quad \eta_T = \sum_{T > 25}^{T_{\max}} \big(1 - \eta_{\text{PV}}(T)\big) \frac{D_T}{365},\quad I_{\text{PV}} = P_{\text{PV}}^N (\eta_y + \eta_T) \tag{6}$$

### 2.2 面向内陆低风速区域的风电高度校准与环境折减模型

安徽属华东内陆低风速区，10 m 气象站年均风速仅约 2.5~3.3 m/s，而主流高塔架风机轮毂高度达 $H_{\text{hub}} = 120\,\text{m}$。本文引入 Hellmann 幂律风切变公式（城郊过渡带 $\alpha = 0.24$）与选址风廊加速系数 $k_{\text{site}} = 1.12$（综合加速倍率 2.033）：

$$v_{\text{hub}}(t) = v_{10}(t) \left(\frac{H_{\text{hub}}}{10}\right)^{\alpha} \cdot k_{\text{site}},\qquad v_{\text{eff}}(t) = v_{\text{hub}}(t)\left(\frac{P_{\text{atm}}}{1013.25}\cdot\frac{288.15}{T(t)+273.15}\right)^{1/3} \tag{7}$$

依据 IEC 61400-1 IIIB 类超低风速风机特性[19]与 IEC 61400-12-1 空气密度归一化方法（采用 $v_{\text{eff}}$ 参与发电功率计算，机械切出停机保护仍严格按真实轮毂风速 $v_{\text{hub}} > v_{\text{co}}$ 判定；其中 $\alpha$ 与 $k_{\text{site}}$ 提供城郊气象站 `(0.24, 1.12)` 与开阔测风塔 `(0.12, 1.00)` 两档预设），取 $v_{\text{ci}} = 2.5\,\text{m/s}$、$v_r = 10.2\,\text{m/s}$、$v_{\text{co}} = 25.0\,\text{m/s}$，叠加阵列尾流效率 $\eta_{\text{arr}} = 0.90$ 与极端环境折减 $K_{W,\text{env}} = K_{\text{ice}} \cdot K_{\text{gale}}$（湿冷覆冰 $T \le -2\,^\circ\text{C}$ 且降水 $>0.2\,\text{mm/h}$ 取 0.72；干冷 $T \le -4\,^\circ\text{C}$ 取 0.85；强风 $22 < v_{\text{hub}} \le 25\,\text{m/s}$ 区间由 1.0 线性降至 0.35）：

$$P_W(t) = \eta_{\text{arr}} K_{W,\text{env}}(t) \cdot \begin{cases} 0, & v_{\text{eff}} \le v_{\text{ci}} \ \text{或}\ v_{\text{hub}} > v_{\text{co}} \\ P_{WT} \dfrac{v_{\text{eff}}^3 - v_{\text{ci}}^3}{v_r^3 - v_{\text{ci}}^3}, & v_{\text{ci}} < v_{\text{eff}} < v_r \\ P_{WT}, & v_{\text{eff}} \ge v_r \ \text{且}\ v_{\text{hub}} \le v_{\text{co}} \end{cases} \tag{8}$$

风电理论影响指标定义为 $I_W = P_W^N \cdot \eta_F(\bar{v}_{\text{hub}})$，其中 $\eta_F(v) = \big((v - v_{\text{ci}})/(v_r - v_{\text{ci}})\big)^3$。

### 2.3 日内双峰与 C¹ 平滑饱和温湿耦合负荷模型

为消除传统无界指数负荷模型在 40 °C 以上发散失真（负荷倍率高达 4.48×）的缺陷，建立乘法分解逐时负荷模型：

$$P_L(c, t) = P_{L0, c} \cdot D_{\text{base}}(t) \cdot W_{\text{day}} \cdot K_{\text{climate}}\!\big(T(t), RH(t), v_{10}(t), c\big) \tag{9}$$

式中：$P_{L0, c}$ 为城市 $c$ 按安徽省 2022 年各地市真实用电占比守恒校准的日均基础负荷（全省合计 38.02 GW）；$D_{\text{base}}(t)$ 为基于国家发改委公开安徽工作日典型负荷曲线归一化的 24 h 双峰基线（均值 1.0000，晚峰 20 时 1.1463，午峰 13 时 1.1105，低谷 05 时 0.8406，峰谷差率 **26.7%**）；$W_{\text{day}}$ 为日历效应系数（工作日 1.00、周末 0.94、国庆长假 0.90、春节工业停工窗口 0.75）。引入温湿风体感修正温度 $t_{\text{eff}}$ 与双侧 C¹ 平滑双曲正切（tanh）饱和响应函数 $K_{\text{climate}}$（$\gamma_c = 0.5 + 0.5 S_{T,c}/S_{T,\text{ref}}$，$S_{T,\text{ref}} = 4.531$）：

$$t_{\text{eff}}(t) = \begin{cases} T(t) + 0.055 \max\!\big(0, RH(t)-55\big) - 0.15 \max\!\big(0, v_{10}(t)-2\big), & T(t) > 24\,^\circ\text{C} \\ T(t) - 0.25 \max\!\big(0, v_{10}(t)-1\big), & T(t) < 12\,^\circ\text{C} \\ T(t), & \text{其他} \end{cases} \tag{10}$$

$$K_{\text{climate}} = 1 + \begin{cases} 0.76 \gamma_c \tanh\!\left[\left(\dfrac{t_{\text{eff}} - 24}{9.8}\right)^{1.35}\right], & t_{\text{eff}} > 24\,^\circ\text{C} \\[8pt] 0.60 \gamma_c \tanh\!\left[\left(\dfrac{10 - t_{\text{eff}}}{9.8}\right)^{1.30}\right], & t_{\text{eff}} < 10\,^\circ\text{C} \\[4pt] 0, & 10\,^\circ\text{C} \le t_{\text{eff}} \le 24\,^\circ\text{C} \end{cases} \tag{11}$$

### 2.4 源-网-荷-储 24 h 闭环净负荷调峰调度模型

按“风光优先消纳 → 弹性联络线调节 → 火电爬坡与最小技术出力闭环跟踪 → 储能削峰填谷”优先级建立基准闭环调度。记火电可用上限 $P_{\text{th}}^{\max} = \alpha_{\text{avail}} P_{\text{th}}^{N}$（常规 0.90）、最小技术出力 $P_{\text{th}}^{\min} = \lambda_{\min} P_{\text{th}}^{\max}$（常规 0.45）、小时最大爬坡量 $R_{\text{th}} = r_{\text{ramp}} P_{\text{th}}^{\max}$（常规 0.30）：

$$P_{\text{tie}}(t) = \begin{cases} \min\!\Big(P_{\text{tie}}^{\lim},\ \max\!\big(0.5 P_{\text{tie}}^{\lim},\ P_L(t) - P_{\text{PV}}(t) - P_W(t) - P_{\text{th}}^{\min}\big)\Big), & P_{\text{tie}}^{\lim} > 0 \\[4pt] P_{\text{tie}}^{\lim} \cdot \mathrm{clip}\!\left(0.65 + 0.35\dfrac{P_L(t)}{\bar{P}_L},\ 0.65,\ 1.05\right), & P_{\text{tie}}^{\lim} < 0 \end{cases} \tag{12}$$

$$P_{\text{th}}(t) = \mathrm{clip}\!\Big(\mathrm{clip}\big(P_L(t) - P_{\text{PV}}(t) - P_W(t) - P_{\text{tie}}(t),\ P_{\text{th}}^{\min},\ P_{\text{th}}^{\max}\big),\ P_{\text{th}}(t-1) - R_{\text{th}},\ P_{\text{th}}(t-1) + R_{\text{th}}\Big) \tag{13}$$

记火电调节后功率余额 $B(t) = P_{\text{PV}}(t) + P_W(t) + P_{\text{tie}}(t) + P_{\text{th}}(t) - P_L(t)$，储能功率 $P_{\text{st}}^{\max}$、能量容量 $E_{\text{st}}^{\max} = 2 P_{\text{st}}^{\max}$、单程效率 $\eta_{\text{st}} = 0.92$、初始电量 $E_{\text{soc}}(0) = 0.5 E_{\text{st}}^{\max}$。当 $B(t) > 0$ 时优先充电，无法吸纳余量计入弃风光 $P_{\text{curt}}(t)$；当 $B(t) < 0$ 时优先放电，剩余缺口计入切负荷 $P_{\text{shed}}(t)$，全过程严格满足逐时功率守恒，并同步输出上旋备用率 $\rho_{\text{res}}(t)$。

---

## 3 ALARP 双维风险评估与全局低碳 MILP 优化模型

### 3.1 ALARP 双维风险指标与综合风险指数（CRI）

在基准元件失效概率 $P_r = 5.98 \times 10^{-5}$ 下[8-10]，定义单日最大失负荷风险 $R_{\text{cut}}$ 与弃风光消纳风险 $R_{\text{NEC}}$：

$$R_{\text{cut}} = P_r \cdot \max_{t \in [0,23]} \frac{P_{\text{shed}}(t)}{P_L(t)},\qquad R_{\text{NEC}} = P_r \cdot \frac{\sum_{t=0}^{23} P_{\text{curt}}(t)}{\sum_{t=0}^{23} (P_{\text{PV}}(t) + P_W(t))} \tag{14}$$

映射为连续 0~100 分保供风险分 $S_{\text{supply}}$（备用紧张 32 分 + 切负荷深度 54 分 + 持续时长 14 分）与消纳风险分 $S_{\text{curtail}}$（锚定 2%→20 分、10%→62 分），按短板合成综合风险指数 $\text{CRI} = \min(98, \max(3, S_{\text{supply}}, S_{\text{curtail}}))$：

$$S_{\text{supply}} = \min\!\left(98,\ 32 \max\!\left(0, \frac{0.15 - \rho_{\text{res}}^{\min}}{0.15}\right) + \min\!\left(54, \frac{r_{\text{cut}}^{\max}}{0.25} \times 54\right) + \min(14,\ 2.5 N_{\text{def}})\right) \tag{15}$$

$$S_{\text{curtail}} = \begin{cases} 18 \cdot (r_{\text{curt}} / 0.02), & r_{\text{curt}} < 2\% \\ 20 + 42 \cdot (r_{\text{curt}} - 0.02) / 0.08, & 2\% \le r_{\text{curt}} < 10\% \\ \min\!\big(82,\ 62 + 20 \cdot (r_{\text{curt}} - 0.10) / 0.20\big), & r_{\text{curt}} \ge 10\% \end{cases} \tag{16}$$

**表 1  ALARP 双维风险分区阈值与综合风险指数（CRI）五级预警标准**
**Table 1 ALARP dual-risk zone thresholds and five-level CRI early-warning criteria**

| ALARP 风险分区 | 失负荷风险 $R_{\text{cut}}$（减供比例） | 弃风光风险 $R_{\text{NEC}}$（弃率） | CRI 分数区间 | 预警等级与调控响应级别 |
|---|---:|---:|---:|---|
| 可忽略低风险区 | < 2.39×10⁻⁶（<4%） | < 1.20×10⁻⁶（<2%） | [0, 20) | 低风险 · 三级常规经济运行 |
| ALARP 合理调控区（下段） | [2.39×10⁻⁶, 1.79×10⁻⁵] | [1.20×10⁻⁶, 5.98×10⁻⁶] | [20, 40) | 较低风险 · 二级预防监视与优化 |
| ALARP 合理调控区（上段） | （4% ~ 30%） | （2% ~ 10%） | [40, 60) | 中等风险 · 二级源网荷储协同调控 |
| 不可接受高风险区 | > 1.79×10⁻⁵（>30%） | > 5.98×10⁻⁶（>10%） | [60, 80) | 高风险 · 一级应急保供 / 强力消纳 |
| 极端高风险区 | 持续多时段严重切负荷 | 严重大规模弃风弃光 | [80, 100] | 极高风险 · 一级应急联防联控 |

### 3.2 双碳减排核算与源-网-荷-储协同策略参数

采用全国煤电平均供电标准煤耗 $e_{\text{coal}} = 0.302\,\text{tce/MWh}$ 及生态环境部、国家统计局《关于发布 2022 年电力二氧化碳排放因子的公告》（公告 2024 年第 33 号）发布的全国电力平均二氧化碳排放因子 $e_{\text{CO}_2} = 0.5366\,\text{tCO}_2/\text{MWh}$[20] 作为**保守避免排放核算基准**（同一公告发布的化石能源电力排放因子 $0.8325\,\text{tCO}_2/\text{MWh}$ 仅作高碳替代上限参考，二者均不等同于特定省级电网实时边际排放因子），单日额外绿电增纳量 $\Delta E_{\text{curt}}$ 与零碳需求响应节电量 $\Delta E_{\text{DR}}$ 折算的节煤量 $\Delta M_{\text{coal}}$ 与避免排放量 $\Delta M_{\text{CO}_2}$ 为：

$$\Delta M_{\text{coal}} = e_{\text{coal}}(\Delta E_{\text{curt}} + \Delta E_{\text{DR}}),\qquad \Delta M_{\text{CO}_2} = e_{\text{CO}_2}(\Delta E_{\text{curt}} + \Delta E_{\text{DR}}) \tag{17}$$

工程参数化三类低碳协同控制措施：① **荷侧柔性空调与工业错峰（DR）**：午间（11—14 时）与晚峰（18—22 时）削峰 10%（零碳节能）；② **源侧煤电双向灵活性改造**：最小技术出力由 45% 深调至 30%，同步提升应急顶峰可用率（90%→95%）与爬坡速率（30%/h→42%/h）；③ **网储协同互济增容**：受端跨区通道上限扩大 15%，共享储能功率扩大 50%。

### 3.3 计及碳交易与深度调峰惩罚的全局 MILP 优化调度模型

为克服第 2.4 节逐时贪心规则缺乏跨时段预判的局限，基于开源高速求解器 HiGHS 构建面向任意时域 $T \in \{24, 72\}$ 的全局混合整数线性规划（MILP）低碳优化调度模型。目标函数最小化全周期综合运行、环境与社会失负荷总成本，并引入极值削峰比 $z_{\text{peak}}$ 避免单小时过度切负荷：

$$\min \sum_{t=0}^{T-1}\Big[(c_{\text{th}} + c_{\text{CO}_2} e_{\text{fossil}})P_{\text{th},t} + c_{\text{dp}}P_{\text{dp},t} + c_{\text{tie}}P_{\text{tie},t}^{+} + c_{\text{curt}}P_{\text{curt},t} + c_{\text{shed}}P_{\text{shed},t} + c_{\text{deg}}(P_{\text{ch},t}+P_{\text{dis},t})\Big] + c_{\text{pk}} z_{\text{peak}} - c_{\text{end}} E_{T-1} \tag{18}$$

式中：$c_{\text{th}} = 320$ 元/MWh；$c_{\text{CO}_2} = 90$ 元/tCO₂ 为碳交易参考价格，$e_{\text{fossil}} = 0.8325$ tCO₂/MWh 为公告 2024 年第 33 号化石能源发电排放因子[20]；$c_{\text{dp}} = 120$ 元/MWh 为出力低于 45% 额定可用容量时的深度调峰附加煤耗折算；$c_{\text{tie}} = 380$ 元/MWh 仅对受端购电生效；$c_{\text{curt}} = 800$ 元/MWh 与 $c_{\text{shed}} = 8000$ 元/MWh 分别为弃风光与失负荷社会惩罚成本（VOLL）；$c_{\text{deg}} = 15$ 元/MWh 为储能充放电退化折旧；$c_{\text{pk}} = 2\times 10^5$ 元为极值削峰比惩罚权重。约束条件为：

$$P_{\text{th},t} + P_{\text{tie},t} + P_{\text{dis},t} - P_{\text{ch},t} + P_{\text{shed},t} - P_{\text{curt},t} = P_{L,t} - P_{\text{PV},t} - P_{W,t} \tag{19}$$

$$P_{\text{dp},t} + P_{\text{th},t} \ge 0.45\,P_{\text{th}}^{\max},\qquad |P_{\text{th},t} - P_{\text{th},t-1}| \le r_{\text{ramp}}\,P_{\text{th}}^{\max} \tag{20}$$

$$0 \le P_{\text{ch},t} \le P_{\text{st}}^{\max} u_{\text{ch},t},\qquad 0 \le P_{\text{dis},t} \le P_{\text{st}}^{\max}(1 - u_{\text{ch},t}),\qquad u_{\text{ch},t} \in \{0, 1\} \tag{21}$$

$$E_t = E_{t-1} + \eta_{\text{st}} P_{\text{ch},t} - P_{\text{dis},t}/\eta_{\text{st}},\qquad 0 \le E_t \le E_{\text{st}}^{\max},\qquad P_{\text{shed},t}/P_{L,t} \le z_{\text{peak}} \tag{22}$$

为确保算法对比公平性，联络线受端上下限、送端基地外送计划曲线、火电初始出力基线及储能初始荷电状态（$E_0 = 0.5 E_{\text{st}}^{\max}$）均与第 2.4 节规则调度完全一致。

---

## 4 模型有效性四重交叉验证与消融实验

### 4.1 第一重：基于 PVGIS 2023 的横向模型选型与逐级消融实验

选取欧盟联合研究中心（JRC）PVGIS 卫星辐射数据库[21]合肥市 2023 年完整 8 760 h 水平面与 28° 倾角光伏电站基准数据，筛选有效发电小时（$P \ge 100\,\text{W/kWp}$，$n = 2\,969\,\text{h}$）。针对斜面辐射转换这一物理输入子模块，设置 **7 组对照方案**开展“**主流文献横向选型 + 核心模块逐级消融**”实验：① **M0**（传统水平直算：无倾角、无 NOCT）；② **M1**（水平 GHI + NOCT）；③ **M2**（Liu-Jordan 28° POA，无 NOCT）；④ **经典 Liu-Jordan (1960) 各向同性模型[18] + NOCT**；⑤ **经典 Klucher (1979) 修正模型[23] + NOCT**；⑥ **本文择优采纳的 Hay-Davies (1980) 各向异性模型[22] + NOCT**；⑦ **物理上限**（输入 PVGIS 实测斜面辐照 $G_i$ + NOCT）。结果见表 2 与图 2。

**表 2  PVGIS 2023 全年合肥光伏子模块横向模型选型与逐级消融实验（$n = 2\,969$）**
**Table 2 Model selection and stepwise ablation of PV transposition sub-models against full-year PVGIS 2023 data in Hefei ($n = 2,969$)**

| 模型方案 | 样本数 $n$ | MAPE / % | RMSE / (W·kWp⁻¹) | Bias / % | $R^2$ | 1 月 MAPE / % | 4 月 / 7 月 MAPE / % | 10 月 MAPE / % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M0（传统水平直算，无 NOCT） | 2 969 | 21.97 | 109.3 | -5.23 | 0.7113 | 35.17 | 10.38 / 26.98 | 14.73 |
| M1（水平 GHI + NOCT） | 2 969 | 19.25 | 106.4 | -10.84 | 0.7263 | 35.51 | 8.79 / 17.18 | 17.96 |
| M2（Liu-Jordan 28° POA，无 NOCT） | 2 969 | 12.28 | 50.8 | +4.03 | 0.9376 | 12.58 | 10.12 / 20.06 | 4.67 |
| 经典 Liu-Jordan (1960)[18] + NOCT | 2 969 | 9.12 | 37.6 | -2.41 | 0.9659 | 14.04 | 5.46 / 11.12 | 5.39 |
| 经典 Klucher (1979)[23] + NOCT | 2 969 | 8.60 | 29.7 | +1.81 | 0.9787 | 9.07 | 7.62 / 13.39 | 3.15 |
| Hay-Davies (1980)[22] + NOCT（无轻载修正） | 2 969 | 7.26 | 25.8 | +0.03 | 0.9839 | 8.99 | 5.57 / 10.82 | 3.03 |
| **本文择优：Hay-Davies + NOCT + 轻载效率** | 2 969 | **6.97** | **25.5** | **-0.31** | **0.9842** | **9.50** | **4.93 / 9.93** | **2.82** |
| 物理上限（输入真实斜面 $G_i$ + 轻载效率） | 2 969 | 4.50 | 13.8 | +2.08 | 0.9954 | 1.99 | 4.41 / 6.29 | 4.95 |

![图 2 PVGIS 2023 全年光伏模型横向选型与验证图](figures/fig2_pv_ablation.png)

**图 2  PVGIS 2023 全年光伏出力模型横向选型与分季节验证结果**
**Fig. 2 Model selection and seasonal validation of PV output models against full-year PVGIS 2023 data**

由表 2 与图 2 可见：① **逐级消融证实三项物理修正均不可或缺**：相对 M0（21.97%），仅加入 NOCT 结温修正（M1）将夏季 7 月误差由 26.98% 降至 17.18%；仅加入 28° POA 倾角转换（M2）将冬季 1 月误差由 35.17% 骤降至 12.58%、$R^2$ 升至 0.9376；在 Hay-Davies 基础上进一步叠加逆变器轻载效率曲线后，MAPE 再降至 **6.97%**（$R^2 = 0.9842$）；② **主流文献横向选型结果一致指向各向异性 Hay-Davies 模型**：其在全部全局指标上全面优于传统水平法（M0/M1，MAPE 分别降 **68.3%** / **63.8%**）、各向同性 Liu-Jordan (1960)（降 **23.6%**）与 Klucher (1979)（降 **19.0%**），且距物理上限（4.50%）仅差 2.47 个百分点。修复后的高温影响系数（持续 30 天）满足 30 °C（0.00164）< 35 °C（0.00329）< 40 °C（0.00493）的严格单调性检验。

### 4.2 第二重：与文献常规简化方法及省统计公报的横向锚定

**表 3  本文精细化灰箱物理模型与文献常规简化基准方法及实测极值对照表**
**Table 3 Comparison of the proposed calibrated grey-box model against conventional simplified literature baselines and official benchmarks**

| 核心宏观校验指标 | 官方 / 实测基准 | 文献常规简化基准法（对照方法） | **本文灰箱物理校准模型** | 偏差诊断与改进机理 |
|---|---:|---:|---:|---|
| 风电年等效利用小时（典型风廊参数校准值） | **2 130 ~ 2 180 h** | 84 h（10 m 地面风速直算法） | **2 001 h（-7.2%）** | 120 m IIIB 机型假设 + 风廊增益 + 密度修正 |
| 光伏年利用小时（真实 GHI→POA） | **1 150 ~ 1 180 h**（并网） | 1 171 h（水平辐照直算法） | **1 301 h**（并网折算 **1 197 h**） | Hay-Davies 倾角转换 + 轻载效率 |
| 光伏年利用小时（云量兜底估算） | **1 150 ~ 1 286 h** | 1 653 h（无气溶胶晴空模型） | **1 371 h** | 气溶胶透过率 0.82 修正虚高 |
| 负荷日内峰谷差率 | **26.7%**（发改委安徽典型曲线） | ~0.5%（恒定日基线法） | **26.7%** | 对齐发改委公开安徽工作日基线 |
| 合肥 40 °C 夏季最大负荷 | **13.71 GW**（2025 实测） | 29.43 GW（传统无饱和指数法） | **13.49 GW（-1.6%）** | C¹ 双侧 tanh 饱和曲线（20 时） |
| 温和天气供需误报缺电占比 | 0% | 99.1%（传统开环火电曲线法） | **0%**（全 16 市校验通过） | 24 h 闭环火电 + 联络线调节 |

![图 3 风电与负荷模型区域校准特性曲线](figures/fig3_wind_load_calibration.png)

**图 3  风电与负荷模型区域校准特性曲线与实测极值锚定**
**Fig. 3 Regional calibration curves of wind power and load models anchored to observed benchmarks**

### 4.3 第三重与第四重：典型场景回溯与灵活性消融检验

五类典型气象日回溯仿真表明：春秋温和日切负荷率 0.0%（CRI = 24.8，轻微弃风光 2.9%）；40 °C 热浪准确触发保供极高风险（切负荷率 22.7%、CRI = 95.1）；-5 °C 寒潮触发保供高风险（切负荷率 13.4%、CRI = 75.0）；梅雨连阴日低风险均衡（CRI = 3.0）；皖北晴风日准确触发弃风光高风险（弃率 68.5%、CRI = 82.0）。在皖北春季晴风日开展灵活性梯度消融：相比“常规火电 55% 最小出力 + 无储能”（弃率 76.3%、弃电 78 733 MWh），实施“30% 深调 + 900 MW 储能”后弃率降至 56.5%，单日多消纳绿电 **20 418 MWh**、额外减碳 **10 956 tCO₂**。

### 4.4 外部真实并网场站功率转化与历史极端事件验证

为检验各物理子模块在真实并网环境与历史极端事件下的适用边界，引入三套外部公开数据源开展分层验证（如表 4 所示）：① **国家电网真实并网风电场（99 MW）与光伏电站（50 MW）**连续 2 年 15 min 实测记录（*Nature Scientific Data*, 2022[24]）；② **ERA5 真实 16 市逐小时气象驱动的 2024—2025 年安徽历史创纪录高温日复盘**（官方极值与公告出处已归档于 `official_benchmarks.json`）；③ **2023 年安徽省官方全年月度用电量序列**（3 214 亿 kWh）。需明确区分三类验证边界：**安徽工作日 24 h 曲线与 2022 年 16 市用电占比已被用于参数标定，不作为盲测指标**；**PVGIS 2023（8 760 h）承担“GHI → 28° POA 斜面转换”全链路验证**；而国网 99 MW 风电（实测轮毂风速）与 50 MW 光伏（站内总辐照 `TSI`）属于**场站级功率转化与空气密度修正模块验证**（因该脱敏竞赛数据集未披露光伏组件倾角、方位角与辐射传感面元数据，50 MW 试验仅检验辐照—温升—逆变器轻载功率转化，不作为 GHI→POA 斜面转换依据）。

**表 4  外部真实并网场站（功率转化模块）与历史极端事件（宏观负荷）分层验证汇总**
**Table 4 Stratified validation on real-world power plants (power-conversion module) and historical extreme events (macro load)**

| 外部验证基准 | 样本与输入口径 | 对照基准结果 | **本文校准模型结果** | 验证范围与物理洞察 |
|---|---|---:|---:|---|
| 国网 99 MW 风电场（实测轮毂风） | 2 年 15 min，剔除 0.36% 疑似限电 | 无密度修正：NMAE 9.53% / R² 0.5490 | **加密度修正：NMAE 8.48% / R² 0.6226**（r = 0.8962） | 场站级功率曲线验证；高原低气压（888.4 hPa）致空气密度仅为海平面 89.7%，修正后 Bias 由 +6.57% 降至 +4.19% |
| 国网 99 MW 风电场（跨区切变警示） | 误将安徽城市站 2.033× 套用高原测风塔 | 实测 `v_hub/v_10m` = 1.133× | NMAE 40.26% / R² -2.89 | 证实风切变指数须按测点地形分区域配置，不可跨地形直接套用 |
| 国网 50 MW 光伏电站（站内 TSI） | 2 年白天 15 min（n = 34 411） | 无温升 M0：NMAE 8.79% / R² 0.6616 | **NOCT+轻载：NMAE 6.79% / R² 0.7653**（中位 APE 7.51%） | 场站级辐照→功率转化验证（不含 GHI→POA 转换）；因脱敏未公开传感面倾角，不作斜面转换结论 |
| **2025-08-21 安徽创历史新高日** | ERA5 16 市实测气象（官方 68.57 GW） | 传统指数法：108.85 GW（+58.74%） | **69.71 GW（误差 +1.66%）** | 宏观负荷复盘（出处归档于 `official_benchmarks.json`）；常规无协同下识别 9/16 市承压 |
| **2025-08-21 全省日用电量** | 官方 1 405 GWh（14.05 亿 kWh） | 传统指数法：1 755.2 GWh（+24.93%） | **1 363.3 GWh（误差 -2.97%）** | 替换为 26.7% 真实工作日曲线后日总电量误差显著收敛 |
| **2024-08-05 安徽高温极值日** | 由 2025 峰值与同比 +7.92% 折算 63.54 GW | 传统指数法：105.98 GW（+66.79%） | **64.90 GW（误差 +2.14%）** | 跨年份热浪稳健性良好（注：63.54 GW 为同比增速折算值） |
| 2023 全年 12 个月用电占比 | 官方 3 214 亿 kWh（含春节） | 传统指数法：r = 0.8244 / MAPE 5.31% | **r = 0.9457 / MAPE 3.40%**（3—12 月 r = 0.9671） | 纳入春节工业停工系数（0.75）后全年季节拟合显著提升 |

此外，2025 年 8 月合肥市实测最高负荷 13.71 GW，本文喂入 ERA5 25 km 网格气象得 12.65 GW（-7.72%），偏低主因是再分析网格平滑掉了约 1.5~2.0 °C 的特大城市热岛峰值温差。

---

## 5 安徽省 16 市多时空实证、算法对比与敏感性分析

### 5.1 安徽省 16 市空间异质性与理论气象影响指标

综合安徽省统计公报、各市发改委 2024—2025 年公开披露信息及安徽省区域电网负荷温度敏感实测拟合系数，构建安徽省 16 市实证基础参数表（表 5）。16 市日均基荷按 2022 年安徽省各地市官方全年用电占比守恒校准（全省合计 38.02 GW，滁州 10.09%、芜湖 9.02%、马鞍山 8.93%、宣城 6.63% 等工业负荷格局精确对齐），全省受端正联络线上限合计 18.40 GW（对标迎峰度夏超 19 GW 实测外电入皖能力）；全省建模总量光伏 51.75 GW、风电 12.20 GW、火电 57.20 GW、抽蓄/新型储能 6.20 GW（核电 0 MW）；最新 2025 年口径新能源累计装机 16 市合计 65.10 GW（10 市采纳官方公开披露原值，其余 6 市按全省总量 6 510 万 kW 守恒校准）。

**表 5  安徽省 16 市实证电源装机、储能、联络线、基荷与理论气象影响指标参数表**
**Table 5 Empirical generation, storage, tie-line, base load, and theoretical weather impact indices for 16 cities in Anhui**

| 城市 | 区域功能定位 | 光伏 / MW | 风电 / MW | 火电 / MW | 储能 / MW | 联络线 / MW | 基荷 / MW | $S_T$ | $I_{\text{PV}}$ | $I_W$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 合肥市 | 皖江省会负荷中心 | 4 151.4 | 1 350 | 4 800 | 600 | +5 800 | 6 790 | 4.531 | 0.239 | 0.048 |
| 芜湖市 | 皖江制造负荷中心 | 2 900.0 | 480 | 3 400 | 300 | +2 500 | 3 430 | 4.040 | 0.181 | 0.011 |
| 马鞍山市 | 皖江重工负荷中心 | 1 850.0 | 320 | 2 800 | 200 | +2 050 | 3 390 | 4.046 | 0.112 | 0.007 |
| 滁州市 | 皖东制造与风光区 | 4 600.0 | 1 350 | 2 400 | 380 | +2 650 | 3 840 | 4.909 | 0.254 | 0.115 |
| 阜阳市 | 皖北负荷与风光大市 | 5 600.0 | 1 450 | 3 400 | 350 | +1 200 | 2 800 | 5.093 | 0.289 | 0.106 |
| 宿州市 | 皖北风光高渗透基地 | 5 400.0 | 1 650 | 2 800 | 320 | -300 | 1 700 | 5.330 | 0.252 | 0.164 |
| 亳州市 | 皖北风光高渗透基地 | 4 800.0 | 1 400 | 2 200 | 280 | +200 | 1 430 | 5.600 | 0.217 | 0.102 |
| 蚌埠市 | 皖北枢纽源荷均衡区 | 3 500.0 | 850 | 2 400 | 240 | +700 | 1 590 | 5.163 | 0.173 | 0.053 |
| 淮南市 | 两淮煤电外送基地 | 3 800.0 | 420 | 14 500 | 300 | -8 200 | 1 480 | 4.813 | 0.200 | 0.018 |
| 淮北市 | 两淮煤电外送基地 | 2 600.0 | 480 | 6 200 | 220 | -2 800 | 1 200 | 5.614 | 0.114 | 0.025 |
| 安庆市 | 皖西南风光与抽蓄区 | 3 100.0 | 680 | 2 800 | 600 | +600 | 2 060 | 3.737 | 0.207 | 0.024 |
| 六安市 | 大别山抽蓄调节基地 | 3 400.0 | 780 | 2 200 | 950 | +600 | 2 140 | 4.715 | 0.207 | 0.041 |
| 宣城市 | 皖东南抽蓄调节基地 | 2 400.0 | 360 | 2 100 | 900 | +1 250 | 2 520 | 3.951 | 0.164 | 0.006 |
| 铜陵市 | 沿江冶金电源支撑区 | 1 050.0 | 220 | 2 600 | 150 | +200 | 1 540 | 3.880 | 0.068 | 0.004 |
| 池州市 | 皖南沿江清洁能源区 | 1 650.0 | 280 | 2 000 | 250 | -150 | 1 410 | 3.873 | 0.117 | 0.006 |
| 黄山市 | 皖南生态低负荷区 | 950.0 | 130 | 600 | 160 | +650 | 700 | 3.913 | 0.075 | 0.001 |
| **全省合计** | — | **51 751.4** | **12 200** | **57 200** | **6 200** | **+6 950** | **38 020** | — | — | — |

> 注：联络线正值表示受端最大受电上限，负值表示送端基地基准外送计划。

![图 4 安徽 16 市理论气象影响指标与五类极端场景 CRI 热力图](figures/fig4_spatial_heterogeneity.png)

**图 4  安徽省 16 市理论气象影响指标对比与五类极端场景综合风险指数热力图**
**Fig. 4 Theoretical meteorological impact indices and CRI heatmap across five extreme scenarios for 16 cities in Anhui**

图 4 揭示出鲜明的空间分异特征：皖江高负荷受端（合肥、芜湖、马鞍山、滁州）高温热浪 CRI 达 94~98；皖北风光高渗透区（阜阳、宿州、亳州、蚌埠）呈“夏冬缺电 + 春季弃电”双面夹击；两淮煤电外送基地淮南市集聚 14.5 GW 煤电，扣除外送任务后本地仍富余 4.85 GW 可控电源，在全部 5 类场景下保持极低风险（CRI = 3）；皖南抽蓄区在弱风光场景下依托抽蓄调节维持稳定。

### 5.2 五大极端场景阶跃推演与分型调控边界

**表 6  安徽省 16 市五类极端气象场景与源-网-荷-储协同调控单日量化效益表**
**Table 6 Quantified single-day reliability and carbon-reduction benefits of coordinated control across five extreme scenarios**

| 极端气象场景 | 调控前/后平均 CRI | 高风险市数 | 减少切负荷 / MWh | 增纳绿电 + 节电 / MWh | 节约标煤 / tce | 额外减排 / tCO₂ |
|---|---:|---:|---:|---:|---:|---:|
| 41 °C 高温热浪 | 77.3 → **49.9** | 12 → **7** | **74 759** | 65 700 | 19 841 | **35 255** |
| -6 °C 寒潮覆冰 | 56.1 → **25.8** | 8 → **5** | **64 473** | 58 607 | 17 699 | **31 448** |
| 台风强风切出 | 16.2 → **3.0** | 2 → **0** | 80 | 43 479 | 13 131 | 23 331 |
| 梅雨连续阴雨 | 18.7 → **6.0** | 3 → **0** | 493 | 47 155 | 14 241 | 25 303 |
| 春季风光大发（全套） | 67.5 → 61.2 | 13 → 11 | 0 | 70 953（弃电 -33 714） | 21 428 | 38 073 |
| **春季风光大发（仅源侧深调）** | **67.5 → 53.3** | **13 → 9** | **0** | **63 804（纯增纳绿电）** | **19 269** | **34 237** |

![图 5 极端场景 24h 闭环调度与源-网-荷-储协同效益对比图](figures/fig5_sandbox_synergy.png)

**图 5  典型极端场景 24 h 闭环调度及源-网-荷-储分项调控效益对比**
**Fig. 5 24-hour closed-loop dispatch and disaggregated control benefits under representative extreme scenarios**

表 6 与图 5 证明：高温热浪主导日下，荷侧削峰、源侧顶峰与网储互济叠加产生非线性降险效应（77.3 → 49.9）；而在春季风光大发消纳主导日，单开煤电深调（45%→30%）纯增纳绿电 **63 804 MWh**（减碳 **34 237 tCO₂**、CRI 降至 53.3），若机械叠加午间荷侧削峰反而压低消纳需求、令弃电降幅收窄至 33 714 MWh、CRI 回弹至 61.2。新型电力系统须依据 CRI 主导风险判据实施差异化分型调控。

### 5.3 全局 MILP 低碳优化与 72 h 连续极端天气跨日推演对比

对安徽全部 16 市开展 **4 组 24 h 场景** 与 **2 组连续 3 日（72 h）复合高温少风热浪**（8 月 10—12 日：41.0 → 42.0 → 41.5 °C，低风高湿）的规则调度 vs 全局低碳 MILP 公平对比，实算结果见表 7 与图 6。

**表 7  安徽省 16 市规则调度与全局低碳 MILP 在 24 h 及 72 h 连续极端场景下的对比**
**Table 7 Comparison of greedy priority rule vs. global low-carbon MILP across 24 h and 72 h compound extreme scenarios**

| 评估场景与配置 | 平均求解耗时 / ms | 逐日平均 CRI（规则 → MILP） | 高风险市数（规则 → MILP） | 累计切负荷 / MWh（降幅） | 平均最大切负荷率 / % | 累计弃风光 / MWh |
|---|---:|---:|---:|---:|---:|---:|
| 24 h 41 °C 高温热浪（基准） | 45.1 | 77.3 → **72.6** | 12 → 12 | 108 681 → **102 822（-5.4%）** | 22.14 → **16.65** | 8 032 → 7 433 |
| 24 h 41 °C 高温热浪（全套协同） | 34.4 | 49.9 → **44.9** | 7 → 7 | 33 922 → **25 441（-25.0%）** | 9.56 → **5.04** | 6 464 → 5 443 |
| 24 h -6 °C 寒潮覆冰（基准） | 39.3 | 54.3 → **51.5** | 7 → 7 | 51 905 → **47 736（-8.0%）** | 10.31 → **7.11** | 4 404 → 3 574 |
| 24 h 春季风光大发（仅深调） | 552.5 | 53.3 → **49.8** | 9 → 9 | 0 → 0 | 0.00 → 0.00 | 173 536 → **165 703（-7 833）** |
| **72 h 连续热浪（基准）** | 80.2 | 77.3/79.0/78.7 → **69.7/72.9/73.8** | 12/13/13 → **12/12/12** | 350 362 → **331 066（-5.5%）** | 22.86 → **17.60** | 22 316 → 21 342 |
| **72 h 连续热浪（全套协同）** | 74.1 | 49.9/53.5/54.7 → **42.0/44.5/45.4** | 7/9/9 → **6/7/7** | 120 697 → **91 371（-24.3%）** | 10.50 → **5.76** | 18 503 → 15 582 |

![图 6 规则调度与全局 MILP 低碳优化在 24 h 与 72 h 连续热浪下的对比](figures/fig7_milp_72h.png)

**图 6  确定性优先级规则调度与全局低碳 MILP 优化在 24 h 与 72 h 连续复合热浪下的性能对比**
**Fig. 6 Performance comparison between greedy priority rule and global low-carbon MILP under 24 h and 72 h compound heatwaves**

结果揭示两项核心规律：① HiGHS 求解器在本机基准下呈亚百毫秒级求解效率（桌面参考机单市 24 h 热浪/寒潮 **34~45 ms**、72 h 约 **74~80 ms**；Linux 容器复测约 **5~15 ms**，具体耗时随 CPU/线程与求解器版本变化，优化目标与物理约束结果完全一致），MILP 利用夜间低谷提前满充储能，在 24 h 协同热浪下将切负荷再降 **25.0%**、平均最大切负荷率由 9.56% 压至 **5.04%**，春季风光大发日额外消纳绿电 **7 833 MWh（+4 203 tCO₂）**；② 面对连续 3 日 41—42 °C 高温少风，规则调度下合肥储能在 Day 1 晚峰放空后**停滞于 0.0% SOC 长达 52 h**，而全局 MILP 每日完成跨日预充（Day 2/3 峰前均恢复至 **100.0% SOC**），令 72 h 累计切负荷骤降 **29 326 MWh（-24.3%）**、平均最大切负荷率几乎腰斩（10.50% → **5.76%**）。需客观指出，高温应急期 MILP 调用夜间富余火电预充导致全省煤电直接碳排小幅上升（24 h 协同 +1.25%、72 h 协同 +1.58%），真实刻画了极端天气下“保供安全与边际煤耗碳排”的权衡边界。

### 5.4 2026—2035 三路径电源演化情景模拟与双碳参考价值评估

**表 8  2026—2035 安徽省三路径演化边界条件（反事实情景模拟）与关键节点结果汇总**
**Table 8 Counterfactual scenario assumptions and milestone simulation results under three pathways in Anhui (2026–2035)**

| 演化路径 | 核心规划边界（年均增速/改造目标） | 2026 保供/消纳 | 2030 保供/消纳 | 2035 保供/消纳 | 2035 绿电渗透率 | 2035 年避免排放 / 万tCO₂ |
|---|---|---:|---:|---:|---:|---:|
| **基准规划路径** | 负荷 +4.2%→3.0%；光伏 +10.5%→6.5%；常规煤电与储能 +16%/年 | 51.2 / 58.8 | 45.8 / 66.9 | 35.8 / 70.0 | 33.6% | 7 058.0 |
| **高比例新能源路径** | 光伏 +15.5%→10.5%；风电 +13.0%→8.5%；煤电退坡 -2.5%/年；无深调 | 53.8 / 58.8 | 66.1 / 68.1 | **89.1** / 77.0 | 45.9% | 9 586.2 |
| **源网荷储协同路径** | 同等高比例风光 + 煤电深调(28%)/顶峰(95%) + 储能 +25%/年 + DR(3%→14%) | 47.5 / 58.8 | 26.9 / 69.7 | **6.1** / 74.7 | **46.2%** | **9 509.9** |

![图 7 2026—2035 安徽省三路径演化情景模拟四联图](figures/fig6_longterm_evolution.png)

**图 7  2026—2035 年安徽省三条电源演化路径情景模拟的双维风险与低碳指标演变趋势**
**Fig. 7 Simulated evolution of dual-dimensional risks and low-carbon indicators under three counterfactual pathways in Anhui (2026–2035)**

情景模拟结果显示，若单纯扩张新能源而缺乏灵活性支撑，“高比例新能源路径”的 2035 年夏季晚峰保供风险将升至 **89.1**（16 市全线极高风险）；“源网荷储协同路径”在维持 **46.2%** 高绿电渗透率与 **9 509.9 万 tCO₂/年** 避免排放（0.5366 全国平均口径基准）的同时，将保供风险压降至 **6.1**。按全国碳市场 80~100 元/tCO₂ 均价估算，至 2035 年对应约 **76.1~95.1 亿元/年** 潜在碳环境经济参考价值（注：属反事实情景估算，不构成可承诺现金收益）。

### 5.5 模型边界条件、参数敏感性与局限性讨论

1. **模型简化边界与数据透明度**：① 全省总量及 10 市新能源装机采纳官方公开披露值，其余 6 市按省级总量守恒校准，火电/联络线拆分构成省级基准校准算例；② 表 8 演化增速为用于反事实对比的**情景假设**，而非刚性规划指标；③ 按地市聚合为单母线平衡节点，未纳入市域内部 500 kV 交流/直流最优潮流（DC-OPF）与 $N-1$ 安全校验。
2. **CRI 权重扰动与碳排放因子多口径敏感性检验**：针对式 (15) 权重 $(32, 54, 14)$ 构造 4 组扰动方案，并对比 3 个官方碳排放因子口径（见表 9）。

**表 9  CRI 权重扰动与碳排放因子多口径敏感性检验结果（41 °C 热浪 / 2035 协同路径）**
**Table 9 Sensitivity analysis of CRI sub-weights and multi-source carbon emission factors**

| 检验维度与方案设定 | 调控前/后 CRI（ΔCRI） | 16 市排序相关性 $\rho_s$（前/后） | 单措施 CRI 排序稳健性 | 41 °C 单日减碳 / tCO₂ | 2035 年减碳 / 万tCO₂（碳价值 / 亿元） |
|---|---:|---:|---|---:|---:|
| **CRI 基准权重 (32, 54, 14)** | 77.3 → 49.9（27.4） | 1.0000 / 1.0000 | 全套<荷侧<网储<源侧<基准（通过） | — | — |
| S1 备用 +20% (38.4, 48.0, 13.6) | 78.3 → 51.1（27.2） | 1.0000 / 1.0000 | 全套<荷侧<网储<源侧<基准（通过） | — | — |
| S2 切负荷 +15% (26.0, 62.0, 12.0) | 76.3 → 48.5（27.8） | 1.0000 / 1.0000 | 全套<荷侧<网储<源侧<基准（通过） | — | — |
| S3 时长 +50% (28.0, 51.0, 21.0) | 77.1 → 49.8（27.3） | 1.0000 / 1.0000 | 全套<荷侧<网储<源侧<基准（通过） | — | — |
| S4 均衡 (30.0, 50.0, 20.0) | 77.3 → 50.1（27.2） | 1.0000 / 1.0000 | 全套<荷侧<网储<源侧<基准（通过） | — | — |
| **碳因子 0.5366（2024 年第 33 号公告·全国平均·基准）** | — | — | — | **35 255** | **9 509.9（76.1~95.1）** |
| 碳因子 0.5703（环办气候函〔2023〕43 号·原平均口径） | — | — | — | 37 469 | 10 107.1（80.9~101.1） |
| 碳因子 0.8325（2024 年第 33 号公告·化石能源参考） | — | — | — | 54 695 | 14 754.0（118.0~147.5） |

表 9 验证：① 各权重扰动下调控前/后 16 市排序相关性均达 **$\rho_s = 1.0000$**（注：排序完全一致系因 16 市风险梯队分化显著且权重呈单调线性映射所致，绝对均值仍随权重在 $\Delta\text{CRI} = 27.2\sim 27.8$ 间合理微动）；② 基准因子 `0.5366` 属全国平均避免排放保守核算口径，若以化石能源电力因子（`0.8325`）作上限参考，2035 年潜在避免排放边界可达 **1.48 亿 tCO₂/年**（两者分属平均与化石口径，均不等同于特定电网实时边际排放因子）。

---

## 6 工程验证平台简述

基于 React 19 + TypeScript + ECharts 6 与 Python 3.12 构建交互式验证平台，集成：① **动静分离安全气象网关与原子 CSV 归档**（实况走 Serverless 边缘代理确保零 API 密钥泄露，近 10 日历史与滚动供需由定时工作流自动生成静态数据）；② **全站零 mock 实测联动**（总览 KPI、16 市环形装机与气象指标、2026—2035 三路径演化及短期预警）；③ **浏览器端毫秒级极端场景推演沙盘**（内置 5 大预设与四侧协同开关实时刷新）。全套 Python 模型含 **24 项自动化单元测试**（覆盖物理边界、轻载逆变器、海拔空气密度修正、春节日历系数、温和日零误报、能量守恒、ALARP、双碳核算、MILP/72 h 断言及验证报告与 M0/Hay-Davies 基准一致性回归校验）全部通过。

---

## 7 结论与展望

1. **物理校准与分层验证提升无私有数据场景的模型可信度**：PVGIS 2023 全年 7 模型选型与消融证实 Hay-Davies (1980) + NOCT + 轻载效率曲线将光伏 MAPE 由传统水平法（M0）的 21.97% 降至 **6.97%**（Bias = -0.31%，$R^2 = 0.9842$）；外部场站级功率转化与密度修正检验表明，空气密度修正使国网 99 MW 风电场（实测轮毂风）NMAE 降至 8.48%（$R^2 = 0.6226$），50 MW 光伏电站（站内 TSI 驱动功率转化模块）NMAE 降至 6.79%（$R^2 = 0.7653$）；宏观负荷复盘以 +1.66% / -2.97% 误差吻合 2025-08-21 安徽创纪录高温日（68.57 GW / 1 405 GWh），2023 全年 12 个月相关性达 $r = 0.9457$。
2. **ALARP 双维 CRI 准确刻画空间异质性与分型调控边界**：高温主导日全套协同可降险 27.4 分、少切负荷 74 759 MWh、减碳 35 255 tCO₂；春季弃电日仅源侧深调即可纯增纳 63 804 MWh（减碳 34 237 tCO₂），盲目削峰反致弃电恶化。
3. **全局低碳 MILP 显著提升连续极端天气跨日韧性**：本机测试单市求解呈亚百毫秒级（随硬件/版本变动），通过夜间低谷预充彻底根治规则调度在 72 h 连续热浪下的 Day 2—3 储能耗竭锁零陷阱（52 h），使协同切负荷再降 25.0%（24 h）与 24.3%（72 h），并揭示应急保供与边际煤排的客观权衡。
4. **源-网-荷-储协同是 2035 高比例新能源安全转型的关键路径**：情景模拟显示，在保持 46.2% 高绿电渗透率与 9 509.9 万 tCO₂/年避免排放基准下可将保供风险压降至 6.1。未来将进一步引入 500 kV DC-OPF 与 $N-1$ 安全约束、长时跨季储能及基于归档气象数据的人工智能集合预报概率调度。

---

## 参考文献（GB/T 7714-2015 · 中英文双语对照）

[1] 安徽省统计局, 国家统计局安徽调查总队. 安徽省 2024 年国民经济和社会发展统计公报[R]. 合肥: 安徽省统计局, 2025; 安徽省能源局. 安徽省 2025 年电力行业及新能源装机运行统计公开数据[EB/OL]. 合肥: 安徽省发展和改革委员会, 2025.
　　Anhui Provincial Bureau of Statistics, Anhui Survey Office of NBS. Statistical communiqué of Anhui Province on the 2024 national economic and social development[R]. Hefei: Anhui Provincial Bureau of Statistics, 2025; Anhui Energy Administration. Public statistical data on power industry and renewable capacity of Anhui Province in 2025[EB/OL]. Hefei: Anhui DRC, 2025 (in Chinese).

[2] 高红均, 尚梦琪, 贺帅佳, 等. 保障极端高温事件下负荷可靠供应的楼宇综合能源规划[J]. 中国电机工程学报, 2024, 44(19): 7636-7648.
　　GAO Hongjun, SHANG Mengqi, HE Shuaijia, et al. Integrated energy planning for buildings to ensure reliable load supply during extreme heat events[J]. Proceedings of the CSEE, 2024, 44(19): 7636-7648 (in Chinese).

[3] 姜海洋, 杜尔顺, 马佳豪, 等. 考虑长周期供需不平衡风险的新型电力系统规划方法[J]. 中国电机工程学报, 2024, 44(15): 5845-5858.
　　JIANG Haiyang, DU Ershun, MA Jiahao, et al. Planning method for new power systems considering long-term supply-demand imbalance risks[J]. Proceedings of the CSEE, 2024, 44(15): 5845-5858 (in Chinese).

[4] 程杉, 傅桐, 李沣洋, 等. 含高渗透可再生能源的配电网灵活性供需协同规划[J]. 电力系统保护与控制, 2023, 51(22): 1-12.
　　CHENG Shan, FU Tong, LI Fengyang, et al. Coordinated planning of flexibility supply and demand for distribution networks with high penetration of renewable energy[J]. Power System Protection and Control, 2023, 51(22): 1-12 (in Chinese).

[5] 杜维柱, 白恺, 李海波, 等. 兼顾保供电/消纳的源荷储灵活性资源优化规划[J]. 电力建设, 2023, 44(9): 13-23.
　　DU Weizhu, BAI Kai, LI Haibo, et al. Optimal planning of source-load-storage flexibility resources balancing power supply reliability and renewable accommodation[J]. Electric Power Construction, 2023, 44(9): 13-23 (in Chinese).

[6] 杨修宇, 刘沛烨, 孙勇, 等. 考虑灵活性需求演化规律的灵活性资源动态规划方法[J]. 电力建设, 2023, 44(9): 3-12.
　　YANG Xiuyu, LIU Peiye, SUN Yong, et al. Dynamic planning method of flexibility resources considering the evolution law of flexibility demand[J]. Electric Power Construction, 2023, 44(9): 3-12 (in Chinese).

[7] 王玮, 赵家悦, 郭创新, 等. 考虑故障连锁的多灾害输电网弹性评估及关键弹性提升元件辨识[J]. 中国电机工程学报, 2022, 42(1): 127-139.
　　WANG Wei, ZHAO Jiayue, GUO Chuangxin, et al. Resilience assessment of transmission networks under multiple disasters considering cascading failures and identification of critical resilience-enhancement components[J]. Proceedings of the CSEE, 2022, 42(1): 127-139 (in Chinese).

[8] Health and Safety Executive (HSE). Reducing risks, protecting people: HSE's decision-making process[R]. London: HMSO, 2001.

[9] 毕平平, 许晓艳, 梅文明, 等. 风电基地连锁脱网风险评估方法及送出能力研究[J]. 电网技术, 2019, 43(3): 903-910.
　　BI Pingping, XU Xiaoyan, MEI Wenming, et al. Risk assessment method of cascading tripping in wind power base and research on its transmission capacity[J]. Power System Technology, 2019, 43(3): 903-910 (in Chinese).

[10] 商皓钰, 刘天琪, 卜涛, 等. 基于 ALARP 准则的高比例新能源并网系统日前运行风险评估[J]. 电力自动化设备, 2021, 41(3): 196-203.
　　SHANG Haoyu, LIU Tianqi, BU Tao, et al. Day-ahead operational risk assessment of high-proportion renewable energy grid-connected systems based on ALARP criterion[J]. Electric Power Automation Equipment, 2021, 41(3): 196-203 (in Chinese).

[11] 张毅明, 张忠会, 姚峰, 等. 基于风险理论的电力系统元件风险评估[J]. 电力系统保护与控制, 2013, 41(23): 73-78.
　　ZHANG Yiming, ZHANG Zhonghui, YAO Feng, et al. Component risk assessment of power systems based on risk theory[J]. Power System Protection and Control, 2013, 41(23): 73-78 (in Chinese).

[12] 李姚旺, 张宁, 杜尔顺, 等. 基于碳排放流的电力系统低碳需求响应机制研究及效益分析[J]. 中国电机工程学报, 2022, 42(8): 2803-2818.
　　LI Yaowang, ZHANG Ning, DU Ershun, et al. Research on low-carbon demand response mechanism and benefit analysis of power systems based on carbon emission flow[J]. Proceedings of the CSEE, 2022, 42(8): 2803-2818 (in Chinese).

[13] 崔杨, 邹新鹏, 赵钰婷, 等. 考虑动态电碳排放因子的新型电力系统电碳综合需求响应调度方法[J]. 电力自动化设备, 2024, 44(10): 1-7.
　　CUI Yang, ZOU Xinpeng, ZHAO Yuting, et al. Integrated electricity-carbon demand response dispatch method for new power systems considering dynamic electricity-carbon emission factors[J]. Electric Power Automation Equipment, 2024, 44(10): 1-7 (in Chinese).

[14] 童宇轩, 胡俊杰, 刘雪涛, 等. 新能源电力系统灵活性供需量化及分布鲁棒优化调度[J]. 电力系统自动化, 2023, 47(15): 80-90.
　　TONG Yuxuan, HU Junjie, LIU Xuetao, et al. Flexibility supply-demand quantification and distributionally robust optimal dispatch for renewable power systems[J]. Automation of Electric Power Systems, 2023, 47(15): 80-90 (in Chinese).

[15] Haurwitz B. Insolation in relation to cloudiness and cloud density[J]. Journal of Meteorology, 1945, 2(3): 154-166.

[16] Kasten F, Czeplak G. Solar and terrestrial radiation dependent on the amount and type of cloud[J]. Solar Energy, 1980, 24(2): 177-189.

[17] Erbs D G, Klein S A, Duffie J A. Estimation of the diffuse radiation fraction for hourly, daily and monthly-average global radiation[J]. Solar Energy, 1982, 28(4): 293-302.

[18] Liu B Y H, Jordan R C. The interrelationship and characteristic distribution of direct, diffuse and total solar radiation[J]. Solar Energy, 1960, 4(3): 1-19.

[19] International Electrotechnical Commission. Wind energy generation systems — Part 1: Design requirements: IEC 61400-1:2019[S]. Geneva: IEC, 2019.

[20] 中华人民共和国生态环境部, 国家统计局. 关于发布 2022 年电力二氧化碳排放因子的公告（公告 2024 年第 33 号）[EB/OL]. (2024-12-26).
　　Ministry of Ecology and Environment of the People's Republic of China, National Bureau of Statistics. Announcement on releasing the 2022 electricity carbon dioxide emission factors (Announcement No. 33 of 2024)[EB/OL]. (2024-12-26) (in Chinese).

[21] Huld T, Müller R, Gambardella A. A new solar radiation database for estimating PV performance in Europe and Africa[J]. Solar Energy, 2012, 86(6): 1803-1815.

[22] Hay J E, Davies J A. Calculation of the solar radiation incident on an inclined surface[C]//Proceedings of the First Canadian Solar Radiation Data Workshop. Toronto: Ministry of Supply and Services Canada, 1980: 59-72.

[23] Klucher T M. Evaluation of models to predict insolation on tilted surfaces[J]. Solar Energy, 1979, 23(2): 111-114.

[24] Chen Y, Xu J. Solar and wind power data from the Chinese State Grid Renewable Energy Generation Forecasting Competition[J]. Scientific Data, 2022, 9: 577. DOI: 10.1038/s41597-022-01696-6.

---

**作者简介**（投稿非盲审阶段填写）：
- [第一作者]（出生年—），性别，本科生/硕士研究生，主要研究方向为新型电力系统风险评估与低碳优化调度。E-mail：[待填]
- [通信作者]（出生年—），性别，职称，主要研究方向为电力系统运行规划与新能源并网控制。E-mail：[待填]

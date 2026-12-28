# 长期数据归档目录 (`data_archive/`)

> 本目录位于 `public/` **之外**，由 GitHub Actions 每日北京时间 23:30 自动追加更新并提交至仓库，**不会**被打包进前端网页，用于科研建模、误差验证与论文分析。

---

## 目录结构与字段说明

### 1. `weather_daily/{YYYY}.csv`（16 市每日气象汇总）
主键：`(date, city)`

| 字段 | 含义 | 单位 |
|---|---|---|
| `date` | 日期 (`YYYY-MM-DD`) | — |
| `city` / `city_id` | 城市名称 / 和风城市ID | — |
| `temp_max` / `temp_min` / `temp_avg` | 日最高 / 最低 / 平均气温 | ℃ |
| `precip` | 日降水量 | mm |
| `humidity` | 日平均相对湿度 | % |
| `pressure` | 大气压 | hPa |
| `wind_speed_kmh` | 日平均风速（由逐小时均值计算） | km/h |
| `sunrise` / `sunset` | 日出 / 日落时间 | HH:mm |
| `recorded_at` | 归档时间（北京时间） | ISO8601 |

### 2. `weather_hourly/{YYYY-MM}.csv`（16 市逐小时气象实测）
主键：`(date, hour, city)`

| 字段 | 含义 | 单位 |
|---|---|---|
| `date` / `hour` | 日期 / 小时 (`0~23`) | — |
| `city` / `city_id` | 城市名称 / 和风城市ID | — |
| `temp` | 气温 | ℃ |
| `wind_speed_kmh` / `wind_speed_ms` | 风速（原始 km/h 与换算 m/s） | km/h, m/s |
| `wind_dir` / `wind_scale` | 风向 / 风力等级 | — |
| `humidity` / `precip` / `pressure` | 湿度 / 降水 / 气压 | %, mm, hPa |
| `cloud_est` | 由天气现象码推算的云量比例 | 0~1 |
| `icon` / `text` | 和风天气现象码 / 描述 | — |
| `recorded_at` | 归档时间（北京时间） | ISO8601 |

### 3. `solar_hefei/{YYYY-MM}.csv`（合肥真实太阳辐射预报归档）
主键：`(forecast_date, hour, city)`

| 字段 | 含义 | 单位 |
|---|---|---|
| `forecast_date` / `hour` | 预报日期 / 小时（北京时间 `0~23`） | — |
| `city` | 城市名称（目前仅合肥市） | — |
| `ghi_wm2` | 水平面总辐照度 GHI | W/m² |
| `fetched_at` | 拉取时间（北京时间） | ISO8601 |

### 4. `supply_demand/{YYYY-MM}.csv`（16 市逐小时供需计算结果）
主键：`(date, hour, city)`（自动忽略 `placeholder` 占位记录，优先保留 `real` 结果）

| 字段 | 含义 | 单位 |
|---|---|---|
| `date` / `hour` / `city` | 日期 / 小时 / 城市 | — |
| `day_source` | `past`=历史日，`real`=当日及未来 | — |
| `hour_source` | `real`=实时生成，`carried`=沿用旧值 | — |
| `solar_source` | `api`=和风辐射接口，`estimated`=云量估算 | — |
| `solar_mw` / `wind_mw` / `thermal_mw` | 光伏 / 风电 / 火电出力 | MW |
| `load_mw` / `supply_mw` / `gap_mw` | 负荷 / 总供给 / 供需缺口 ΔP | MW |
| `generated_at` | 生成时间（北京时间） | ISO8601 |

---

## 用 Python 快速读取

```python
import pandas as pd
from pathlib import Path

# 读取所有月份的供需归档
df_sd = pd.concat(
    [pd.read_csv(p) for p in sorted(Path("data_archive/supply_demand").glob("*.csv"))],
    ignore_index=True,
)
print(df_sd.head())
```

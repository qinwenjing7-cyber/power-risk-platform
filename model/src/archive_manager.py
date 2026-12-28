"""
数据永久归档管理模块 (仅依赖 Python 标准库)

归档目录: <repo>/data_archive/ (位于 public/ 之外, 不打包进前端网站)
  · weather_daily/{YYYY}.csv     16市每日气象汇总
  · weather_hourly/{YYYY-MM}.csv 16市逐小时气象实测
  · solar_hefei/{YYYY-MM}.csv    合肥真实太阳辐射预报 (GHI)
  · supply_demand/{YYYY-MM}.csv  16市逐小时供需计算结果

所有写入均采用"按复合主键去重合并 + 排序 + 临时文件原子替换",
重复运行幂等安全, 不会产生重复行或半写入损坏文件。

用法:
  python model/src/archive_manager.py --backfill-existing
"""
import argparse
import csv
import json
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

WEATHER_DAILY_FIELDS = [
    'date', 'city', 'city_id',
    'temp_max', 'temp_min', 'temp_avg',
    'precip', 'humidity', 'pressure', 'wind_speed_kmh',
    'sunrise', 'sunset', 'recorded_at',
]

WEATHER_HOURLY_FIELDS = [
    'date', 'hour', 'city', 'city_id',
    'temp', 'wind_speed_kmh', 'wind_speed_ms',
    'wind_dir', 'wind_scale',
    'humidity', 'precip', 'pressure',
    'cloud_est', 'icon', 'text', 'recorded_at',
]

SOLAR_FIELDS = [
    'forecast_date', 'hour', 'city', 'ghi_wm2', 'fetched_at',
]

SUPPLY_DEMAND_FIELDS = [
    'date', 'hour', 'city',
    'day_source', 'hour_source', 'solar_source',
    'solar_mw', 'wind_mw', 'thermal_mw',
    'load_mw', 'supply_mw', 'gap_mw', 'generated_at',
]


def find_repo_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def find_archive_dir() -> Path:
    env = os.environ.get('ARCHIVE_DATA_DIR')
    if env:
        return Path(env)
    return find_repo_root() / 'data_archive'


def atomic_write_text(path: Path, content: str) -> None:
    """先写入同目录临时文件, 再 os.replace 原子替换, 避免半写入损坏"""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp')
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            f.write(content)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def _sort_key_tuple(row: dict, key_fields: tuple[str, ...]) -> tuple:
    parts = []
    for k in key_fields:
        val = row.get(k, '')
        if k == 'hour':
            try:
                parts.append(int(val))
                continue
            except (TypeError, ValueError):
                pass
        parts.append(str(val))
    return tuple(parts)


def upsert_csv(
    csv_path: Path,
    fieldnames: list[str],
    rows: list[dict],
    key_fields: tuple[str, ...],
    should_replace=None,
) -> tuple[int, int]:
    """按复合主键 upsert 到 CSV 文件并原子落盘

    返回: (本次新增或更新条数, 文件总条数)
    """
    if not rows:
        return 0, 0

    existing: dict[tuple[str, ...], dict] = {}
    if csv_path.exists():
        with csv_path.open('r', encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                key = tuple(str(row.get(k, '')) for k in key_fields)
                existing[key] = row

    changed = 0
    for row in rows:
        normalized = {fn: row.get(fn, '') for fn in fieldnames}
        key = tuple(str(normalized.get(k, '')) for k in key_fields)
        if key in existing:
            if should_replace is not None and not should_replace(existing[key], normalized):
                continue
            old_cmp = {fn: str(existing[key].get(fn, '')) for fn in fieldnames}
            new_cmp = {fn: str(normalized.get(fn, '')) for fn in fieldnames}
            if old_cmp != new_cmp:
                changed += 1
            existing[key] = normalized
        else:
            existing[key] = normalized
            changed += 1

    sorted_rows = sorted(existing.values(), key=lambda r: _sort_key_tuple(r, key_fields))

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=csv_path.parent, prefix=f'.{csv_path.name}.', suffix='.tmp')
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(sorted_rows)
        os.replace(tmp_path, csv_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise

    return changed, len(sorted_rows)


def _safe_float(val, default=0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def _parse_hour(iso: str) -> tuple[str, int]:
    dt = datetime.fromisoformat(iso)
    return dt.strftime('%Y-%m-%d'), dt.hour


def build_daily_weather_summary(daily_raw: dict, hourly_raw: list[dict]) -> dict:
    """构建前端 DailyWeather 兼容结构 (不含逐小时数组, 保持静态 JSON 轻量)"""
    t_max = _safe_float(daily_raw.get('tempMax'))
    t_min = _safe_float(daily_raw.get('tempMin'))
    t_avg = round((t_max + t_min) / 2.0, 1)

    speeds = [_safe_float(h.get('windSpeed')) for h in hourly_raw if h.get('windSpeed') not in (None, '')]
    avg_wind = round(sum(speeds) / len(speeds), 1) if speeds else 0.0

    return {
        'date': str(daily_raw.get('date', '')),
        'tempMax': round(t_max, 1),
        'tempMin': round(t_min, 1),
        'tempAvg': t_avg,
        'precip': round(_safe_float(daily_raw.get('precip')), 1),
        'humidity': round(_safe_float(daily_raw.get('humidity')), 1),
        'sunrise': str(daily_raw.get('sunrise', '')),
        'sunset': str(daily_raw.get('sunset', '')),
        'windSpeed': avg_wind,
        'hourly': [],
    }


def archive_weather_history(
    city_name: str,
    city_id: str,
    daily_raw: dict,
    hourly_raw: list[dict],
    cloud_fn,
    recorded_at: str,
    archive_dir: Path | None = None,
) -> None:
    """归档单个城市一天的日级汇总 + 逐小时实测气象数据"""
    base = archive_dir or find_archive_dir()
    date_str = str(daily_raw.get('date', ''))
    if len(date_str) < 7:
        return

    year = date_str[:4]
    ym = date_str[:7]
    summary = build_daily_weather_summary(daily_raw, hourly_raw)

    daily_row = {
        'date': date_str,
        'city': city_name,
        'city_id': city_id,
        'temp_max': summary['tempMax'],
        'temp_min': summary['tempMin'],
        'temp_avg': summary['tempAvg'],
        'precip': summary['precip'],
        'humidity': summary['humidity'],
        'pressure': round(_safe_float(daily_raw.get('pressure')), 1),
        'wind_speed_kmh': summary['windSpeed'],
        'sunrise': summary['sunrise'],
        'sunset': summary['sunset'],
        'recorded_at': recorded_at,
    }
    upsert_csv(
        base / 'weather_daily' / f'{year}.csv',
        WEATHER_DAILY_FIELDS,
        [daily_row],
        ('date', 'city'),
    )

    hourly_rows = []
    for h in hourly_raw:
        t_raw = h.get('time', '')
        if not t_raw:
            continue
        h_date, hr = _parse_hour(t_raw)
        w_kmh = _safe_float(h.get('windSpeed'))
        icon = str(h.get('icon', ''))
        hourly_rows.append({
            'date': h_date,
            'hour': hr,
            'city': city_name,
            'city_id': city_id,
            'temp': round(_safe_float(h.get('temp')), 1),
            'wind_speed_kmh': round(w_kmh, 1),
            'wind_speed_ms': round(w_kmh / 3.6, 2),
            'wind_dir': str(h.get('windDir', '')),
            'wind_scale': str(h.get('windScale', '')),
            'humidity': round(_safe_float(h.get('humidity')), 1),
            'precip': round(_safe_float(h.get('precip')), 1),
            'pressure': round(_safe_float(h.get('pressure')), 1),
            'cloud_est': round(_safe_float(cloud_fn(icon)), 2) if cloud_fn else '',
            'icon': icon,
            'text': str(h.get('text', '')),
            'recorded_at': recorded_at,
        })

    if hourly_rows:
        upsert_csv(
            base / 'weather_hourly' / f'{ym}.csv',
            WEATHER_HOURLY_FIELDS,
            hourly_rows,
            ('date', 'hour', 'city'),
        )


def archive_solar_forecasts(
    city_name: str,
    solar_map: dict[str, float],
    fetched_at: str,
    archive_dir: Path | None = None,
) -> int:
    """归档真实太阳辐射预报 (键格式 'YYYY-MM-DD HH')"""
    if not solar_map:
        return 0
    base = archive_dir or find_archive_dir()
    by_month: dict[str, list[dict]] = defaultdict(list)

    for slot, ghi in solar_map.items():
        parts = slot.strip().split()
        if len(parts) != 2 or len(parts[0]) < 7:
            continue
        f_date, hr_str = parts
        ym = f_date[:7]
        by_month[ym].append({
            'forecast_date': f_date,
            'hour': int(hr_str),
            'city': city_name,
            'ghi_wm2': round(_safe_float(ghi), 2),
            'fetched_at': fetched_at,
        })

    total_changed = 0
    for ym, rows in by_month.items():
        changed, _ = upsert_csv(
            base / 'solar_hefei' / f'{ym}.csv',
            SOLAR_FIELDS,
            rows,
            ('forecast_date', 'hour', 'city'),
        )
        total_changed += changed
    return total_changed


def _supply_should_replace(old_row: dict, new_row: dict) -> bool:
    """不让低质量的占位/沿用记录覆盖已有真实计算结果"""
    old_src = str(old_row.get('hour_source', ''))
    new_src = str(new_row.get('hour_source', ''))
    rank = {'real': 3, 'carried': 2, 'placeholder': 1}
    return rank.get(new_src, 0) >= rank.get(old_src, 0)


def archive_supply_demand(
    cities_payload: list[dict],
    generated_at: str,
    archive_dir: Path | None = None,
) -> tuple[int, int]:
    """归档 16 市逐小时供需计算结果 (跳过纯 placeholder 占位行)"""
    base = archive_dir or find_archive_dir()
    by_month: dict[str, list[dict]] = defaultdict(list)

    for city_obj in cities_payload:
        city_name = city_obj.get('city', '')
        for day in city_obj.get('days', []):
            d_str = str(day.get('date', ''))
            if len(d_str) < 7:
                continue
            ym = d_str[:7]
            day_src = str(day.get('source', ''))
            for h in day.get('hours', []):
                h_src = str(h.get('source', ''))
                if h_src == 'placeholder':
                    continue
                by_month[ym].append({
                    'date': d_str,
                    'hour': int(h.get('hour', 0)),
                    'city': city_name,
                    'day_source': day_src,
                    'hour_source': h_src,
                    'solar_source': '' if h.get('solarSource') is None else str(h.get('solarSource')),
                    'solar_mw': h.get('solar', 0),
                    'wind_mw': h.get('wind', 0),
                    'thermal_mw': h.get('thermal', 0),
                    'load_mw': h.get('load', 0),
                    'supply_mw': h.get('supply', 0),
                    'gap_mw': h.get('gap', 0),
                    'generated_at': generated_at,
                })

    total_changed = 0
    total_rows = 0
    for ym, rows in by_month.items():
        changed, count = upsert_csv(
            base / 'supply_demand' / f'{ym}.csv',
            SUPPLY_DEMAND_FIELDS,
            rows,
            ('date', 'hour', 'city'),
            should_replace=_supply_should_replace,
        )
        total_changed += changed
        total_rows += count
    return total_changed, total_rows


def backfill_from_supply_json(json_path: Path | None = None, archive_dir: Path | None = None) -> None:
    """将已有 public/data/supply-demand-all.json 回填到 data_archive/supply_demand/"""
    target_json = json_path or (find_repo_root() / 'public' / 'data' / 'supply-demand-all.json')
    if not target_json.exists():
        raise FileNotFoundError(f'未找到供需数据文件: {target_json}')
    payload = json.loads(target_json.read_text(encoding='utf-8'))
    generated_at = str(payload.get('generatedAt', ''))
    changed, total = archive_supply_demand(payload.get('cities', []), generated_at, archive_dir)
    print(f'✅ 已回填供需归档: 本次新增/更新 {changed} 行, 当前归档共 {total} 行 (来源: {target_json})')


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='电力供需与气象数据永久归档工具')
    parser.add_argument('--backfill-existing', action='store_true', help='从已有 supply-demand-all.json 回填供需归档')
    args = parser.parse_args()
    if args.backfill_existing:
        backfill_from_supply_json()
    else:
        parser.print_help()


if __name__ == '__main__':
    main()

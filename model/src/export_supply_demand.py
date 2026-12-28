"""
导出安徽省 16 市 V3 闭环供需数据 + ALARP 双维风险评估 + 近 10 天历史气象 + 永久数据归档

产出文件:
  1. public/data/supply-demand-all.json    (16市 × 6天 × 24h 源网荷储闭环平衡 + ALARP 双风险 + 双碳效益)
  2. public/data/weather-recent-10d.json   (16市近 10 天日级历史气象, 供前端秒开)
  3. data_archive/                         (永久 CSV 归档: 逐日/逐时气象、合肥辐照、供需)

用法:
  python model/src/export_supply_demand.py                    # 默认 (合肥调用真实太阳辐射预报)
  python model/src/export_supply_demand.py --skip-paid-solar  # 本地免费刷新 (0 费用)
"""
import argparse
import base64
import gzip
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

BJ_TZ = timezone(timedelta(hours=8))


def now_bj() -> datetime:
    """当前北京时间 (去掉 tzinfo, 便于与和风返回的本地时间直接比较)"""
    return datetime.now(BJ_TZ).replace(tzinfo=None)


ROOT = Path(__file__).parent.parent
REPO_ROOT = ROOT.parent
sys.path.insert(0, str(ROOT / 'src'))


def find_data_dir() -> Path:
    env = os.environ.get('SUPPLY_DATA_DIR')
    if env:
        return Path(env)
    repo_candidate = Path(__file__).resolve().parent.parent.parent / 'public' / 'data'
    if repo_candidate.parent.is_dir():
        return repo_candidate
    raise FileNotFoundError('未找到 public/data 目录, 请通过环境变量 SUPPLY_DATA_DIR 指定')


FRONTEND_DATA_DIR = find_data_dir()
OUT_FILE = FRONTEND_DATA_DIR / 'supply-demand-all.json'
RECENT_WEATHER_FILE = FRONTEND_DATA_DIR / 'weather-recent-10d.json'

from archive_manager import (
    archive_solar_forecasts,
    archive_supply_demand,
    archive_weather_history,
    atomic_write_text,
    build_daily_weather_summary,
)
from config.cities import CITIES, city_info
from models.irradiance_model import cloud_from_icon, estimate_poa, ghi_to_poa
from models.load_model import calc_load_calibrated, calc_load_v2
from models.pv_model import calc_pv_output, calc_pv_weather_factor
from models.supply_balance import (
    calc_carbon_metrics,
    calc_gap,
    calc_supply,
    evaluate_alarp_day_risk,
)
from models.thermal_model import calc_thermal_power_v2, dispatch_thermal_storage_24h
from models.wind_model import calc_wind_power, calc_wind_power_calibrated

# ========== 配置 ==========
API_HOST = os.environ.get('QWEATHER_API_HOST', 'https://nq2tuphf9j.re.qweatherapi.com').rstrip('/')
PRIVATE_KEY_FILE = ROOT / 'config' / 'qweather_private.pem'
PRIVATE_KEY_ENV = 'QWEATHER_PRIVATE_KEY'
CREDENTIAL_ID = os.environ.get('QWEATHER_CREDENTIAL_ID', 'C8WJXTKWHU')
PROJECT_ID = os.environ.get('QWEATHER_PROJECT_ID', '3KTHBB4MAT')

REAL_IRRADIANCE_CITIES = {'合肥市'}
ANCHOR_SHIFT_HOUR = 23
RECENT_HISTORY_DAYS = 10


def _read_dotenv_key(var_names: tuple[str, ...]) -> str:
    dotenv_path = REPO_ROOT / '.env'
    if not dotenv_path.exists():
        return ''
    try:
        for raw_line in dotenv_path.read_text(encoding='utf-8').splitlines():
            line = raw_line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            k, v = line.split('=', 1)
            if k.strip() in var_names:
                return v.strip().strip('"').strip("'")
    except OSError:
        return ''
    return ''


def load_private_key_pem() -> bytes | None:
    env_val = os.environ.get(PRIVATE_KEY_ENV)
    if env_val and env_val.strip():
        return env_val.strip().replace('\\n', '\n').encode('utf-8')
    if PRIVATE_KEY_FILE.exists():
        return PRIVATE_KEY_FILE.read_bytes()
    return None


def make_auth_headers() -> tuple[dict[str, str], str]:
    pem = load_private_key_pem()
    if pem:
        from cryptography.hazmat.primitives import serialization
        private_key = serialization.load_pem_private_key(pem, password=None)
        now = int(time.time())
        headers = {'alg': 'EdDSA', 'kid': CREDENTIAL_ID}
        payload = {'sub': PROJECT_ID, 'iat': now - 30, 'exp': now + 3600}

        def b64(d: bytes) -> str:
            return base64.urlsafe_b64encode(d).rstrip(b'=').decode()

        h = b64(json.dumps(headers, separators=(',', ':')).encode())
        p = b64(json.dumps(payload, separators=(',', ':')).encode())
        token = f'{h}.{p}.{b64(private_key.sign(f"{h}.{p}".encode()))}'
        return {'Authorization': f'Bearer {token}'}, 'JWT'

    api_key = (
        os.environ.get('QWEATHER_API_KEY')
        or os.environ.get('VITE_WEATHER_API_KEY')
        or _read_dotenv_key(('QWEATHER_API_KEY', 'VITE_WEATHER_API_KEY'))
    )
    if api_key:
        return {'X-QW-Api-Key': api_key}, 'API_KEY'

    raise RuntimeError(
        f'未找到可用认证凭据。请设置 {PRIVATE_KEY_ENV} (或放置 {PRIVATE_KEY_FILE}), '
        '或者设置 QWEATHER_API_KEY。'
    )


def get_json(url: str, auth_headers: dict[str, str], timeout: int = 60, retries: int = 3):
    last_err: Exception | None = None
    for attempt in range(retries):
        req = urllib.request.Request(url)
        for k, v in auth_headers.items():
            req.add_header(k, v)
        req.add_header('Accept-Encoding', 'gzip')
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                d = r.read()
                if r.headers.get('Content-Encoding') == 'gzip':
                    d = gzip.decompress(d)
                return json.loads(d)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(2 ** attempt)
    raise last_err if last_err else RuntimeError(f'请求失败: {url}')


def hour_label(iso: str) -> tuple[str, int]:
    dt = datetime.fromisoformat(iso)
    return dt.strftime('%Y-%m-%d'), dt.hour


def get_anchor_date():
    now = now_bj()
    if now.hour >= ANCHOR_SHIFT_HOUR:
        now = now + timedelta(days=1)
    return now.date()


# ========== 数据获取 ==========
def fetch_hourly_forecast(auth_headers: dict[str, str], city_id: str) -> dict:
    """72h 逐小时预报 → {slot: {temp, wind(m/s), cloud(0~1), humidity(%), precip(mm)}}"""
    r = get_json(f'{API_HOST}/v7/weather/72h?location={city_id}', auth_headers)
    out = {}
    for h in r.get('hourly', []):
        date, hr = hour_label(h['fxTime'])
        out[f'{date} {hr:02d}'] = {
            'temp': float(h['temp']),
            'wind': float(h['windSpeed']) / 3.6,
            'cloud': float(h.get('cloud', 50)) / 100.0,
            'humidity': float(h.get('humidity', 60)),
            'precip': float(h.get('precip', 0)),
        }
    return out


def fetch_history_full(auth_headers: dict[str, str], city_id: str, date_str: str) -> tuple[dict, dict, list]:
    """历史逐小时完整响应 → (供需模型用 hourly 字典, weatherDaily 原始字典, weatherHourly 原始列表)"""
    r = get_json(f'{API_HOST}/v7/historical/weather?location={city_id}&date={date_str}', auth_headers)
    daily_raw = r.get('weatherDaily') or {}
    hourly_raw = r.get('weatherHourly') or []
    out = {}
    for h in hourly_raw:
        _, hr = hour_label(h['time'])
        out[hr] = {
            'temp': float(h['temp']),
            'wind': float(h['windSpeed']) / 3.6,
            'cloud': cloud_from_icon(h.get('icon')),
            'humidity': float(h.get('humidity', 60)),
            'precip': float(h.get('precip', 0)),
        }
    return out, daily_raw, hourly_raw


def fetch_solar_forecast(auth_headers: dict[str, str], lat: float, lon: float) -> dict[str, float]:
    """合肥专用: 太阳辐射预报 → {slot(北京时): ghi}"""
    try:
        r = get_json(f'{API_HOST}/solarradiation/v1/forecast/{lat}/{lon}', auth_headers, timeout=90)
    except Exception as e:
        print(f'    ⚠️ 太阳辐射接口失败: {e}')
        return {}
    out = {}
    for f in r.get('forecasts', []):
        d, hr = hour_label(f['forecastTime'].replace('Z', '+00:00'))
        dt = datetime.strptime(f'{d} {hr:02d}', '%Y-%m-%d %H') + timedelta(hours=8)
        out[dt.strftime('%Y-%m-%d %H')] = float(f['ghi']['value'])
    return out


# ========== 兼容旧接口: 单小时 V2 计算 ==========
def build_hour_final(hour: int, temp: float, wind: float, ghi: float, cap: dict, solar_src: str) -> dict:
    solar = calc_pv_output(cap['pv'], ghi, temp)
    wind_power = calc_wind_power(cap['wind'], wind)
    thermal = calc_thermal_power_v2(hour, capacity=cap['thermal'])
    load = calc_load_v2(cap['load'], temp, wind)
    supply = calc_supply(solar, wind_power, thermal)
    gap = calc_gap(supply, load)
    return {
        'hour': hour,
        'solar': round(solar, 1),
        'wind': round(wind_power, 1),
        'thermal': round(thermal, 1),
        'load': round(load, 1),
        'supply': round(supply, 1),
        'gap': round(gap, 1),
        'source': 'real',
        'solarSource': solar_src,
    }


def make_placeholder(hour: int) -> dict:
    return {
        'hour': hour, 'solar': 0, 'wind': 0, 'thermal': 0,
        'tieLine': 0, 'storage': 0,
        'load': 0, 'supply': 0, 'gap': 0,
        'sheddingMw': 0, 'curtailmentMw': 0, 'reserveRatio': 1.0,
        'source': 'placeholder', 'solarSource': None,
    }


def _risk_to_camel(risk: dict) -> dict:
    return {
        'riskScore': risk['risk_score'],
        'riskLevel': risk['risk_level'],
        'riskLabel': risk['risk_label'],
        'supplyRiskScore': risk['supply_risk_score'],
        'curtailRiskScore': risk['curtail_risk_score'],
        'dominantRisk': risk['dominant_risk'],
        'rCut': risk['r_cut'],
        'cutZone': risk['cut_zone'],
        'maxCutRatio': risk['max_cut_ratio'],
        'rNec': risk['r_nec'],
        'necZone': risk['nec_zone'],
        'curtRatio': risk['curt_ratio'],
        'minReserveRatio': risk['min_reserve_ratio'],
        'deficitHours': risk['deficit_hours'],
        'tightHours': risk['tight_hours'],
    }


def _carbon_to_camel(carbon: dict) -> dict:
    return {
        'greenGenMwh': carbon['green_gen_mwh'],
        'greenAbsorbedMwh': carbon['green_absorbed_mwh'],
        'curtailedMwh': carbon['curtailed_mwh'],
        'coalSavedTce': carbon['coal_saved_tce'],
        'co2AvoidedT': carbon['co2_avoided_t'],
        'co2LostCurtailmentT': carbon['co2_lost_curtailment_t'],
        'greenPenetrationPct': carbon['green_penetration_pct'],
    }


def _run_day_v3(day, city: dict, hour_inputs: list[dict | None]) -> tuple[list[dict], dict | None, dict | None]:
    """对单日 24 小时执行 V3 源-网-荷-储闭环调度 + ALARP 风险与双碳评估"""
    valid_hours = [hr for hr in range(24) if hour_inputs[hr] is not None]
    if not valid_hours:
        return [make_placeholder(hr) for hr in range(24)], None, None

    is_weekend = day.weekday() >= 5
    solars, winds, loads = [], [], []
    for hr in valid_hours:
        inp = hour_inputs[hr]
        assert inp is not None
        kw_pv = calc_pv_weather_factor(precip_mm=inp['precip'], temp_air=inp['temp'])
        solars.append(calc_pv_output(city['pv'], inp['poa'], inp['temp'], weather_factor=kw_pv))
        winds.append(calc_wind_power_calibrated(
            city['wind'], inp['wind'], temp_air=inp['temp'], precip_mm=inp['precip']
        ))
        loads.append(calc_load_calibrated(
            city['load'], inp['temp'], inp['wind'],
            hour=hr, humidity=inp['humidity'], city_name=city['name'], is_weekend=is_weekend,
        ))

    dispatch = dispatch_thermal_storage_24h(
        loads, solars, winds,
        thermal_capacity=city['thermal'],
        tie_line_mw=city['tie_line_mw'],
        storage_power_mw=city['storage_capacity'],
    )

    dispatch_by_hr = {valid_hours[idx]: rec for idx, rec in enumerate(dispatch)}
    final_hours = []
    for hr in range(24):
        inp = hour_inputs[hr]
        if inp is None or hr not in dispatch_by_hr:
            final_hours.append(make_placeholder(hr))
            continue
        rec = dispatch_by_hr[hr]
        final_hours.append({
            'hour': hr,
            'solar': rec['solar'],
            'wind': rec['wind'],
            'thermal': rec['thermal'],
            'tieLine': rec['tie_line'],
            'storage': rec['storage'],
            'load': rec['load'],
            'supply': rec['supply'],
            'gap': rec['gap'],
            'sheddingMw': rec['shedding_mw'],
            'curtailmentMw': rec['curtailment_mw'],
            'reserveRatio': rec['reserve_ratio'],
            'temp': round(inp['temp'], 1),
            'windSpeed': round(inp['wind'], 2),
            'humidity': round(inp['humidity'], 1),
            'source': inp['source'],
            'solarSource': inp['solarSource'],
        })

    risk = _risk_to_camel(evaluate_alarp_day_risk(dispatch))
    carbon = _carbon_to_camel(calc_carbon_metrics(dispatch))
    return final_hours, risk, carbon


def build_city_data(
    auth_headers: dict[str, str],
    city: dict,
    anchor,
    today_bj,
    old_days: list[dict] | None,
    existing_recent: dict[str, dict],
    generated_at: str,
    skip_paid_solar: bool = False,
) -> tuple[list[dict], list[dict], dict]:
    name = city['name']
    city_id = city['city_id']
    lat, lon = city['lat'], city['lon']
    use_real_irr = (name in REAL_IRRADIANCE_CITIES) and (not skip_paid_solar)

    forecast = fetch_hourly_forecast(auth_headers, city_id)
    solar = fetch_solar_forecast(auth_headers, lat, lon) if use_real_irr else {}

    if solar:
        try:
            saved_solar = archive_solar_forecasts(name, solar, generated_at)
            print(f'[辐照归档+{saved_solar}]', end=' ', flush=True)
        except Exception as e:
            print(f'    ⚠️ 辐照归档失败: {e}')

    target_history_dates = {
        (today_bj - timedelta(days=d)).strftime('%Y-%m-%d'): (today_bj - timedelta(days=d))
        for d in range(1, RECENT_HISTORY_DAYS + 1)
    }
    supply_past_dates = {
        (anchor - timedelta(days=d)).strftime('%Y-%m-%d'): (anchor - timedelta(days=d))
        for d in range(1, 4)
        if (anchor - timedelta(days=d)) < today_bj
    }

    fetch_dates = set(supply_past_dates.keys())
    for d_str in target_history_dates:
        if d_str not in existing_recent:
            fetch_dates.add(d_str)

    history: dict[str, dict] = {}
    recent_map = dict(existing_recent)

    for d_str in sorted(fetch_dates):
        yyyymmdd = d_str.replace('-', '')
        try:
            h_dict, daily_raw, hourly_raw = fetch_history_full(auth_headers, city_id, yyyymmdd)
            if d_str in supply_past_dates:
                history[d_str] = h_dict
            if daily_raw:
                summary = build_daily_weather_summary(daily_raw, hourly_raw)
                if summary['date']:
                    recent_map[summary['date']] = summary
                try:
                    archive_weather_history(
                        name, city_id, daily_raw, hourly_raw, cloud_from_icon, generated_at
                    )
                except Exception as e:
                    print(f'    ⚠️ 气象归档({d_str})失败: {e}')
        except Exception as e:
            print(f'    ⚠️ 历史({d_str})失败: {e}')

    valid_recent_dates = set(target_history_dates.keys())
    updated_recent = sorted(
        (v for k, v in recent_map.items() if k in valid_recent_dates),
        key=lambda x: x['date'],
    )

    old_map = {}
    for d in (old_days or []):
        old_map[d['date']] = {
            h['hour']: h for h in d.get('hours', [])
            if h.get('source') != 'placeholder'
        }

    # 昨日历史 (供冷启动时补齐今日已过时段以构建完整 24h 闭环调度)
    yest_str = (today_bj - timedelta(days=1)).strftime('%Y-%m-%d')
    yest_hist = history.get(yest_str, {})
    today_str = today_bj.strftime('%Y-%m-%d')
    first_fc_hr = None
    temp_shift = 0.0
    for hr in range(24):
        slot = f'{today_str} {hr:02d}'
        if slot in forecast and hr in yest_hist:
            first_fc_hr = hr
            temp_shift = forecast[slot]['temp'] - yest_hist[hr]['temp']
            break

    anchor_str = str(anchor)
    days_out = []

    for offset in range(-3, 3):
        day = anchor + timedelta(days=offset)
        date_str = day.strftime('%Y-%m-%d')
        day_src = 'past' if date_str < anchor_str else 'real'
        old_hours = old_map.get(date_str, {})

        hour_inputs: list[dict | None] = [None] * 24
        for hr in range(24):
            dt = datetime(day.year, day.month, day.day, hr)
            if offset < 0:
                hist = history.get(date_str, {})
                if hr in hist:
                    h = hist[hr]
                    poa = estimate_poa(lat, lon, dt, h['cloud'])
                    hour_inputs[hr] = {
                        'temp': h['temp'], 'wind': h['wind'],
                        'humidity': h['humidity'], 'precip': h['precip'],
                        'poa': poa, 'source': 'real', 'solarSource': 'estimated',
                    }
            else:
                slot = f'{date_str} {hr:02d}'
                if slot in forecast:
                    f = forecast[slot]
                    if slot in solar:
                        poa = ghi_to_poa(solar[slot], lat, lon, dt)
                        s_src = 'api'
                    else:
                        poa = estimate_poa(lat, lon, dt, f['cloud'])
                        s_src = 'estimated'
                    hour_inputs[hr] = {
                        'temp': f['temp'], 'wind': f['wind'],
                        'humidity': f['humidity'], 'precip': f['precip'],
                        'poa': poa, 'source': 'real', 'solarSource': s_src,
                    }
                elif hr in old_hours and 'temp' in old_hours[hr] and 'windSpeed' in old_hours[hr]:
                    oh = old_hours[hr]
                    poa = estimate_poa(lat, lon, dt, 0.45)
                    hour_inputs[hr] = {
                        'temp': float(oh['temp']),
                        'wind': float(oh['windSpeed']),
                        'humidity': float(oh.get('humidity', 60.0)),
                        'precip': 0.0,
                        'poa': poa,
                        'source': 'carried',
                        'solarSource': oh.get('solarSource') or 'estimated',
                    }
                elif date_str == today_str and yest_hist and hr in yest_hist and (first_fc_hr is None or hr < first_fc_hr):
                    yh = yest_hist[hr]
                    poa = estimate_poa(lat, lon, dt, yh['cloud'])
                    hour_inputs[hr] = {
                        'temp': yh['temp'] + temp_shift * 0.6,
                        'wind': yh['wind'],
                        'humidity': yh['humidity'],
                        'precip': yh['precip'],
                        'poa': poa,
                        'source': 'carried',
                        'solarSource': 'estimated',
                    }

        final_hours, risk, carbon = _run_day_v3(day, city, hour_inputs)
        days_out.append({
            'date': date_str,
            'source': day_src,
            'risk': risk,
            'carbon': carbon,
            'hours': final_hours,
        })

    # 汇总该城市预测窗口风险 (优先采用 today..future days, 兜底全部非空天)
    fc_days = [d for d in days_out if d['source'] == 'real' and d['risk'] is not None]
    if not fc_days:
        fc_days = [d for d in days_out if d['risk'] is not None]

    worst_day = max(fc_days, key=lambda d: d['risk']['riskScore']) if fc_days else None
    today_day = next((d for d in days_out if d['date'] == anchor_str and d['carbon'] is not None), None)
    if today_day is None and fc_days:
        today_day = fc_days[0]

    peak_gap = min(
        (h['gap'] for d in fc_days for h in d['hours'] if h['source'] != 'placeholder'),
        default=0.0,
    )
    city_summary = {
        'riskScore': worst_day['risk']['riskScore'] if worst_day else 3.0,
        'supplyRiskScore': worst_day['risk']['supplyRiskScore'] if worst_day else 3.0,
        'curtailRiskScore': worst_day['risk']['curtailRiskScore'] if worst_day else 0.0,
        'dominantRisk': worst_day['risk']['dominantRisk'] if worst_day else 'safe',
        'riskLevel': worst_day['risk']['riskLevel'] if worst_day else 'low',
        'riskLabel': worst_day['risk']['riskLabel'] if worst_day else '低风险',
        'cutZone': worst_day['risk']['cutZone'] if worst_day else 'low',
        'necZone': worst_day['risk']['necZone'] if worst_day else 'low',
        'maxCutRatio': max((d['risk']['maxCutRatio'] for d in fc_days), default=0.0),
        'curtRatio': max((d['risk']['curtRatio'] for d in fc_days), default=0.0),
        'minReserveRatio': min((d['risk']['minReserveRatio'] for d in fc_days), default=1.0),
        'worstDate': worst_day['date'] if worst_day else anchor_str,
        'peakGapMw': round(peak_gap, 1),
        'todayCoalSavedTce': today_day['carbon']['coalSavedTce'] if today_day else 0.0,
        'todayCo2AvoidedT': today_day['carbon']['co2AvoidedT'] if today_day else 0.0,
        'todayGreenPenetrationPct': today_day['carbon']['greenPenetrationPct'] if today_day else 0.0,
        'windowCo2AvoidedT': round(sum(d['carbon']['co2AvoidedT'] for d in fc_days if d['carbon']), 1),
    }

    return days_out, updated_recent, city_summary


def build_province_summary(result_cities: list[dict], anchor_str: str) -> dict:
    if not result_cities:
        return {}
    scores = [c['summary']['riskScore'] for c in result_cities]
    avg_score = round(sum(scores) / len(scores), 1)
    alert_count = sum(1 for c in result_cities if c['summary']['riskScore'] >= 60)
    watch_count = sum(1 for c in result_cities if c['summary']['riskScore'] >= 20)
    supply_warn = sum(1 for c in result_cities if c['summary']['dominantRisk'] == 'supply')
    curtail_warn = sum(1 for c in result_cities if c['summary']['dominantRisk'] == 'curtailment')

    today_green_mwh = 0.0
    today_load_mwh = 0.0
    today_coal = 0.0
    today_co2 = 0.0
    for c in result_cities:
        td = next((d for d in c['days'] if d['date'] == anchor_str and d.get('carbon')), None)
        if not td:
            td = next((d for d in c['days'] if d['source'] == 'real' and d.get('carbon')), None)
        if td and td.get('carbon'):
            today_green_mwh += td['carbon']['greenAbsorbedMwh']
            today_coal += td['carbon']['coalSavedTce']
            today_co2 += td['carbon']['co2AvoidedT']
            today_load_mwh += sum(h['load'] for h in td['hours'] if h['source'] != 'placeholder')

    return {
        'avgRiskScore': avg_score,
        'alertCityCount': alert_count,
        'watchCityCount': watch_count,
        'supplyWarnCount': supply_warn,
        'curtailWarnCount': curtail_warn,
        'todayCoalSavedTce': round(today_coal, 1),
        'todayCo2AvoidedT': round(today_co2, 1),
        'todayGreenPenetrationPct': round(today_green_mwh / max(1.0, today_load_mwh) * 100.0, 1),
    }


def main():
    parser = argparse.ArgumentParser(description='导出安徽省16市 V3 供需与 ALARP 双维风险数据')
    parser.add_argument('--skip-paid-solar', action='store_true', help='跳过合肥付费太阳辐射接口(使用 POA 估算)')
    args = parser.parse_args()

    anchor = get_anchor_date()
    auth_headers, auth_mode = make_auth_headers()

    now = now_bj()
    today_bj = now.date()
    generated_at = now.strftime('%Y-%m-%dT%H:%M:%S')

    print(f'运行时刻: {now.strftime("%Y-%m-%d %H:%M")} (北京时间)  认证模式: {auth_mode}')
    print(f'锚定日期: {anchor}   (供需窗口 {anchor - timedelta(days=3)} ~ {anchor + timedelta(days=2)})')
    print(f'历史气象窗口: {today_bj - timedelta(days=RECENT_HISTORY_DAYS)} ~ {today_bj - timedelta(days=1)}')
    if args.skip_paid_solar:
        print('辐照度模式: 全部 16 市使用 28° POA 云量估算 (--skip-paid-solar, 0 费用)\n')
    else:
        print(f'真实辐照城市: {", ".join(REAL_IRRADIANCE_CITIES)}\n')

    old_cities = {}
    if OUT_FILE.exists():
        try:
            old = json.loads(OUT_FILE.read_text(encoding='utf-8'))
            old_cities = {c['city']: c for c in old.get('cities', [])}
            print(f'已读入旧供需数据: {len(old_cities)} 市')
        except Exception as e:
            print(f'⚠️ 旧供需数据读取失败, 将全量重建: {e}')

    old_recent: dict[str, dict[str, dict]] = {}
    if RECENT_WEATHER_FILE.exists():
        try:
            old_w = json.loads(RECENT_WEATHER_FILE.read_text(encoding='utf-8'))
            for city_name, arr in old_w.get('cities', {}).items():
                old_recent[city_name] = {d['date']: d for d in arr if isinstance(d, dict) and d.get('date')}
            print(f'已读入旧10天历史气象: {len(old_recent)} 市\n')
        except Exception as e:
            print(f'⚠️ 旧10天历史气象读取失败, 将全量重建: {e}\n')
    else:
        print('')

    result_cities = []
    result_recent: dict[str, list[dict]] = {}

    for i, c in enumerate(CITIES):
        name = c['name']
        print(f'[{i+1}/{len(CITIES)}] {name} ...', end=' ', flush=True)
        try:
            info = city_info(name)
            city_ctx = {
                **info,
                'pv': info['pv_capacity'],
                'wind': info['wind_capacity'],
                'thermal': info['thermal_capacity'],
                'load': info['p_l0'],
            }

            days_out, updated_recent, summary = build_city_data(
                auth_headers,
                city_ctx,
                anchor,
                today_bj,
                old_cities.get(name, {}).get('days'),
                old_recent.get(name, {}),
                generated_at,
                skip_paid_solar=args.skip_paid_solar,
            )

            real_h = sum(1 for d in days_out for h in d['hours'] if h.get('source') == 'real')
            carr_h = sum(1 for d in days_out for h in d['hours'] if h.get('source') == 'carried')
            use_api = (name in REAL_IRRADIANCE_CITIES) and (not args.skip_paid_solar)
            print(f'✅ CRI={summary["riskScore"]:4.1f}({summary["riskLabel"]}·{summary["dominantRisk"]}) '
                  f'[实时{real_h}h/沿用{carr_h}h/10日{len(updated_recent)}d]')

            result_cities.append({
                'city': name,
                'zone': info['zone'],
                'irradianceSource': 'api' if use_api else 'estimated',
                'capacity': {
                    'pv': info['pv_capacity'],
                    'wind': info['wind_capacity'],
                    'thermal': info['thermal_capacity'],
                    'storage': info['storage_capacity'],
                    'tieLine': info['tie_line_mw'],
                    'baseLoad': info['p_l0'],
                },
                'summary': summary,
                'days': days_out,
            })
            result_recent[name] = updated_recent
        except Exception as e:
            print(f'❌ {e}')
            if name in old_cities:
                result_cities.append(old_cities[name])
                print('    ↳ 供需已沿用旧数据')
            if name in old_recent:
                result_recent[name] = sorted(old_recent[name].values(), key=lambda x: x['date'])

    province_summary = build_province_summary(result_cities, str(anchor))

    out = {
        'generatedAt': generated_at,
        'anchorDate': str(anchor),
        'modelVersion': 'V3-ALARP',
        'provinceSummary': province_summary,
        'cities': result_cities,
    }
    atomic_write_text(OUT_FILE, json.dumps(out, ensure_ascii=False, separators=(',', ':')))
    print(f'\n✅ 已写入 {OUT_FILE} (城市数: {len(result_cities)}, 大小: {OUT_FILE.stat().st_size / 1024:.1f} KB)')
    print(f'   全省摘要: 均分={province_summary.get("avgRiskScore")} | '
          f'关注(≥20)={province_summary.get("watchCityCount")} | '
          f'预警(≥60)={province_summary.get("alertCityCount")} | '
          f'单日节煤={province_summary.get("todayCoalSavedTce")} tce | '
          f'减碳={province_summary.get("todayCo2AvoidedT")} tCO₂ | '
          f'绿电占比={province_summary.get("todayGreenPenetrationPct")}%')

    recent_out = {
        'generatedAt': generated_at,
        'cities': result_recent,
    }
    atomic_write_text(RECENT_WEATHER_FILE, json.dumps(recent_out, ensure_ascii=False, separators=(',', ':')))
    print(f'✅ 已写入 {RECENT_WEATHER_FILE} (城市数: {len(result_recent)}, 大小: {RECENT_WEATHER_FILE.stat().st_size / 1024:.1f} KB)')

    try:
        changed, total = archive_supply_demand(result_cities, generated_at)
        print(f'✅ 已归档供需结果: 本次新增/更新 {changed} 行, 涉及月份共 {total} 行')
    except Exception as e:
        print(f'⚠️ 供需归档失败: {e}')


if __name__ == '__main__':
    main()

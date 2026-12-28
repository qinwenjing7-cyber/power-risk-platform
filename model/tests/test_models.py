"""
Unit tests for V3 power-risk physical models, city config, and CSV archiving.

Run with either:
  python -m unittest discover -s model/tests -v
  pytest model/tests -v
"""
import csv
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent.parent / 'src'
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from archive_manager import WEATHER_DAILY_FIELDS, upsert_csv
from config.cities import CITIES, city_info
from models.irradiance_model import cloud_attenuation, estimate_ghi, estimate_poa
from models.load_model import (
    CITY_TEMP_SENSITIVITY,
    DIURNAL_LOAD_PROFILE,
    calc_climate_load_multiplier,
    calc_load_calibrated,
)
from models.pv_model import (
    calc_gao_wen_coefficient,
    calc_pv_output_v2,
    calc_pv_weather_factor,
)
from models.supply_balance import (
    COAL_FACTOR_TCE_PER_MWH,
    CO2_FACTOR_T_PER_MWH,
    calc_carbon_metrics,
    evaluate_alarp_day_risk,
)
from models.thermal_model import dispatch_thermal_storage_24h
from models.wind_model import (
    calc_wind_env_factor,
    calc_wind_power_calibrated,
    correct_wind_height,
)


class TestIrradianceModel(unittest.TestCase):
    def test_nighttime_poa_zero(self):
        dt = datetime(2026, 6, 21, 2, 0)
        self.assertEqual(estimate_poa(31.82, 117.23, dt, 0.1), 0.0)

    def test_cloud_attenuation_monotonic(self):
        self.assertGreater(cloud_attenuation(0.0), cloud_attenuation(0.5))
        self.assertGreater(cloud_attenuation(0.5), cloud_attenuation(1.0))

    def test_winter_tilt_poa_exceeds_ghi_at_noon(self):
        dt = datetime(2026, 1, 15, 12, 0)
        ghi = estimate_ghi(31.82, 117.23, dt, 0.1)
        poa = estimate_poa(31.82, 117.23, dt, 0.1)
        self.assertGreater(poa, ghi)


class TestPVModel(unittest.TestCase):
    def test_high_temp_coefficient_monotonic(self):
        c30 = calc_gao_wen_coefficient({30: 30})
        c35 = calc_gao_wen_coefficient({35: 30})
        c40 = calc_gao_wen_coefficient({40: 30})
        self.assertGreater(c30, 0.0)
        self.assertLess(c30, c35)
        self.assertLess(c35, c40)

    def test_snow_weather_factor(self):
        self.assertEqual(calc_pv_weather_factor(precip_mm=3.0, temp_air=-1.0), 0.65)
        self.assertEqual(calc_pv_weather_factor(precip_mm=0.0, temp_air=25.0), 1.0)

    def test_pv_output_zero_at_night(self):
        self.assertEqual(calc_pv_output_v2(1000.0, 0.0, 25.0), 0.0)


class TestWindModel(unittest.TestCase):
    def test_height_speedup_ratio(self):
        ratio = correct_wind_height(1.0)
        self.assertAlmostEqual(ratio, 2.033, delta=0.02)

    def test_cut_in_rated_cut_out(self):
        self.assertEqual(calc_wind_power_calibrated(1000.0, 0.5), 0.0)
        rated = calc_wind_power_calibrated(1000.0, 6.0)
        self.assertAlmostEqual(rated, 900.0, delta=1.0)
        # 15 m/s * 2.033 > 25 m/s cut-out -> 0
        self.assertEqual(calc_wind_power_calibrated(1000.0, 15.0), 0.0)

    def test_icing_reduction(self):
        self.assertEqual(calc_wind_env_factor(temp_air=-3.0, v_hub=8.0, precip_mm=1.0), 0.72)


class TestLoadModel(unittest.TestCase):
    def test_diurnal_profile_mean_one(self):
        self.assertEqual(len(DIURNAL_LOAD_PROFILE), 24)
        self.assertAlmostEqual(sum(DIURNAL_LOAD_PROFILE) / 24.0, 1.0, places=4)

    def test_hefei_40c_peak_realistic(self):
        peak = calc_load_calibrated(7150.0, 40.0, wind_speed=2.0, hour=19, humidity=65.0, city_name='合肥市')
        self.assertGreaterEqual(peak, 12000.0)
        self.assertLessEqual(peak, 15500.0)

    def test_all_16_cities_in_sensitivity_table(self):
        for c in CITIES:
            self.assertIn(c['name'], CITY_TEMP_SENSITIVITY)
        self.assertGreater(calc_climate_load_multiplier(40.0, 65.0, 2.0, '合肥市'), 1.4)


class TestDispatchAndAlarp(unittest.TestCase):
    def test_closed_loop_energy_conservation(self):
        loads = [5000.0] * 24
        solars = [0.0 if h < 6 or h > 18 else 1500.0 for h in range(24)]
        winds = [400.0] * 24
        res = dispatch_thermal_storage_24h(
            loads, solars, winds,
            thermal_capacity=4800.0,
            tie_line_mw=2000.0,
            storage_power_mw=600.0,
        )
        self.assertEqual(len(res), 24)
        for r in res:
            lhs = r['solar'] + r['wind'] + r['thermal'] + r['tie_line'] + r['storage']
            self.assertAlmostEqual(lhs - r['load'], r['gap'], places=1)

    def test_alarp_dual_risk_and_carbon(self):
        safe_day = [
            {'solar': 500.0, 'wind': 200.0, 'load': 3000.0, 'shedding_mw': 0.0, 'curtailment_mw': 0.0, 'reserve_ratio': 0.30}
            for _ in range(24)
        ]
        deficit_day = [
            {'solar': 0.0, 'wind': 100.0, 'load': 5000.0, 'shedding_mw': 1200.0, 'curtailment_mw': 0.0, 'reserve_ratio': 0.0}
            for _ in range(24)
        ]
        curtail_day = [
            {'solar': 2000.0, 'wind': 1000.0, 'load': 2000.0, 'shedding_mw': 0.0, 'curtailment_mw': 600.0, 'reserve_ratio': 0.50}
            for _ in range(24)
        ]
        r_safe = evaluate_alarp_day_risk(safe_day)
        r_def = evaluate_alarp_day_risk(deficit_day)
        r_curt = evaluate_alarp_day_risk(curtail_day)

        self.assertEqual(r_safe['cut_zone'], 'low')
        self.assertEqual(r_safe['nec_zone'], 'low')
        self.assertEqual(r_def['dominant_risk'], 'supply')
        self.assertGreater(r_def['risk_score'], r_safe['risk_score'])
        self.assertEqual(r_curt['nec_zone'], 'high')
        self.assertEqual(r_curt['dominant_risk'], 'curtailment')

        carbon = calc_carbon_metrics(curtail_day)
        absorbed = (3000.0 - 600.0) * 24
        self.assertAlmostEqual(carbon['coal_saved_tce'], absorbed * COAL_FACTOR_TCE_PER_MWH, delta=1.0)
        self.assertAlmostEqual(carbon['co2_avoided_t'], absorbed * CO2_FACTOR_T_PER_MWH, delta=1.0)


class TestCitiesConfig(unittest.TestCase):
    def test_provincial_totals(self):
        self.assertEqual(len(CITIES), 16)
        self.assertAlmostEqual(sum(c['pv_capacity'] for c in CITIES), 51751.4, delta=10.0)
        self.assertAlmostEqual(sum(c['wind_capacity'] for c in CITIES), 12200.0, delta=10.0)
        self.assertAlmostEqual(sum(c['thermal_capacity'] for c in CITIES), 57200.0, delta=10.0)
        self.assertAlmostEqual(sum(c['storage_capacity'] for c in CITIES), 6200.0, delta=10.0)

    def test_unknown_city_raises(self):
        with self.assertRaises(KeyError):
            city_info('不存在市')


class TestArchiveManager(unittest.TestCase):
    def test_upsert_csv_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / '2026.csv'
            row1 = {k: '' for k in WEATHER_DAILY_FIELDS}
            row1.update({'date': '2026-12-27', 'city': '合肥市', 'temp_max': '10.0'})
            row2 = dict(row1)
            row2['temp_max'] = '12.5'

            c1, t1 = upsert_csv(csv_path, WEATHER_DAILY_FIELDS, [row1], ('date', 'city'))
            self.assertEqual((c1, t1), (1, 1))

            # Duplicate identical write -> 0 changed, still 1 row
            c2, t2 = upsert_csv(csv_path, WEATHER_DAILY_FIELDS, [row1], ('date', 'city'))
            self.assertEqual((c2, t2), (0, 1))

            # Updated value -> 1 changed, still 1 row
            c3, t3 = upsert_csv(csv_path, WEATHER_DAILY_FIELDS, [row2], ('date', 'city'))
            self.assertEqual((c3, t3), (1, 1))

            with csv_path.open('r', encoding='utf-8') as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['temp_max'], '12.5')


if __name__ == '__main__':
    unittest.main()

"""
安徽省 16 市电力供需基础参数配置 (V3 统计公报与导师报告 4.4 节对齐版)

总量对标《安徽省 2024–2025 国民经济和社会发展统计公报》及官方新闻:
  · 全省光伏装机: ~51.75 GW (合肥实测 4151.4 MW)
  · 全省风电装机: ~12.20 GW (皖北宿州/阜阳/亳州及滁州/六安富集)
  · 全省火电装机: ~57.20 GW (两淮淮南/淮北煤电外送基地支撑)
  · 全省抽蓄/新型储能功率: ~6.20 GW (大别山六安/宣城/安庆抽蓄基地)
  · 全省日均基荷: ~38.02 GW (按 2022 安徽 16 市官方用电占比守恒校准; 40°C 晚峰 ~68.6 GW, 对标 2025 实测 68.57 GW)

tie_line_mw 约定:
  > 0 表示负荷中心外来受电上限 (MW)
  < 0 表示能源外送基地基准外送计划 (MW)
"""

CITIES = [
    {'name': '合肥市',   'city_id': '101220101', 'lat': 31.82, 'lon': 117.23, 'zone': '皖江省会负荷中心',
     'pv_capacity': 4151.4, 'wind_capacity': 1350.0, 'thermal_capacity': 4800.0, 'storage_capacity': 600.0, 'tie_line_mw': 5800.0, 'p_l0': 6790.0},
    {'name': '芜湖市',   'city_id': '101220301', 'lat': 31.35, 'lon': 118.43, 'zone': '皖江制造负荷中心',
     'pv_capacity': 2900.0, 'wind_capacity':  480.0, 'thermal_capacity': 3400.0, 'storage_capacity': 300.0, 'tie_line_mw': 2500.0, 'p_l0': 3430.0},
    {'name': '马鞍山市', 'city_id': '101220501', 'lat': 31.67, 'lon': 118.51, 'zone': '皖江重工负荷中心',
     'pv_capacity': 1850.0, 'wind_capacity':  320.0, 'thermal_capacity': 2800.0, 'storage_capacity': 200.0, 'tie_line_mw': 2050.0, 'p_l0': 3390.0},
    {'name': '滁州市',   'city_id': '101221101', 'lat': 32.30, 'lon': 118.32, 'zone': '皖东制造与风光区',
     'pv_capacity': 4600.0, 'wind_capacity': 1350.0, 'thermal_capacity': 2400.0, 'storage_capacity': 380.0, 'tie_line_mw': 2650.0, 'p_l0': 3840.0},
    {'name': '阜阳市',   'city_id': '101220801', 'lat': 32.90, 'lon': 115.81, 'zone': '皖北负荷与风光大市',
     'pv_capacity': 5600.0, 'wind_capacity': 1450.0, 'thermal_capacity': 3400.0, 'storage_capacity': 350.0, 'tie_line_mw': 1200.0, 'p_l0': 2800.0},
    {'name': '宿州市',   'city_id': '101220701', 'lat': 33.65, 'lon': 116.98, 'zone': '皖北风光高渗透基地',
     'pv_capacity': 5400.0, 'wind_capacity': 1650.0, 'thermal_capacity': 2800.0, 'storage_capacity': 320.0, 'tie_line_mw': -300.0, 'p_l0': 1700.0},
    {'name': '亳州市',   'city_id': '101220901', 'lat': 33.85, 'lon': 115.78, 'zone': '皖北风光高渗透基地',
     'pv_capacity': 4800.0, 'wind_capacity': 1400.0, 'thermal_capacity': 2200.0, 'storage_capacity': 280.0, 'tie_line_mw':  200.0, 'p_l0': 1430.0},
    {'name': '蚌埠市',   'city_id': '101220201', 'lat': 32.92, 'lon': 117.39, 'zone': '皖北枢纽源荷均衡区',
     'pv_capacity': 3500.0, 'wind_capacity':  850.0, 'thermal_capacity': 2400.0, 'storage_capacity': 240.0, 'tie_line_mw':  700.0, 'p_l0': 1590.0},
    {'name': '淮南市',   'city_id': '101220401', 'lat': 32.63, 'lon': 117.00, 'zone': '两淮煤电外送基地',
     'pv_capacity': 3800.0, 'wind_capacity':  420.0, 'thermal_capacity': 14500.0,'storage_capacity': 300.0, 'tie_line_mw':-8200.0, 'p_l0': 1480.0},
    {'name': '淮北市',   'city_id': '101221201', 'lat': 33.95, 'lon': 116.80, 'zone': '两淮煤电外送基地',
     'pv_capacity': 2600.0, 'wind_capacity':  480.0, 'thermal_capacity': 6200.0, 'storage_capacity': 220.0, 'tie_line_mw':-2800.0, 'p_l0': 1200.0},
    {'name': '安庆市',   'city_id': '101220601', 'lat': 30.53, 'lon': 117.06, 'zone': '皖西南风光与抽蓄区',
     'pv_capacity': 3100.0, 'wind_capacity':  680.0, 'thermal_capacity': 2800.0, 'storage_capacity': 600.0, 'tie_line_mw':  600.0, 'p_l0': 2060.0},
    {'name': '六安市',   'city_id': '101221501', 'lat': 31.75, 'lon': 116.50, 'zone': '大别山抽蓄调节基地',
     'pv_capacity': 3400.0, 'wind_capacity':  780.0, 'thermal_capacity': 2200.0, 'storage_capacity': 950.0, 'tie_line_mw':  600.0, 'p_l0': 2140.0},
    {'name': '宣城市',   'city_id': '101221401', 'lat': 30.94, 'lon': 118.76, 'zone': '皖东南抽蓄调节基地',
     'pv_capacity': 2400.0, 'wind_capacity':  360.0, 'thermal_capacity': 2100.0, 'storage_capacity': 900.0, 'tie_line_mw': 1250.0, 'p_l0': 2520.0},
    {'name': '铜陵市',   'city_id': '101221301', 'lat': 30.93, 'lon': 117.81, 'zone': '沿江冶金电源支撑区',
     'pv_capacity': 1050.0, 'wind_capacity':  220.0, 'thermal_capacity': 2600.0, 'storage_capacity': 150.0, 'tie_line_mw':  200.0, 'p_l0': 1540.0},
    {'name': '池州市',   'city_id': '101221701', 'lat': 30.66, 'lon': 117.49, 'zone': '皖南沿江清洁能源区',
     'pv_capacity': 1650.0, 'wind_capacity':  280.0, 'thermal_capacity': 2000.0, 'storage_capacity': 250.0, 'tie_line_mw': -150.0, 'p_l0': 1410.0},
    {'name': '黄山市',   'city_id': '101221001', 'lat': 29.71, 'lon': 118.34, 'zone': '皖南生态低负荷区',
     'pv_capacity':  950.0, 'wind_capacity':  130.0, 'thermal_capacity':  600.0, 'storage_capacity': 160.0, 'tie_line_mw':  650.0, 'p_l0':  700.0},
]

# 向后兼容常量 (合肥基准)
BASE_PV = 4151.4
BASE_WIND = 1350.0
BASE_THERMAL = 4800.0
BASE_LOAD = 6790.0


def city_info(name: str = '合肥市') -> dict:
    """返回指定城市配置字典 (找不到时抛出 KeyError, 避免张冠李戴)"""
    for c in CITIES:
        if c['name'] == name:
            out = dict(c)
            out['scale'] = round(c['p_l0'] / BASE_LOAD, 3)
            return out
    raise KeyError(f'未知城市: {name}')


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    print(f"{'城市':<6} {'光伏':>7} {'风电':>6} {'火电':>7} {'储能':>6} {'联络线':>7} {'基荷':>6}  区域定位")
    print('-' * 74)
    tot = {'pv': 0.0, 'w': 0.0, 'th': 0.0, 'st': 0.0, 'tie': 0.0, 'l': 0.0}
    for c in CITIES:
        i = city_info(c['name'])
        tot['pv'] += i['pv_capacity']
        tot['w'] += i['wind_capacity']
        tot['th'] += i['thermal_capacity']
        tot['st'] += i['storage_capacity']
        tot['tie'] += i['tie_line_mw']
        tot['l'] += i['p_l0']
        print(f"{i['name']:<6} {i['pv_capacity']:>7.1f} {i['wind_capacity']:>6.0f} "
              f"{i['thermal_capacity']:>7.0f} {i['storage_capacity']:>6.0f} "
              f"{i['tie_line_mw']:>+7.0f} {i['p_l0']:>6.0f}  {i['zone']}")
    print('-' * 74)
    print(f"{'合计':<6} {tot['pv']/1000:>6.2f}G {tot['w']/1000:>5.2f}G "
          f"{tot['th']/1000:>6.2f}G {tot['st']/1000:>5.2f}G "
          f"{tot['tie']/1000:>+6.2f}G {tot['l']/1000:>5.2f}G")

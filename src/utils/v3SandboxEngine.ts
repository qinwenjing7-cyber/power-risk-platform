import type {
  AlarpZone,
  DayAlarpRisk,
  DayCarbonMetrics,
  DominantRisk,
  ProvinceSummary,
  RiskLevel,
  SupplyDemandAllData,
  SupplyDemandCity,
  SupplyDemandHour,
} from '../types';
import { scoreToRiskLevel } from './mockData';

// ========== 物理常量 (与 model/src/models/*.py V3 完全一致) ==========
const G_STC = 1000.0;
const T_STC = 25.0;
const BETA_T = -0.004;
const NOCT = 45.0;
const LOSS_PCT = 14.0;
const SOLAR_CONSTANT_W = 1098.0;
const SOLAR_EXTRA_W = 1367.0;
const EAST_LONGITUDE_STD = 120.0;
const DEFAULT_TILT_DEG = 28.0;
const DEFAULT_ALBEDO = 0.2;
const AEROSOL_TRANSMITTANCE = 0.82;

const HUB_HEIGHT_M = 120.0;
const REF_HEIGHT_M = 10.0;
const WIND_SHEAR_ALPHA = 0.24;
const SITING_SPEEDUP = 1.12;
const V_CUT_IN_LOW_WIND = 2.5;
const V_RATED_LOW_WIND = 10.2;
const V_CUT_OUT = 25.0;
const ARRAY_EFFICIENCY = 0.9;

const AVAILABILITY = 0.9;
const MAX_RAMP_RATIO = 0.3;

const CONTINGENCY_PROB = 5.98e-5;
const R_CUT_LOW = 2.39e-6;
const R_CUT_HIGH = 1.79e-5;
const R_NEC_LOW = 1.2e-6;
const R_NEC_HIGH = 5.98e-6;

export const COAL_FACTOR_TCE_PER_MWH = 0.302;
// 生态环境部&国家统计局公告（2024 年第 33 号）：2022 年全国电力平均碳排放因子 0.5366 tCO₂/MWh（等价于 0.5366 kgCO₂/kWh，保守基准；化石能源参考为 0.8325 tCO₂/MWh）
export const CO2_FACTOR_T_PER_MWH = 0.5366;

const DIURNAL_LOAD_PROFILE = [
  0.9733, 0.9234, 0.8937, 0.8629, 0.8462, 0.8406,
  0.8500, 0.8565, 0.9243, 0.9673, 1.0432, 1.0571,
  1.0848, 1.1105, 1.0989, 1.0812, 1.0799, 1.0411,
  1.0059, 1.0873, 1.1463, 1.1215, 1.0821, 1.0220,
];

const CITY_TEMP_SENSITIVITY: Record<string, number> = {
  淮北市: 5.614, 亳州市: 5.600, 宿州市: 5.330, 蚌埠市: 5.163,
  阜阳市: 5.093, 滁州市: 4.909, 淮南市: 4.813, 六安市: 4.715,
  合肥市: 4.531, 马鞍山市: 4.046, 芜湖市: 4.040, 宣城市: 3.951,
  黄山市: 3.913, 铜陵市: 3.880, 池州市: 3.873, 安庆市: 3.737,
};
const HEFEI_REF_SENSITIVITY = 4.531;

const CITY_COORDS: Record<string, [number, number]> = {
  合肥市: [31.82, 117.23],
  芜湖市: [31.35, 118.43],
  马鞍山市: [31.67, 118.51],
  滁州市: [32.30, 118.32],
  阜阳市: [32.90, 115.81],
  宿州市: [33.65, 116.98],
  亳州市: [33.85, 115.78],
  蚌埠市: [32.92, 117.39],
  淮南市: [32.63, 117.00],
  淮北市: [33.95, 116.80],
  安庆市: [30.53, 117.06],
  六安市: [31.75, 116.50],
  宣城市: [30.94, 118.76],
  铜陵市: [30.93, 117.81],
  池州市: [30.66, 117.49],
  黄山市: [29.71, 118.34],
};

// ========== 沙盘类型与预设 ==========
export type ScenarioPresetId =
  | 'live'
  | 'heatwave'
  | 'coldwave'
  | 'typhoon'
  | 'plumrain'
  | 'springboom';

export interface SandboxWeatherParams {
  presetId: Exclude<ScenarioPresetId, 'live'>;
  month: number;
  day: number;
  tempMax: number;
  wind10m: number;
  cloudPct: number;
  humidity: number;
  precipMm: number;
  galeCutout: boolean;
  dateLabel: string;
}

export interface LowCarbonControls {
  demandResponse: boolean;
  deepPeakShaving: boolean;
  gridStorageBoost: boolean;
}

export const DEFAULT_CONTROLS: LowCarbonControls = {
  demandResponse: false,
  deepPeakShaving: false,
  gridStorageBoost: false,
};

export interface ScenarioPresetMeta {
  id: ScenarioPresetId;
  label: string;
  shortDesc: string;
  params?: SandboxWeatherParams;
}

export const SCENARIO_PRESETS: ScenarioPresetMeta[] = [
  { id: 'live', label: '实时预报', shortDesc: '当前真实气象滚动窗口' },
  {
    id: 'heatwave',
    label: '41°C 高温热浪',
    shortDesc: '夏峰空调满载 · 晚峰保供大考',
    params: {
      presetId: 'heatwave',
      month: 8,
      day: 10,
      tempMax: 41.0,
      wind10m: 1.3,
      cloudPct: 12,
      humidity: 66,
      precipMm: 0,
      galeCutout: false,
      dateLabel: '极端高温典型日',
    },
  },
  {
    id: 'coldwave',
    label: '-6°C 寒潮覆冰',
    shortDesc: '低温采暖激增 · 风机覆冰折减',
    params: {
      presetId: 'coldwave',
      month: 1,
      day: 20,
      tempMax: -3.5,
      wind10m: 3.5,
      cloudPct: 88,
      humidity: 82,
      precipMm: 3.0,
      galeCutout: false,
      dateLabel: '寒潮覆冰典型日',
    },
  },
  {
    id: 'typhoon',
    label: '台风强风切出',
    shortDesc: '暴雨骤降光伏 · 强风切出停机',
    params: {
      presetId: 'typhoon',
      month: 8,
      day: 25,
      tempMax: 28.0,
      wind10m: 12.6,
      cloudPct: 95,
      humidity: 92,
      precipMm: 22.0,
      galeCutout: true,
      dateLabel: '台风冲击典型日',
    },
  },
  {
    id: 'plumrain',
    label: '梅雨连续阴雨',
    shortDesc: '高湿闷热低光 · 持续弱风光',
    params: {
      presetId: 'plumrain',
      month: 6,
      day: 25,
      tempMax: 27.5,
      wind10m: 2.3,
      cloudPct: 94,
      humidity: 92,
      precipMm: 16.0,
      galeCutout: false,
      dateLabel: '梅雨连阴典型日',
    },
  },
  {
    id: 'springboom',
    label: '春季风光大发',
    shortDesc: '风光高出力 · 午间消纳大考',
    params: {
      presetId: 'springboom',
      month: 4,
      day: 15,
      tempMax: 20.0,
      wind10m: 5.5,
      cloudPct: 8,
      humidity: 50,
      precipMm: 0,
      galeCutout: false,
      dateLabel: '春季风光大发典型日',
    },
  },
];

// ========== 物理公式 (TS 版) ==========
function degToRad(d: number): number {
  return (d * Math.PI) / 180;
}

function dayOfYear(month: number, day: number): number {
  const start = new Date(2026, 0, 0).getTime();
  const curr = new Date(2026, month - 1, day).getTime();
  return Math.round((curr - start) / 86_400_000);
}

function solarGeometry(lat: number, lon: number, month: number, day: number, hour: number) {
  const n = dayOfYear(month, day);
  const declDeg = 23.45 * Math.sin(degToRad((360 * (284 + n)) / 365));
  const b = degToRad((360 * (n - 81)) / 364);
  const eotMin = 9.87 * Math.sin(2 * b) - 7.53 * Math.cos(b) - 1.5 * Math.sin(b);
  const solarTime = hour + (lon - EAST_LONGITUDE_STD) / 15 + eotMin / 60;
  const haDeg = (solarTime - 12) * 15;

  const latR = degToRad(lat);
  const declR = degToRad(declDeg);
  const haR = degToRad(haDeg);
  const sinH = Math.sin(latR) * Math.sin(declR) + Math.cos(latR) * Math.cos(declR) * Math.cos(haR);
  const elevDeg = (Math.asin(Math.max(-1, Math.min(1, sinH))) * 180) / Math.PI;
  return { n, declDeg, haDeg, elevDeg };
}

function estimatePoa(
  lat: number,
  lon: number,
  month: number,
  day: number,
  hour: number,
  cloudFrac: number,
): number {
  const { n, declDeg, haDeg, elevDeg } = solarGeometry(lat, lon, month, day, hour);
  if (elevDeg <= 0) return 0;
  const cosZ = Math.cos(degToRad(90 - elevDeg));
  if (cosZ <= 0.01) return 0;
  const c = Math.max(0, Math.min(1, cloudFrac));
  const ghi =
    SOLAR_CONSTANT_W * cosZ * Math.exp(-0.059 / cosZ) * AEROSOL_TRANSMITTANCE * (1 - 0.75 * c ** 3.4);
  if (ghi <= 0 || elevDeg <= 2) return Math.max(0, ghi);

  const latEffR = degToRad(lat - DEFAULT_TILT_DEG);
  const declR = degToRad(declDeg);
  const haR = degToRad(haDeg);
  const cosThetaI = Math.max(
    0,
    Math.sin(latEffR) * Math.sin(declR) + Math.cos(latEffR) * Math.cos(declR) * Math.cos(haR),
  );
  const rb = Math.min(2.8, cosThetaI / Math.max(0.08, cosZ));
  const iExt = SOLAR_EXTRA_W * (1 + 0.033 * Math.cos(degToRad((360 * n) / 365))) * cosZ;
  const kt = Math.min(1, Math.max(0, ghi / Math.max(1, iExt)));
  const fd =
    kt <= 0.22
      ? 1 - 0.09 * kt
      : kt <= 0.8
        ? 0.9511 - 0.1604 * kt + 4.388 * kt ** 2 - 16.638 * kt ** 3 + 12.336 * kt ** 4
        : 0.165;
  const gb = (1 - fd) * ghi;
  const gd = fd * ghi;
  const ai = Math.min(1, Math.max(0, gb / Math.max(1, iExt)));
  const cosBeta = Math.cos(degToRad(DEFAULT_TILT_DEG));
  return Math.max(
    0,
    gb * rb + gd * (ai * rb + (1 - ai) * ((1 + cosBeta) / 2)) + ghi * DEFAULT_ALBEDO * ((1 - cosBeta) / 2),
  );
}

function calcPvWeatherFactor(precipMm: number, tempAir: number): number {
  if (tempAir <= 0 && precipMm >= 2) return 0.65;
  if (precipMm >= 15) return 0.9;
  return 1.0;
}

function calcPvOutput(pStc: number, poa: number, tempAir: number, precipMm: number): number {
  if (poa <= 0 || pStc <= 0) return 0;
  const tCell = tempAir + (NOCT - 20) * (poa / 800);
  const etaPv = tCell <= T_STC ? 1 : Math.max(0, 1 + BETA_T * (tCell - T_STC));
  const partLoad = 1 - 0.12 * Math.exp(-poa / 120);
  return pStc * etaPv * (poa / G_STC) * (1 - LOSS_PCT / 100) * partLoad * calcPvWeatherFactor(precipMm, tempAir);
}

function calcWindPowerCalibrated(pWt: number, wind10m: number, tempAir: number, precipMm: number): number {
  if (wind10m <= 0 || pWt <= 0) return 0;
  const vHub = wind10m * (HUB_HEIGHT_M / REF_HEIGHT_M) ** WIND_SHEAR_ALPHA * SITING_SPEEDUP;
  if (vHub > V_CUT_OUT) return 0;
  const rhoRatio = Math.max(0.5, Math.min(1.3, 288.15 / (tempAir + 273.15)));
  const vEff = vHub * Math.cbrt(rhoRatio);
  let base = 0;
  if (vEff > V_CUT_IN_LOW_WIND) {
    base =
      vEff >= V_RATED_LOW_WIND
        ? pWt
        : (pWt * (vEff ** 3 - V_CUT_IN_LOW_WIND ** 3)) /
          (V_RATED_LOW_WIND ** 3 - V_CUT_IN_LOW_WIND ** 3);
  }
  let kIce = 1;
  if (tempAir <= -2 && precipMm > 0.2) kIce = 0.72;
  else if (tempAir <= -4) kIce = 0.85;
  const kGale =
    vHub > 22 && vHub <= V_CUT_OUT ? 1 - 0.65 * ((vHub - 22) / (V_CUT_OUT - 22)) : 1;
  return base * ARRAY_EFFICIENCY * kIce * kGale;
}

function calcLoadCalibrated(
  pL0: number,
  temp: number,
  wind10m: number,
  hour: number,
  humidity: number,
  cityName: string,
): number {
  const sCity = (CITY_TEMP_SENSITIVITY[cityName] ?? HEFEI_REF_SENSITIVITY) / HEFEI_REF_SENSITIVITY;
  const cityScale = 0.5 + 0.5 * sCity;
  let tEff = temp;
  if (temp > 24) tEff = temp + 0.055 * Math.max(0, humidity - 55) - 0.15 * Math.max(0, wind10m - 2);
  else if (temp < 12) tEff = temp - 0.25 * Math.max(0, wind10m - 1);

  let deltaCool = 0;
  let deltaHeat = 0;
  if (tEff > 24) deltaCool = 0.76 * cityScale * Math.tanh(((tEff - 24) / 9.8) ** 1.35);
  else if (tEff < 10) deltaHeat = 0.60 * cityScale * Math.tanh(((10 - tEff) / 9.8) ** 1.3);

  return pL0 * DIURNAL_LOAD_PROFILE[hour % 24] * (1 + deltaCool + deltaHeat);
}

function round1(n: number): number {
  return Math.round(n * 10) / 10;
}

function riskLabelOf(level: RiskLevel): string {
  const map: Record<RiskLevel, string> = {
    low: '低风险',
    moderate: '较低风险',
    medium: '中等风险',
    high: '高风险',
    critical: '极高风险',
  };
  return map[level];
}

function evalDayRisk(hours: SupplyDemandHour[]): DayAlarpRisk {
  const maxCutRatio = Math.max(
    ...hours.map((h) => (h.sheddingMw ?? 0) / Math.max(1, h.load)),
    0,
  );
  const rCut = CONTINGENCY_PROB * maxCutRatio;
  const cutZone: AlarpZone = rCut > R_CUT_HIGH ? 'high' : rCut >= R_CUT_LOW ? 'alarp' : 'low';

  const totalRe = hours.reduce((s, h) => s + h.solar + h.wind, 0);
  const totalCurt = hours.reduce((s, h) => s + (h.curtailmentMw ?? 0), 0);
  const curtRatio = totalRe > 0 ? totalCurt / Math.max(1, totalRe) : 0;
  const rNec = CONTINGENCY_PROB * curtRatio;
  const necZone: AlarpZone = rNec > R_NEC_HIGH ? 'high' : rNec >= R_NEC_LOW ? 'alarp' : 'low';

  const deficitHours = hours.filter((h) => (h.sheddingMw ?? 0) > 1).length;
  const tightHours = hours.filter((h) => (h.reserveRatio ?? 1) < 0.08).length;
  const minReserveRatio = Math.min(...hours.map((h) => h.reserveRatio ?? 1), 1);

  const compReserve = Math.max(0, (0.15 - minReserveRatio) / 0.15) * 32;
  const compCut = Math.min(54, (maxCutRatio / 0.25) * 54);
  const compDur = Math.min(14, deficitHours * 2.5);
  const supplyRiskScore = round1(Math.min(98, compReserve + compCut + compDur));

  const curtailRaw =
    curtRatio < 0.02
      ? (curtRatio / 0.02) * 18
      : curtRatio < 0.1
        ? 20 + ((curtRatio - 0.02) / 0.08) * 42
        : Math.min(82, 62 + ((curtRatio - 0.1) / 0.2) * 20);
  const curtailRiskScore = round1(curtailRaw);

  const riskScore = round1(Math.min(98, Math.max(3, supplyRiskScore, curtailRiskScore)));
  const riskLevel = scoreToRiskLevel(riskScore);
  const dominantRisk: DominantRisk =
    supplyRiskScore >= curtailRiskScore && supplyRiskScore >= 20
      ? 'supply'
      : curtailRiskScore >= 20
        ? 'curtailment'
        : 'safe';

  return {
    riskScore,
    riskLevel,
    riskLabel: riskLabelOf(riskLevel),
    supplyRiskScore,
    curtailRiskScore,
    dominantRisk,
    rCut,
    cutZone,
    maxCutRatio: Math.round(maxCutRatio * 10000) / 10000,
    rNec,
    necZone,
    curtRatio: Math.round(curtRatio * 10000) / 10000,
    minReserveRatio: Math.round(minReserveRatio * 10000) / 10000,
    deficitHours,
    tightHours,
  };
}

function evalDayCarbon(hours: SupplyDemandHour[]): DayCarbonMetrics {
  const greenGen = hours.reduce((s, h) => s + h.solar + h.wind, 0);
  const curtailed = hours.reduce((s, h) => s + (h.curtailmentMw ?? 0), 0);
  const absorbed = Math.max(0, greenGen - curtailed);
  const totalLoad = hours.reduce((s, h) => s + h.load, 0);
  return {
    greenGenMwh: round1(greenGen),
    greenAbsorbedMwh: round1(absorbed),
    curtailedMwh: round1(curtailed),
    coalSavedTce: round1(absorbed * COAL_FACTOR_TCE_PER_MWH),
    co2AvoidedT: round1(absorbed * CO2_FACTOR_T_PER_MWH),
    co2LostCurtailmentT: round1(curtailed * CO2_FACTOR_T_PER_MWH),
    greenPenetrationPct: round1(totalLoad > 0 ? (absorbed / totalLoad) * 100 : 0),
  };
}

function runSingleCitySim(
  baseCity: SupplyDemandCity,
  params: SandboxWeatherParams,
  controls: LowCarbonControls,
): { city: SupplyDemandCity; demandSavedMwh: number; sheddingMwh: number; curtailMwh: number } {
  const [lat, lon] = CITY_COORDS[baseCity.city] ?? [31.82, 117.23];
  const latOffset = lat - 31.82;
  const isWinter = params.month <= 2 || params.month === 12;
  const isSummer = params.month >= 6 && params.month <= 9;

  const localTempMax =
    params.tempMax +
    (isWinter ? -0.65 * latOffset : isSummer && lat < 32.2 ? 0.45 : -0.15 * Math.max(0, latOffset));
  const localWindBase = params.wind10m * (isWinter ? 1 + 0.04 * latOffset : 1 + 0.02 * latOffset);
  const cloudFrac = params.cloudPct / 100;

  const baseLoad = baseCity.capacity.baseLoad ?? 3000;
  const baseTie = baseCity.capacity.tieLine ?? 0;
  const baseStorage = baseCity.capacity.storage ?? 0;

  const availability = controls.deepPeakShaving ? 0.95 : AVAILABILITY;
  const minTechRatio = controls.deepPeakShaving ? 0.30 : 0.45;
  const rampRatio = controls.deepPeakShaving ? 0.42 : MAX_RAMP_RATIO;
  const storagePower = controls.gridStorageBoost ? baseStorage * 1.5 : baseStorage;
  const storageEnergy = storagePower * 2;
  const tieLimit =
    controls.gridStorageBoost && baseTie > 0 ? baseTie * 1.15 : baseTie;

  const solars: number[] = [];
  const winds: number[] = [];
  const loads: number[] = [];
  const temps: number[] = [];
  const windArr: number[] = [];
  let demandSavedMwh = 0;

  for (let h = 0; h < 24; h++) {
    const temp = localTempMax - 4 + 4 * Math.cos(((h - 15) * Math.PI) / 12);
    const windGaleMul = params.galeCutout && h >= 12 && h <= 16 ? 1.22 : 1.0;
    const wind10 = Math.max(0.2, localWindBase * windGaleMul);
    const poa = estimatePoa(lat, lon, params.month, params.day, h, cloudFrac);

    const pv = calcPvOutput(baseCity.capacity.pv, poa, temp, params.precipMm);
    const w = calcWindPowerCalibrated(baseCity.capacity.wind, wind10, temp, params.precipMm);
    const rawLoad = calcLoadCalibrated(baseLoad, temp, wind10, h, params.humidity, baseCity.city);

    const isPeak = (h >= 11 && h <= 14) || (h >= 18 && h <= 22);
    const drCut = controls.demandResponse && isPeak ? rawLoad * 0.1 : 0;
    demandSavedMwh += drCut;

    temps.push(temp);
    windArr.push(wind10);
    solars.push(pv);
    winds.push(w);
    loads.push(Math.max(0, rawLoad - drCut));
  }

  // 闭环源-网-荷-储 24h 调度
  const pMax = baseCity.capacity.thermal * availability;
  const pMin = pMax * minTechRatio;
  const rampMax = pMax * rampRatio;
  const eff = 0.92;
  let soc = 0.5 * storageEnergy;
  const avgLoad = loads.reduce((s, v) => s + v, 0) / 24;
  let prevTh = Math.min(pMax, Math.max(pMin, loads[0] - solars[0] - winds[0] - tieLimit));

  const hours: SupplyDemandHour[] = [];
  let totalShedding = 0;
  let totalCurtail = 0;

  for (let t = 0; t < 24; t++) {
    const loadT = loads[t];
    const pvT = solars[t];
    const wT = winds[t];

    let tieT = tieLimit;
    if (tieLimit > 0) {
      tieT = Math.min(tieLimit, Math.max(tieLimit * 0.5, loadT - pvT - wT - pMin));
    } else if (tieLimit < 0) {
      const exportFactor = Math.min(1.05, Math.max(0.65, 0.65 + 0.35 * (loadT / Math.max(1, avgLoad))));
      tieT = tieLimit * exportFactor;
    }

    const netLoad = loadT - pvT - wT - tieT;
    const targetTh = Math.min(pMax, Math.max(pMin, netLoad));
    const thT = Math.min(pMax, Math.max(pMin, Math.min(prevTh + rampMax, Math.max(prevTh - rampMax, targetTh))));
    prevTh = thT;

    const rawBal = pvT + wT + tieT + thT - loadT;
    let storageP = 0;
    let shedding = 0;
    let curtail = 0;

    if (rawBal > 0) {
      if (storagePower > 0 && storageEnergy > 0) {
        const ch = Math.min(rawBal, storagePower, (storageEnergy - soc) / eff);
        soc += ch * eff;
        storageP = -ch;
        curtail = Math.max(0, rawBal - ch);
      } else {
        curtail = rawBal;
      }
    } else if (rawBal < 0) {
      if (storagePower > 0 && storageEnergy > 0) {
        const dis = Math.min(-rawBal, storagePower, soc * eff);
        soc -= dis / eff;
        storageP = dis;
        shedding = Math.max(0, -rawBal - dis);
      } else {
        shedding = -rawBal;
      }
    }

    totalShedding += shedding;
    totalCurtail += curtail;

    const supplyT = pvT + wT + tieT + thT + Math.max(0, storageP) - curtail;
    const gapT = pvT + wT + tieT + thT + storageP - loadT;
    const availDis = storagePower > 0 ? Math.min(storagePower, soc * eff) : 0;
    const reserveRatio = loadT > 0 ? (pMax - thT + availDis) / loadT : 1;

    hours.push({
      hour: t,
      solar: round1(pvT),
      wind: round1(wT),
      thermal: round1(thT),
      tieLine: round1(tieT),
      storage: round1(storageP),
      load: round1(loadT),
      supply: round1(supplyT),
      gap: round1(gapT),
      sheddingMw: round1(shedding),
      curtailmentMw: round1(curtail),
      reserveRatio: Math.round(reserveRatio * 10000) / 10000,
      temp: round1(temps[t]),
      windSpeed: Math.round(windArr[t] * 100) / 100,
      humidity: round1(params.humidity),
      source: 'real',
      solarSource: 'estimated',
    });
  }

  const risk = evalDayRisk(hours);
  const carbon = evalDayCarbon(hours);
  const simDate = `2026-${String(params.month).padStart(2, '0')}-${String(params.day).padStart(2, '0')}`;
  const peakGapMw = Math.min(...hours.map((h) => h.gap), 0);

  return {
    city: {
      city: baseCity.city,
      zone: baseCity.zone,
      irradianceSource: 'estimated',
      capacity: {
        ...baseCity.capacity,
        storage: round1(storagePower),
        tieLine: round1(tieLimit),
      },
      summary: {
        riskScore: risk.riskScore,
        supplyRiskScore: risk.supplyRiskScore,
        curtailRiskScore: risk.curtailRiskScore,
        dominantRisk: risk.dominantRisk,
        riskLevel: risk.riskLevel,
        riskLabel: risk.riskLabel,
        cutZone: risk.cutZone,
        necZone: risk.necZone,
        maxCutRatio: risk.maxCutRatio,
        curtRatio: risk.curtRatio,
        minReserveRatio: risk.minReserveRatio,
        worstDate: simDate,
        peakGapMw: round1(peakGapMw),
        todayCoalSavedTce: carbon.coalSavedTce,
        todayCo2AvoidedT: carbon.co2AvoidedT,
        todayGreenPenetrationPct: carbon.greenPenetrationPct,
        windowCo2AvoidedT: carbon.co2AvoidedT,
      },
      days: [
        {
          date: simDate,
          source: 'real',
          risk,
          carbon,
          hours,
        },
      ],
    },
    demandSavedMwh,
    sheddingMwh: totalShedding,
    curtailMwh: totalCurtail,
  };
}

function buildProvinceSummary(cities: SupplyDemandCity[]): ProvinceSummary {
  const avg = cities.reduce((s, c) => s + (c.summary?.riskScore ?? 3), 0) / Math.max(1, cities.length);
  const alertCount = cities.filter((c) => (c.summary?.riskScore ?? 0) >= 60).length;
  const watchCount = cities.filter((c) => (c.summary?.riskScore ?? 0) >= 20).length;
  const supplyWarnCount = cities.filter((c) => c.summary?.dominantRisk === 'supply').length;
  const curtailWarnCount = cities.filter((c) => c.summary?.dominantRisk === 'curtailment').length;
  const todayCoal = cities.reduce((s, c) => s + (c.summary?.todayCoalSavedTce ?? 0), 0);
  const todayCo2 = cities.reduce((s, c) => s + (c.summary?.todayCo2AvoidedT ?? 0), 0);
  const greenMwh = cities.reduce((s, c) => s + (c.days[0]?.carbon?.greenAbsorbedMwh ?? 0), 0);
  const loadMwh = cities.reduce(
    (s, c) => s + (c.days[0]?.hours.reduce((hs, h) => hs + h.load, 0) ?? 0),
    0,
  );
  return {
    avgRiskScore: round1(avg),
    alertCityCount: alertCount,
    watchCityCount: watchCount,
    supplyWarnCount,
    curtailWarnCount,
    todayCoalSavedTce: round1(todayCoal),
    todayCo2AvoidedT: round1(todayCo2),
    todayGreenPenetrationPct: round1(loadMwh > 0 ? (greenMwh / loadMwh) * 100 : 0),
  };
}

export interface CityControlDelta {
  scoreBefore: number;
  scoreAfter: number;
  reducedSheddingMwh: number;
  reducedCurtailMwh: number;
  demandSavedMwh: number;
  extraCoalSavedTce: number;
  extraCo2ReducedT: number;
}

export interface ScenarioSimulationResult {
  activeData: SupplyDemandAllData;
  uncontrolledData: SupplyDemandAllData;
  comparison: {
    avgScoreBefore: number;
    avgScoreAfter: number;
    provincialReducedSheddingMwh: number;
    provincialReducedCurtailMwh: number;
    provincialDemandSavedMwh: number;
    provincialExtraCoalSavedTce: number;
    provincialExtraCo2ReducedT: number;
    byCity: Record<string, CityControlDelta>;
  };
}

export function simulateScenarioComparison(
  baseData: SupplyDemandAllData,
  params: SandboxWeatherParams,
  controls: LowCarbonControls,
): ScenarioSimulationResult {
  const baseRuns = baseData.cities.map((c) => runSingleCitySim(c, params, DEFAULT_CONTROLS));
  const activeRuns = baseData.cities.map((c) => runSingleCitySim(c, params, controls));

  const uncontrolledCities = baseRuns.map((r) => r.city);
  const activeCities = activeRuns.map((r) => r.city);

  const byCity: Record<string, CityControlDelta> = {};
  let sumRedShed = 0;
  let sumRedCurt = 0;
  let sumDemandSaved = 0;

  for (let i = 0; i < baseData.cities.length; i++) {
    const b = baseRuns[i];
    const a = activeRuns[i];
    const redShed = Math.max(0, b.sheddingMwh - a.sheddingMwh);
    const redCurt = Math.max(0, b.curtailMwh - a.curtailMwh);
    const drSaved = a.demandSavedMwh;
    const effectiveGreenSaved = redCurt + drSaved;

    byCity[a.city.city] = {
      scoreBefore: b.city.summary?.riskScore ?? 3,
      scoreAfter: a.city.summary?.riskScore ?? 3,
      reducedSheddingMwh: round1(redShed),
      reducedCurtailMwh: round1(redCurt),
      demandSavedMwh: round1(drSaved),
      extraCoalSavedTce: round1(effectiveGreenSaved * COAL_FACTOR_TCE_PER_MWH),
      extraCo2ReducedT: round1(effectiveGreenSaved * CO2_FACTOR_T_PER_MWH),
    };

    sumRedShed += redShed;
    sumRedCurt += redCurt;
    sumDemandSaved += drSaved;
  }

  const simDate = `2026-${String(params.month).padStart(2, '0')}-${String(params.day).padStart(2, '0')}`;
  const provBefore = buildProvinceSummary(uncontrolledCities);
  const provAfter = buildProvinceSummary(activeCities);
  const totalGreenEnergyBenefit = sumRedCurt + sumDemandSaved;

  return {
    uncontrolledData: {
      generatedAt: baseData.generatedAt,
      anchorDate: simDate,
      modelVersion: 'V3-SANDBOX',
      provinceSummary: provBefore,
      cities: uncontrolledCities,
    },
    activeData: {
      generatedAt: baseData.generatedAt,
      anchorDate: simDate,
      modelVersion: 'V3-SANDBOX',
      provinceSummary: provAfter,
      cities: activeCities,
    },
    comparison: {
      avgScoreBefore: provBefore.avgRiskScore,
      avgScoreAfter: provAfter.avgRiskScore,
      provincialReducedSheddingMwh: round1(sumRedShed),
      provincialReducedCurtailMwh: round1(sumRedCurt),
      provincialDemandSavedMwh: round1(sumDemandSaved),
      provincialExtraCoalSavedTce: round1(totalGreenEnergyBenefit * COAL_FACTOR_TCE_PER_MWH),
      provincialExtraCo2ReducedT: round1(totalGreenEnergyBenefit * CO2_FACTOR_T_PER_MWH),
      byCity,
    },
  };
}

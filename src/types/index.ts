/* ===== Power supply & weather types ===== */

export interface WeatherData {
  city: string;
  temperature: number;
  humidity: number;
  windSpeed: number;
  precipitation: number;
  condition: string;
  updateTime: string;
}

export interface WeatherHistory {
  city: string;
  records: {
    date: string;
    avgTemp: number;
    maxTemp: number;
    minTemp: number;
    precipitation: number;
  }[];
}

export interface PowerStructure {
  city: string;
  thermal: number;
  hydro: number;
  wind: number;
  solar: number;
  nuclear: number;
  total: number;
}

export interface LoadStructure {
  city: string;
  industrial: number;
  residential: number;
  commercial: number;
  agricultural: number;
  total: number;
}

export interface ExtremeWeather {
  type: string;
  city: string;
  year: number;
  count: number;
  severity: number;
}

export interface FactorAnalysis {
  factor: string;
  weight: number;
  description: string;
  trend: 'up' | 'down' | 'stable';
}

export interface RiskDataPoint {
  city: string;
  period: string;
  riskLevel: RiskLevel;
  riskScore: number;
  supplyDemandGap: number;
  supplyCapacity: number;
  demandForecast: number;
}

export interface LongTermRisk {
  city: string;
  forecastYear: number;
  riskLevel: RiskLevel;
  riskScore: number;
  supplyDemandGap: number;
  confidence: number;
  supplyRiskScore?: number;
  curtailRiskScore?: number;
  dominantRisk?: DominantRisk;
  rePenetrationPct?: number;
  annualCo2AvoidedWanT?: number;
}

export interface CityTheoreticalIndices {
  dY: number;
  etaY: number;
  etaT: number;
  iPv: number;
  iW: number;
  tempSensitivity: number;
  summerLoadMultiplier: number;
}

export interface CityFactorsRecord {
  city: string;
  zone: string;
  factorScore: number;
  factorLevel: RiskLevel;
  powerStructure: PowerStructure;
  loadStructure: LoadStructure;
  newEnergyCapacity: NewEnergyCapacity;
  indices: CityTheoreticalIndices;
  factorAnalysis: FactorAnalysis[];
  weatherHistory: WeatherHistory;
  extremeWeather: ExtremeWeather[];
}

export type LongTermPathwayId = 'baseline' | 'high_re' | 'coordinated';

export interface LongTermProvinceYearSummary {
  avgRiskScore: number;
  highRiskCount: number;
  totalCo2AvoidedWanT: number;
  avgRePenetrationPct: number;
}

export interface LongTermPathwayData {
  id: LongTermPathwayId;
  label: string;
  shortDesc: string;
  records: LongTermRisk[];
  provinceByYear: Record<string, LongTermProvinceYearSummary>;
}

export interface FactorsLongTermData {
  generatedAt: string;
  modelVersion: string;
  factors: CityFactorsRecord[];
  longTerm: Record<LongTermPathwayId, LongTermPathwayData>;
}

export interface ShortTermRisk {
  city: string;
  weekStart: string;
  riskLevel: RiskLevel;
  riskScore: number;
  supplyDemandGap: number;
  warningLabel: string;
}

export type AlarpZone = 'low' | 'alarp' | 'high';
export type DominantRisk = 'supply' | 'curtailment' | 'safe';

export interface DayAlarpRisk {
  riskScore: number;
  riskLevel: RiskLevel;
  riskLabel: string;
  supplyRiskScore: number;
  curtailRiskScore: number;
  dominantRisk: DominantRisk;
  rCut: number;
  cutZone: AlarpZone;
  maxCutRatio: number;
  rNec: number;
  necZone: AlarpZone;
  curtRatio: number;
  minReserveRatio: number;
  deficitHours: number;
  tightHours: number;
}

export interface DayCarbonMetrics {
  greenGenMwh: number;
  greenAbsorbedMwh: number;
  curtailedMwh: number;
  coalSavedTce: number;
  co2AvoidedT: number;
  co2LostCurtailmentT: number;
  greenPenetrationPct: number;
}

export interface CityRiskSummary {
  riskScore: number;
  supplyRiskScore: number;
  curtailRiskScore: number;
  dominantRisk: DominantRisk;
  riskLevel: RiskLevel;
  riskLabel: string;
  cutZone: AlarpZone;
  necZone: AlarpZone;
  maxCutRatio: number;
  curtRatio: number;
  minReserveRatio: number;
  worstDate: string;
  peakGapMw: number;
  todayCoalSavedTce: number;
  todayCo2AvoidedT: number;
  todayGreenPenetrationPct: number;
  windowCo2AvoidedT: number;
}

export interface ProvinceSummary {
  avgRiskScore: number;
  alertCityCount: number;
  watchCityCount: number;
  supplyWarnCount: number;
  curtailWarnCount: number;
  todayCoalSavedTce: number;
  todayCo2AvoidedT: number;
  todayGreenPenetrationPct: number;
}

export interface SupplyDemandHour {
  hour: number;
  solar: number;
  wind: number;
  thermal: number;
  tieLine?: number;
  storage?: number;
  load: number;
  supply: number;
  gap: number;
  sheddingMw?: number;
  curtailmentMw?: number;
  reserveRatio?: number;
  temp?: number;
  windSpeed?: number;
  humidity?: number;
  /** real=本次生成, carried=沿用上次数据, placeholder=无数据占位 */
  source?: 'real' | 'carried' | 'placeholder';
  /** api=和风太阳辐射接口, estimated=云量估算 */
  solarSource?: 'api' | 'estimated' | null;
}

export interface SupplyDemandDay {
  date: string;
  source: 'past' | 'real';
  risk?: DayAlarpRisk | null;
  carbon?: DayCarbonMetrics | null;
  hours: SupplyDemandHour[];
}

export interface SupplyDemandData {
  city: string;
  generatedAt: string;
  capacity: { pv: number; wind: number; thermal: number };
  days: SupplyDemandDay[];
}

export interface SupplyDemandCity {
  city: string;
  zone?: string;
  irradianceSource?: 'api' | 'estimated';
  capacity: {
    pv: number;
    wind: number;
    thermal: number;
    storage?: number;
    tieLine?: number;
    baseLoad?: number;
  };
  summary?: CityRiskSummary;
  days: SupplyDemandDay[];
}

export interface SupplyDemandAllData {
  generatedAt: string;
  /** 锚定日期("今天"), 窗口为前3天~后2天 */
  anchorDate?: string;
  modelVersion?: string;
  provinceSummary?: ProvinceSummary;
  cities: SupplyDemandCity[];
}

export interface AnhuiGeoJSON {
  type: string;
  features: {
    type: string;
    properties: {
      name: string;
      center: [number, number];
    };
    geometry: {
      type: string;
      coordinates: number[][][];
    };
  }[];
}

export interface NewEnergyCapacity {
  city: string;
  existing: number;          // 已有新能源/可再生装机容量 (MW)
  underConstruction: number; // 在建/规划新能源装机容量 (MW)
  sourceTag?: string;        // '官方披露' | '公报校准'
  sourceNote?: string;       // 口径与来源说明
}

export type RiskLevel = 'low' | 'moderate' | 'medium' | 'high' | 'critical';

export const RISK_COLORS: Record<RiskLevel, string> = {
  low: '#22c55e',
  moderate: '#84cc16',
  medium: '#f0a500',
  high: '#f97316',
  critical: '#ef4444',
};

export const RISK_LABELS: Record<RiskLevel, string> = {
  low: '低风险',
  moderate: '较低风险',
  medium: '中等风险',
  high: '高风险',
  critical: '极高风险',
};

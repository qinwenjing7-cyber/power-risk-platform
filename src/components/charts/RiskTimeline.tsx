import ReactECharts from 'echarts-for-react';
import type { LongTermRisk } from '../../types';
import { RISK_COLORS } from '../../types';
import { scoreToRiskLevel } from '../../utils/mockData';

interface Props {
  data: LongTermRisk[];
  cityName: string;
  scoreKey?: 'riskScore' | 'supplyRiskScore' | 'curtailRiskScore';
  metricName?: string;
}

export default function RiskTimeline({
  data,
  cityName,
  scoreKey = 'riskScore',
  metricName = '风险评分',
}: Props) {
  const filtered = data
    .filter((d) => d.city === cityName)
    .sort((a, b) => a.forecastYear - b.forecastYear);

  const values = filtered.map((d) => {
    const raw = d[scoreKey];
    return typeof raw === 'number' ? raw : d.riskScore;
  });

  const option = {
    tooltip: {
      trigger: 'axis' as const,
      backgroundColor: 'rgba(13, 19, 33, 0.95)',
      borderColor: '#1a2640',
      textStyle: { color: '#e2e8f0', fontSize: 13.5 },
    },
    grid: { top: 18, right: 20, bottom: 28, left: 48 },
    xAxis: {
      type: 'category' as const,
      data: filtered.map((d) => String(d.forecastYear)),
      axisLine: { lineStyle: { color: '#1a2640' } },
      axisLabel: { color: '#64748b', fontSize: 11.5 },
    },
    yAxis: {
      type: 'value' as const,
      name: metricName,
      nameTextStyle: { color: '#506080', fontSize: 11 },
      min: 0,
      max: 100,
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: '#1a2640', type: 'dashed' as const } },
      axisLabel: { color: '#64748b', fontSize: 11.5 },
    },
    series: [{
      name: metricName,
      type: 'bar',
      data: values.map((val) => ({
        value: val,
        itemStyle: {
          color: RISK_COLORS[scoreToRiskLevel(val)],
          borderRadius: [2, 2, 0, 0],
        },
      })),
      barWidth: 18,
    }],
  };

  return <ReactECharts option={option} style={{ height: 220 }} />;
}

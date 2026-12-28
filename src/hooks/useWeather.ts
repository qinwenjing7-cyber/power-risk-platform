import { useState, useEffect, useCallback } from 'react';
import type { CurrentWeather, DailyWeather, ExtremeDay } from '../services/weatherApi';
import {
  fetchCurrentWeather,
  analyzeExtremeEvents,
  clearWeatherCache,
  fetchRecentDays,
} from '../services/weatherApi';

interface WeatherState {
  city: string;
  current: CurrentWeather | null;
  history: DailyWeather[] | null;
  extremes: ExtremeDay[] | null;
  error: string | null;
}

interface UseWeatherResult {
  current: CurrentWeather | null;
  history: DailyWeather[] | null;
  extremes: ExtremeDay[] | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

const INITIAL_STATE: WeatherState = {
  city: '',
  current: null,
  history: null,
  extremes: null,
  error: null,
};

export function useWeather(city: string): UseWeatherResult {
  const [state, setState] = useState<WeatherState>(INITIAL_STATE);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const force = reloadTick > 0;

    (async () => {
      try {
        const [weather, daily] = await Promise.all([
          fetchCurrentWeather(city, force),
          fetchRecentDays(city, 10, force).catch((e) => {
            console.error('Historical weather fetch failed:', e);
            return [] as DailyWeather[];
          }),
        ]);
        if (cancelled) return;
        setState({
          city,
          current: weather,
          history: daily,
          extremes: analyzeExtremeEvents(daily),
          error: null,
        });
      } catch (err) {
        if (cancelled) return;
        setState({
          city,
          current: null,
          history: null,
          extremes: null,
          error: err instanceof Error ? err.message : '获取天气失败',
        });
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [city, reloadTick]);

  const refresh = useCallback(() => {
    clearWeatherCache();
    setReloadTick((t) => t + 1);
  }, []);

  useEffect(() => {
    const handler = () => {
      clearWeatherCache();
      setReloadTick((t) => t + 1);
    };
    window.addEventListener('dashboard-refresh', handler);
    return () => window.removeEventListener('dashboard-refresh', handler);
  }, []);

  // 由 state.city !== city 直接推导 loading 状态，避免在 effect 内同步 setLoading
  const isCurrentCity = state.city === city;
  return {
    current: isCurrentCity ? state.current : null,
    history: isCurrentCity ? state.history : null,
    extremes: isCurrentCity ? state.extremes : null,
    loading: !isCurrentCity,
    error: isCurrentCity ? state.error : null,
    refresh,
  };
}

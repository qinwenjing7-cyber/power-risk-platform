import { useState, useEffect, useCallback, useRef } from 'react';
import { REFRESH_INTERVAL_MS } from '../utils/constants';

interface UseDataFetchResult<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  lastUpdate: Date | null;
  refresh: () => void;
  refreshing: boolean;
}

export function useDataFetch<T>(url: string): UseDataFetchResult<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const fetchData = useCallback(async (isRefresh = false) => {
    try {
      if (isRefresh) setRefreshing(true);
      // 手动/定时刷新时强制向服务器重新校验, 避免拿到浏览器缓存的旧 JSON
      const res = await fetch(url, isRefresh ? { cache: 'no-cache' } : undefined);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json = (await res.json()) as T;
      setData(json);
      setError(null);
      setLastUpdate(new Date());
    } catch (err) {
      setError(err instanceof Error ? err.message : '数据加载失败');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [url]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(url);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const json = (await res.json()) as T;
        if (cancelled) return;
        setData(json);
        setError(null);
        setLastUpdate(new Date());
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : '数据加载失败');
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();

    intervalRef.current = setInterval(() => {
      void fetchData(true);
    }, REFRESH_INTERVAL_MS);
    return () => {
      cancelled = true;
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [url, fetchData]);

  // 响应顶栏「刷新数据」按钮 (DashboardLayout 广播的 dashboard-refresh 事件)
  useEffect(() => {
    const handler = () => {
      void fetchData(true);
    };
    window.addEventListener('dashboard-refresh', handler);
    return () => window.removeEventListener('dashboard-refresh', handler);
  }, [fetchData]);

  const refresh = useCallback(() => {
    void fetchData(true);
  }, [fetchData]);

  return { data, loading, error, lastUpdate, refresh, refreshing };
}

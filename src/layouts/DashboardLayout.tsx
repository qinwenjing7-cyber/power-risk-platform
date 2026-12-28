import { useState, useCallback } from 'react';
import { Outlet } from 'react-router-dom';
import Header from '../components/layout/Header';
import Sidebar from '../components/layout/Sidebar';

export default function DashboardLayout() {
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const handleRefresh = useCallback(async () => {
    setRefreshing(true);
    // 先广播刷新事件, 各数据 hook (useDataFetch / useWeather) 立即重新拉取
    window.dispatchEvent(new CustomEvent('dashboard-refresh'));
    setLastUpdate(new Date());
    // 按钮的旋转动画保留一小段时间, 给用户"已触发"的反馈
    await new Promise((r) => setTimeout(r, 600));
    setRefreshing(false);
  }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <Header lastUpdate={lastUpdate} refreshing={refreshing} onRefresh={handleRefresh} />
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <Sidebar />
        <main style={{
          flex: 1,
          overflow: 'hidden',
          padding: '20px',
          minHeight: 0,
        }}>
          <Outlet context={{ lastUpdate, refreshing, triggerRefresh: handleRefresh }} />
        </main>
      </div>
    </div>
  );
}

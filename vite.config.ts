import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  // 仅在 Node 开发服务端读取密钥（不加 VITE_ 前缀，不会打包进前端 JS）
  const env = loadEnv(mode, process.cwd(), '')
  const apiKey = env.QWEATHER_API_KEY || env.VITE_WEATHER_API_KEY || ''
  const apiHost = (env.QWEATHER_API_HOST || 'https://nq2tuphf9j.re.qweatherapi.com').replace(/\/$/, '')

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api/weather': {
          target: `${apiHost}/v7`,
          changeOrigin: true,
          rewrite: (path) => {
            const stripped = path.replace(/^\/api\/weather/, '')
            if (apiKey && !/[?&]key=/.test(stripped)) {
              return `${stripped}${stripped.includes('?') ? '&' : '?'}key=${encodeURIComponent(apiKey)}`
            }
            return stripped
          },
        },
        '/api/geo': {
          target: 'https://geoapi.qweather.com/v2',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api\/geo/, ''),
        },
      },
    },
  }
})

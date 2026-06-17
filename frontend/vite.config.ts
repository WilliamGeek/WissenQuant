import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        // 策略生成等AI请求可能耗时较长(智谱glm-4.5-air响应较慢)
        timeout: 200000,
        proxyTimeout: 200000,
        // 禁用连接保持，避免长请求超时
        // agent: new (require('http').Agent)({ keepAlive: false }),
        configure: (proxy, _options) => {
          proxy.on('proxyReq', (proxyReq, _req, _res) => {
            // 确保长请求不会被关闭
            proxyReq.setTimeout(0);
          });
          proxy.on('proxyRes', (proxyRes, _req, _res) => {
            proxyRes.setTimeout(0);
          });
          proxy.on('error', (err, _req, res) => {
            console.error('[API Proxy Error]', err.message);
            res.writeHead(500, { 'Content-Type': 'application/json' });
            res.end(JSON.stringify({ error: 'Proxy error', message: err.message }));
          });
        },
      },
    },
  },
})
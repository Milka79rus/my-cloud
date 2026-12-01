import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

/**
 * Сборка кладётся в ../frontend_dist — оттуда её отдаёт Django.
 * В режиме разработки запросы /api проксируются на Django (порт 8000),
 * поэтому cookie сессии остаются same-origin и CORS не нужен.
 */
export default defineConfig({
  plugins: [react()],
  build: {
    outDir: '../frontend_dist',
    emptyOutDir: true,
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: false,
      },
    },
  },
});

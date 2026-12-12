import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development the API runs on 8790 and Vite proxies /api to it. The hosted
// build calls the API on Render (VITE_GRAFT_API).
export default defineConfig({
  plugins: [react()],
  server: { proxy: { '/api': { target: 'http://127.0.0.1:8790', changeOrigin: true } } },
  build: { outDir: 'dist', emptyOutDir: true, sourcemap: false },
  test: { environment: 'node', include: ['test/**/*.test.ts'] },
})

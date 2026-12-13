import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The backend's CORS_ORIGINS allows this port only, so fail instead of moving to another one.
    port: 5173,
    strictPort: true,
    watch: {
      // File events from a Windows host do not reach a Docker (WSL2) container, so compose.yaml
      // turns polling on. Not prefixed with VITE_, so it is never exposed to the browser bundle.
      usePolling: process.env.WATCH_USE_POLLING === 'true',
    },
  },
})

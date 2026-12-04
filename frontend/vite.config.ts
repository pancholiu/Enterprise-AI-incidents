import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // The backend's CORS_ORIGINS allows this port only, so fail instead of moving to another one.
    port: 5173,
    strictPort: true,
  },
})

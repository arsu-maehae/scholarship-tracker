import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// A public build with a wrong or missing setting must fail, not publish a broken
// site or the local tracker screen (docs/DEPLOY.md).
function checkSettings(env: Record<string, string>) {
  const mode = env.VITE_APP_MODE ?? ''
  if (!['', 'local', 'public'].includes(mode)) throw new Error("VITE_APP_MODE must be 'local' or 'public'")
  if (process.env.VERCEL && mode !== 'public') throw new Error('Set VITE_APP_MODE=public for a hosted build')
  if (mode !== 'public') return
  const base = (env.VITE_API_BASE ?? '').replace(/\/$/, '')
  // http is accepted for this computer only, to try a public build locally.
  if (!/^(https:\/\/[a-z0-9.-]+|http:\/\/(127\.0\.0\.1|localhost))(:\d+)?$/.test(base)) {
    throw new Error('A public build needs VITE_API_BASE, such as https://your-api.onrender.com (no path)')
  }
}

export default defineConfig(({ command, mode }) => {
  if (command === 'build') checkSettings(loadEnv(mode, process.cwd(), 'VITE_'))
  return {
    plugins: [react()],
    server: {
      host: '127.0.0.1',
      port: 5173,
      strictPort: true,
      proxy: {
        '/api': {
          target: 'http://127.0.0.1:8000',
          changeOrigin: true,
        },
      },
    },
  }
})

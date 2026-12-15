import { readFileSync } from 'node:fs'
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import { runtimeApiTarget } from './scripts/dev_api_target'
import { dynamicApiProxy } from './scripts/dev_api_proxy'
import { runtimeWatchIgnored } from './scripts/dev_runtime_watch'

export default defineConfig(({ mode }) => {
  const fallback = process.env.RRG_API_TARGET || loadEnv(mode, '.', '').RRG_API_TARGET || 'http://127.0.0.1:8787'
  const target = () => {
    let state: string | undefined
    try { state = readFileSync(new URL('./.runtime/services.json', import.meta.url), 'utf8') } catch { /* Manual startup. */ }
    return runtimeApiTarget(state, fallback)
  }
  return {
    plugins: [react()],
    // Keep interactive dependency optimization separate from integration-test servers.
    cacheDir: '.runtime/vite-cache',
    optimizeDeps: { include: ['react', 'react-dom/client', 'react/jsx-runtime', 'react/jsx-dev-runtime', 'lucide-react'] },
    server: {
      // Backend caches change continuously; API polling updates only their UI fields.
      watch: { ignored: runtimeWatchIgnored(new URL('.', import.meta.url).pathname) },
      proxy: {
        '/api': dynamicApiProxy(target),
      },
    },
    build: { target: 'esnext', outDir: 'dist' },
  }
})

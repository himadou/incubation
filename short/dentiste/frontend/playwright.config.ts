import { fileURLToPath } from 'node:url'
import { defineConfig } from '@playwright/test'

const ici = fileURLToPath(new URL('.', import.meta.url))

// Parcours de bout en bout contre une API dédiée (port 8001, base SQLite neuve dans .e2e-data)
// et une interface dédiée (port 3001) : la base réelle data/app.sqlite n'est jamais touchée.
export default defineConfig({
  testDir: 'e2e',
  timeout: 180_000,
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:3001', channel: process.env.PW_CHANNEL ?? 'chrome', viewport: { width: 1440, height: 1000 } },
  webServer: [
    {
      command: 'bash e2e/preparer.sh && cd .. && uv run prospection api --port 8001',
      url: 'http://127.0.0.1:8001/v1/etat',
      env: { PROSPECTION_DATA_DIR: `${ici}.e2e-data`, CORS_ORIGINS: 'http://127.0.0.1:3001' },
      reuseExistingServer: false,
      timeout: 120_000
    },
    {
      command: 'node node_modules/nuxt/bin/nuxt.mjs dev --port 3001',
      url: 'http://127.0.0.1:3001',
      env: { NUXT_PUBLIC_API_BASE: 'http://127.0.0.1:8001', NUXT_BUILD_DIR: '.nuxt-e2e', NUXT_TELEMETRY_DISABLED: '1' },
      reuseExistingServer: false,
      timeout: 180_000
    }
  ]
})

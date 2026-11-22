// Interface locale du plan v5 (L4) : parle uniquement à l'API /v1 (http://127.0.0.1:8000 par défaut).
export default defineNuxtConfig({
  compatibilityDate: '2026-11-01',
  modules: ['@nuxt/ui'],
  css: ['~/assets/css/main.css'],
  ssr: false,
  devtools: { enabled: false },
  app: { head: { htmlAttrs: { lang: 'fr' }, title: 'Prospection – cabinets dentaires' } },
  runtimeConfig: { public: { apiBase: 'http://127.0.0.1:8000' } }, // NUXT_PUBLIC_API_BASE
  devServer: { host: '127.0.0.1', port: 3000 },
  buildDir: process.env.NUXT_BUILD_DIR || '.nuxt',
  telemetry: false
})

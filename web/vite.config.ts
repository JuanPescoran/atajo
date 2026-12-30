import { existsSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import type { Plugin } from 'vite'
import { defineConfig } from 'vitest/config'

const ruta = (relativa: string) => fileURLToPath(new URL(relativa, import.meta.url))
const completo = ruta('../datos/catalogo.json')
const hayCompleto = existsSync(completo)

const politica: Plugin = {
  name: 'politica-de-seguridad',
  apply: 'build',
  transformIndexHtml: () => [
    {
      tag: 'meta',
      attrs: {
        'http-equiv': 'Content-Security-Policy',
        content:
          "default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self' data:; img-src 'self' data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'",
      },
      injectTo: 'head-prepend',
    },
  ],
}

export default defineConfig({
  base: './',
  plugins: [react(), politica],
  resolve: { alias: { 'catalogo-de-juegos': hayCompleto ? completo : ruta('../datos/muestra.json') } },
  define: { ES_MUESTRA: JSON.stringify(!hayCompleto) },
  build: { modulePreload: { polyfill: false } },
  server: { fs: { allow: ['..'] } },
  test: { include: ['pruebas/**/*.test.ts'] },
})

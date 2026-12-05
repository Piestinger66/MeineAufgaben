import { svelte } from '@sveltejs/vite-plugin-svelte';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  plugins: [svelte()],
  server: {
    port: 5173,
    strictPort: true,
    // Im Entwicklungsmodus leitet Vite /api an den Browserbetrieb weiter. changeOrigin setzt
    // den Host-Header auf 127.0.0.1:8010 (das Backend prüft den Host). Der Origin-Header
    // bleibt http://localhost:5173 – das Backend muss mit MEINEAUFGABEN_DEV_ORIGIN laufen.
    proxy: {
      '/api': { target: 'http://127.0.0.1:8010', changeOrigin: true },
      '/favicon.ico': { target: 'http://127.0.0.1:8010', changeOrigin: true },
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});

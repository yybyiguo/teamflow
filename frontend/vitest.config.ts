import { fileURLToPath, URL } from 'node:url'

import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  test: {
    environment: 'jsdom',
    // jsdom 默认 about:blank 属于不可信源，localStorage 会抛 SecurityError，
    // 指定一个具体 URL 让会话存储相关的用例可正常运行。
    environmentOptions: { jsdom: { url: 'http://localhost:5173/' } },
    globals: true,
    include: ['src/**/*.test.ts'],
  },
})

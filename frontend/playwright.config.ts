import { existsSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { defineConfig, devices } from '@playwright/test'

const projectRoot = fileURLToPath(new URL('..', import.meta.url))
const frontendDir = join(projectRoot, 'frontend')
const backendDir = join(projectRoot, 'backend')

// 本地用 backend/.venv 的解释器；CI 里没有 venv，回退到 PATH 上的 python
const venvPython = join(
  backendDir,
  '.venv',
  process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
)
const python = process.env.E2E_PYTHON ?? (existsSync(venvPython) ? venvPython : 'python')

const BACKEND_PORT = 8011
const FRONTEND_PORT = 5175
const E2E_DATABASE_URL =
  process.env.E2E_DATABASE_URL ??
  'postgresql+asyncpg://teamflow:teamflow@127.0.0.1:5432/teamflow_e2e'

// 每次启动前重置 E2E 库并写入 seed 数据，保证用例从确定状态开始
const backendCommand = [
  `"${python}" -m scripts.reset_e2e_db`,
  `"${python}" -m alembic upgrade head`,
  `"${python}" -m app.seed`,
  `"${python}" -m uvicorn app.main:app --host 127.0.0.1 --port ${BACKEND_PORT}`,
].join(' && ')

export default defineConfig({
  testDir: './e2e',
  // E2E 共用同一个数据库，串行执行避免互相干扰
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 2 : 0,
  timeout: 30_000,
  expect: { timeout: 15_000 },
  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
  ],
  use: {
    baseURL: `http://127.0.0.1:${FRONTEND_PORT}`,
    trace: 'on-first-retry',
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
  },
  webServer: [
    {
      command: backendCommand,
      cwd: backendDir,
      url: `http://127.0.0.1:${BACKEND_PORT}/health`,
      reuseExistingServer: !process.env.CI,
      timeout: 180_000,
      env: {
        ENVIRONMENT: 'test',
        SECRET_KEY: 'e2e-only-secret-key-at-least-32-characters',
        DATABASE_URL: E2E_DATABASE_URL,
        UPLOAD_DIR: 'uploads-e2e',
        REDIS_URL: 'redis://127.0.0.1:6379/0',
      },
    },
    {
      command: 'node node_modules/vite/bin/vite.js --host 127.0.0.1',
      cwd: frontendDir,
      url: `http://127.0.0.1:${FRONTEND_PORT}`,
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        VITE_PORT: String(FRONTEND_PORT),
        VITE_API_PROXY_TARGET: `http://127.0.0.1:${BACKEND_PORT}`,
      },
    },
  ],
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
})

import { expect, test } from '@playwright/test'

const DEMO = { login: 'demo@teamflow.dev', password: 'Demo123456' }

test('未登录访问受保护页面时跳转到登录页', async ({ page }) => {
  await page.goto('/projects')

  await expect(page).toHaveURL(/\/login/)
  await expect(page.getByRole('heading', { name: '登录 TeamFlow' })).toBeVisible()
})

test('演示账号登录后可以浏览项目列表', async ({ page }) => {
  await page.goto('/login')

  await page.getByPlaceholder('you@company.com 或 alice').fill(DEMO.login)
  await page.getByPlaceholder('输入密码').fill(DEMO.password)
  await page.getByRole('button', { name: '登录' }).click()

  await expect(page).not.toHaveURL(/\/login/)

  await page.goto('/projects')
  await expect(page.getByRole('heading', { name: '项目' })).toBeVisible()
  await expect(page.getByText('官网体验改版')).toBeVisible()
})

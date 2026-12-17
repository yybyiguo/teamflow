import { expect, test, type Page } from '@playwright/test'

const DEMO = { login: 'demo@teamflow.dev', password: 'Demo123456' }

async function login(page: Page): Promise<void> {
  await page.goto('/login')
  await page.getByPlaceholder('you@company.com 或 alice').fill(DEMO.login)
  await page.getByPlaceholder('输入密码').fill(DEMO.password)
  await page.getByRole('button', { name: '登录' }).click()
  await expect(page).not.toHaveURL(/\/login/)
}

async function openWebsiteProject(page: Page): Promise<void> {
  await page.goto('/projects')
  await page.getByText('官网体验改版').first().click()
  await expect(page.getByRole('button', { name: '添加任务' }).first()).toBeVisible()
}

test('新建任务并通过卡片按钮推进阶段', async ({ page }) => {
  await login(page)
  await openWebsiteProject(page)

  const title = `E2E 任务 ${Date.now()}`
  await page.getByRole('button', { name: '添加任务' }).first().click()
  await page.getByPlaceholder('例如：完成首页视觉稿 v2').fill(title)
  await page.getByRole('button', { name: '保存任务' }).click()

  const card = page.locator('article').filter({ hasText: title })
  await expect(card).toBeVisible()
  await expect(card.getByText('待处理')).toBeVisible()

  await card.getByRole('button', { name: '移到下一阶段' }).click()
  await expect(card.getByText('进行中')).toBeVisible()
})

test('在任务详情里发表评论并写入活动日志', async ({ page }) => {
  await login(page)
  await openWebsiteProject(page)

  await page.getByRole('button', { name: '查看任务详情：梳理首页信息架构' }).click()

  const comment = `E2E 评论 ${Date.now()}`
  await page.getByPlaceholder('写下评论，用 @ 提及项目成员').fill(comment)
  await page.getByRole('button', { name: '发表' }).click()

  await expect(page.getByText(comment)).toBeVisible()
  await expect(page.getByText('发表了评论').first()).toBeVisible()
})

test('上传附件并出现在附件列表', async ({ page }) => {
  await login(page)
  await openWebsiteProject(page)

  await page.getByRole('button', { name: '查看任务详情：定价页文案打磨' }).click()

  // 文件名带时间戳：重试或重复运行时不会与已有附件重名
  const fileName = `e2e-sample-${Date.now()}.txt`
  await page.locator('input[type="file"]').setInputFiles({
    name: fileName,
    mimeType: 'text/plain',
    buffer: Buffer.from('hello from playwright\n', 'utf8'),
  })

  await expect(page.getByRole('button', { name: `下载 ${fileName}` })).toBeVisible()
})

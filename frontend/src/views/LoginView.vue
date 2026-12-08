<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff, Sparkles } from 'lucide-vue-next'

import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const form = reactive({ email: '', password: '' })
const fieldErrors = reactive({ email: '', password: '' })
const error = ref('')
const showPassword = ref(false)

const notice = computed(() => {
  if (route.query.expired === '1') return '登录状态已过期，请重新登录。'
  if (route.query.registered === '1') return '账号创建成功，请登录。'
  return ''
})

function validate(): boolean {
  fieldErrors.email = !form.email
    ? '请输入邮箱'
    : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)
      ? '邮箱格式不正确'
      : ''
  fieldErrors.password = !form.password ? '请输入密码' : ''
  return !fieldErrors.email && !fieldErrors.password
}

async function submit(): Promise<void> {
  error.value = ''
  if (!validate()) return

  try {
    await auth.login({ email: form.email.trim(), password: form.password })
    toast.success('欢迎回来')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.push(redirect.startsWith('/') ? redirect : '/')
  } catch (err) {
    error.value = getErrorMessage(err)
  }
}

function fillDemo(): void {
  form.email = 'demo@teamflow.dev'
  form.password = 'Demo123456'
  fieldErrors.email = ''
  fieldErrors.password = ''
}
</script>

<template>
  <AuthLayout>
    <div class="surface p-6 sm:p-8">
      <div class="mb-6">
        <p class="eyebrow">Welcome back</p>
        <h1 class="mt-2 text-[28px] font-semibold tracking-[-0.03em] text-ink-950">
          登录 TeamFlow
        </h1>
        <p class="mt-2 text-sm leading-6 text-ink-500">继续推进你的项目与任务。</p>
      </div>

      <div
        v-if="notice"
        class="mb-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-[13px] leading-5 text-amber-800"
        role="status"
      >
        {{ notice }}
      </div>

      <div
        v-if="error"
        class="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] leading-5 text-red-700"
        role="alert"
      >
        {{ error }}
      </div>

      <form class="space-y-4" novalidate @submit.prevent="submit">
        <AppInput
          v-model="form.email"
          label="工作邮箱"
          type="email"
          autocomplete="email"
          placeholder="you@company.com"
          :error="fieldErrors.email"
          required
        />

        <AppInput
          v-model="form.password"
          label="密码"
          :type="showPassword ? 'text' : 'password'"
          autocomplete="current-password"
          placeholder="输入密码"
          :error="fieldErrors.password"
          required
        >
          <template #suffix>
            <button
              type="button"
              class="grid h-8 w-8 place-items-center rounded-lg text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700"
              :aria-label="showPassword ? '隐藏密码' : '显示密码'"
              @click="showPassword = !showPassword"
            >
              <EyeOff v-if="showPassword" class="h-4 w-4" />
              <Eye v-else class="h-4 w-4" />
            </button>
          </template>
        </AppInput>

        <div class="flex items-center justify-between">
          <button
            type="button"
            class="inline-flex items-center gap-1.5 text-xs font-medium text-brand-700 transition hover:text-brand-800"
            @click="fillDemo"
          >
            <Sparkles class="h-3.5 w-3.5" />
            填入演示账号
          </button>
          <span class="text-[11px] text-ink-400">7 天内免登录</span>
        </div>

        <AppButton type="submit" size="lg" block :loading="auth.loading">
          登录
          <template #icon>
            <ArrowRight class="h-4 w-4" />
          </template>
        </AppButton>
      </form>

      <div class="my-6 flex items-center gap-3">
        <span class="h-px flex-1 bg-line" />
        <span class="text-[11px] text-ink-400">或</span>
        <span class="h-px flex-1 bg-line" />
      </div>

      <p class="text-center text-sm text-ink-500">
        还没有账号？
        <RouterLink
          :to="{ name: 'register' }"
          class="font-semibold text-brand-700 transition hover:text-brand-800"
        >
          创建账号
        </RouterLink>
      </p>
    </div>

    <p class="mt-5 text-center text-[11px] leading-5 text-ink-400">
      演示账号 <span class="font-medium text-ink-600">demo@teamflow.dev</span> / 密码
      <span class="font-medium text-ink-600">Demo123456</span>
    </p>
  </AuthLayout>
</template>

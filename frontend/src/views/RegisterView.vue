<script setup lang="ts">
import { reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { ArrowRight, Eye, EyeOff } from 'lucide-vue-next'

import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AuthLayout from '@/layouts/AuthLayout.vue'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const form = reactive({
  username: '',
  email: '',
  password: '',
  confirm: '',
})
const fieldErrors = reactive({
  username: '',
  email: '',
  password: '',
  confirm: '',
})
const error = ref('')
const showPassword = ref(false)

function validate(): boolean {
  const username = form.username.trim()
  fieldErrors.username =
    username.length < 3 || username.length > 50 ? '用户名需要 3–50 个字符' : ''
  fieldErrors.email = !form.email
    ? '请输入邮箱'
    : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)
      ? '邮箱格式不正确'
      : ''
  fieldErrors.password =
    form.password.length < 8
      ? '密码至少需要 8 个字符'
      : !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)
        ? '密码必须同时包含字母和数字'
        : ''
  fieldErrors.confirm = form.confirm !== form.password ? '两次输入的密码不一致' : ''
  return Object.values(fieldErrors).every((message) => !message)
}

async function submit(): Promise<void> {
  error.value = ''
  if (!validate()) return

  try {
    await auth.register({
      username: form.username.trim(),
      email: form.email.trim(),
      password: form.password,
    })
    toast.success('账号创建成功，欢迎加入 TeamFlow')
    await router.push({ name: 'dashboard' })
  } catch (err) {
    error.value = getErrorMessage(err)
  }
}
</script>

<template>
  <AuthLayout>
    <template #switch>
      <p class="hidden text-sm text-ink-500 sm:block">
        已有账号？
        <RouterLink
          :to="{ name: 'login' }"
          class="font-semibold text-brand-700 transition hover:text-brand-800"
        >
          登录
        </RouterLink>
      </p>
    </template>

    <div class="surface p-6 sm:p-8">
      <div class="mb-6">
        <p class="eyebrow">Get started</p>
        <h1 class="mt-2 text-[28px] font-semibold tracking-[-0.03em] text-ink-950">
          创建你的工作台
        </h1>
        <p class="mt-2 text-sm leading-6 text-ink-500">
          一分钟完成注册，马上开始第一个项目。
        </p>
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
          v-model="form.username"
          label="用户名"
          autocomplete="username"
          placeholder="3–50 个字符，例如：林小满"
          :error="fieldErrors.username"
          required
        />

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
          label="设置密码"
          :type="showPassword ? 'text' : 'password'"
          autocomplete="new-password"
          placeholder="至少 8 位，包含字母和数字"
          hint="建议混合字母、数字与符号"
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

        <AppInput
          v-model="form.confirm"
          label="确认密码"
          :type="showPassword ? 'text' : 'password'"
          autocomplete="new-password"
          placeholder="再次输入密码"
          :error="fieldErrors.confirm"
          required
        />

        <AppButton type="submit" size="lg" block :loading="auth.loading">
          创建账号
          <template #icon>
            <ArrowRight class="h-4 w-4" />
          </template>
        </AppButton>
      </form>

      <p class="mt-5 text-center text-[11px] leading-5 text-ink-400">
        创建账号即表示你同意团队的工作区规范与数据使用约定。
      </p>
    </div>

    <p class="mt-5 text-center text-sm text-ink-500 sm:hidden">
      已有账号？
      <RouterLink
        :to="{ name: 'login' }"
        class="font-semibold text-brand-700 transition hover:text-brand-800"
      >
        登录
      </RouterLink>
    </p>
  </AuthLayout>
</template>

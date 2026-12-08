<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ExternalLink, KeyRound, LogOut, Save } from 'lucide-vue-next'

import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppModal from '@/components/ui/AppModal.vue'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const auth = useAuthStore()
const toast = useToastStore()
const router = useRouter()

const form = reactive({
  username: auth.user?.username ?? '',
  avatar_url: auth.user?.avatar_url ?? '',
  bio: auth.user?.bio ?? '',
})
const saving = ref(false)
const error = ref('')

const passwordModalOpen = ref(false)
const passwordForm = reactive({
  old_password: '',
  new_password: '',
  confirm: '',
})
const passwordError = ref('')
const changingPassword = ref(false)

const docsUrl = 'http://127.0.0.1:8000/docs'
const isDev = import.meta.env.DEV

async function save(): Promise<void> {
  if (form.username.trim().length < 3) {
    error.value = '用户名至少需要 3 个字符'
    return
  }
  saving.value = true
  error.value = ''
  try {
    await auth.updateProfile({
      username: form.username.trim(),
      avatar_url: form.avatar_url.trim() || null,
      bio: form.bio.trim() || null,
    })
    toast.success('个人资料已更新')
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    saving.value = false
  }
}

function openPasswordModal(): void {
  passwordForm.old_password = ''
  passwordForm.new_password = ''
  passwordForm.confirm = ''
  passwordError.value = ''
  passwordModalOpen.value = true
}

async function changePassword(): Promise<void> {
  if (!passwordForm.old_password) {
    passwordError.value = '请输入当前密码'
    return
  }
  if (passwordForm.new_password.length < 8) {
    passwordError.value = '新密码至少需要 8 个字符'
    return
  }
  if (!/[A-Za-z]/.test(passwordForm.new_password) || !/\d/.test(passwordForm.new_password)) {
    passwordError.value = '新密码必须同时包含字母和数字'
    return
  }
  if (passwordForm.new_password !== passwordForm.confirm) {
    passwordError.value = '两次输入的新密码不一致'
    return
  }
  changingPassword.value = true
  passwordError.value = ''
  try {
    await auth.changePassword({
      old_password: passwordForm.old_password,
      new_password: passwordForm.new_password,
    })
    passwordModalOpen.value = false
    auth.clearSession()
    toast.success('密码已修改，请重新登录')
    await router.push({ name: 'login' })
  } catch (err) {
    passwordError.value = getErrorMessage(err)
  } finally {
    changingPassword.value = false
  }
}

async function logout(): Promise<void> {
  if (!window.confirm('确定要退出登录吗？')) return
  await auth.logout()
  await router.push({ name: 'login' })
}
</script>

<template>
  <div>
    <div>
      <p class="eyebrow">Account</p>
      <h1 class="mt-2 text-[28px] font-semibold tracking-[-0.035em] text-ink-950">设置</h1>
      <p class="mt-2 text-sm text-ink-500">管理你的个人资料、密码与登录状态。</p>
    </div>

    <div class="mt-6 grid gap-4 lg:grid-cols-12">
      <section class="surface p-5 sm:p-6 lg:col-span-8">
        <h2 class="text-[15px] font-semibold text-ink-950">个人资料</h2>
        <p class="mt-1 text-xs text-ink-400">用户名会展示在项目成员与任务负责人中。</p>

        <div
          v-if="error"
          class="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
          role="alert"
        >
          {{ error }}
        </div>

        <div class="mt-6 flex items-center gap-4">
          <AppAvatar
            :name="form.username || auth.user?.username || 'TeamFlow'"
            :src="form.avatar_url || auth.user?.avatar_url"
            size="lg"
          />
          <div>
            <p class="text-sm font-medium text-ink-800">
              {{ form.username || '你的用户名' }}
            </p>
            <p class="mt-0.5 text-xs text-ink-400">{{ auth.user?.email }}</p>
          </div>
        </div>

        <form class="mt-6 space-y-4" novalidate @submit.prevent="save">
          <AppInput
            v-model="form.username"
            label="用户名"
            placeholder="3–50 个字符"
            autocomplete="username"
            :error="error === '用户名至少需要 3 个字符' ? error : ''"
            required
            @input="error = ''"
          />

          <AppInput
            v-model="form.avatar_url"
            label="头像 URL"
            type="url"
            placeholder="https://example.com/avatar.png"
            hint="留空则使用用户名首字母生成的头像。"
          />

          <div>
            <label for="profile-bio" class="field-label">个人简介</label>
            <textarea
              id="profile-bio"
              v-model="form.bio"
              class="field min-h-24 resize-none"
              placeholder="一句话介绍你自己…"
              maxlength="1000"
            />
          </div>

          <div>
            <label class="field-label">邮箱</label>
            <input :value="auth.user?.email" class="field" disabled />
          </div>

          <div class="flex justify-end pt-2">
            <AppButton type="submit" :loading="saving">
              <template #icon>
                <Save class="h-4 w-4" />
              </template>
              保存更改
            </AppButton>
          </div>
        </form>
      </section>

      <div class="space-y-4 lg:col-span-4">
        <section class="surface p-5">
          <h2 class="text-[15px] font-semibold text-ink-950">账号安全</h2>
          <dl class="mt-4 space-y-3 text-xs">
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">登录方式</dt>
              <dd class="font-medium text-ink-700">邮箱 / 用户名 + 密码</dd>
            </div>
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">Access Token</dt>
              <dd class="font-medium text-ink-700">30 分钟</dd>
            </div>
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">Refresh Token</dt>
              <dd class="font-medium text-ink-700">7 天</dd>
            </div>
          </dl>

          <div class="mt-5 space-y-2 border-t border-line pt-4">
            <AppButton variant="secondary" block size="sm" @click="openPasswordModal">
              <template #icon>
                <KeyRound class="h-4 w-4" />
              </template>
              修改密码
            </AppButton>
            <AppButton
              variant="ghost"
              block
              size="sm"
              class="!text-red-600 hover:!bg-red-50"
              @click="logout"
            >
              <template #icon>
                <LogOut class="h-4 w-4" />
              </template>
              退出登录
            </AppButton>
          </div>
        </section>

        <section v-if="isDev" class="surface p-5">
          <h2 class="text-[15px] font-semibold text-ink-950">开发信息</h2>
          <p class="mt-1 text-xs leading-5 text-ink-400">
            API 文档由 FastAPI 自动生成，可直接调试接口。
          </p>
          <a
            :href="docsUrl"
            target="_blank"
            rel="noreferrer"
            class="mt-4 flex items-center justify-between rounded-xl border border-line bg-white px-3.5 py-2.5 text-xs font-medium text-ink-700 transition hover:border-ink-300"
          >
            Swagger / OpenAPI
            <ExternalLink class="h-3.5 w-3.5 text-ink-400" />
          </a>
          <p class="mt-3 font-mono text-[10px] text-ink-400">/api/v1 · Bearer JWT</p>
        </section>
      </div>
    </div>

    <AppModal
      :model-value="passwordModalOpen"
      title="修改密码"
      description="修改成功后，所有已签发的 Access Token 与 Refresh Token 都会失效。"
      @update:model-value="passwordModalOpen = $event"
    >
      <form class="space-y-4" novalidate @submit.prevent="changePassword">
        <div
          v-if="passwordError"
          class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
          role="alert"
        >
          {{ passwordError }}
        </div>

        <AppInput
          v-model="passwordForm.old_password"
          label="当前密码"
          type="password"
          autocomplete="current-password"
          placeholder="输入当前密码"
          required
        />
        <AppInput
          v-model="passwordForm.new_password"
          label="新密码"
          type="password"
          autocomplete="new-password"
          placeholder="至少 8 位，包含字母和数字"
          required
        />
        <AppInput
          v-model="passwordForm.confirm"
          label="确认新密码"
          type="password"
          autocomplete="new-password"
          placeholder="再次输入新密码"
          required
        />
      </form>

      <template #footer>
        <AppButton variant="secondary" @click="passwordModalOpen = false">取消</AppButton>
        <AppButton :loading="changingPassword" @click="changePassword">确认修改</AppButton>
      </template>
    </AppModal>
  </div>
</template>

<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ExternalLink, LogOut, Save } from 'lucide-vue-next'

import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import { formatFullDate } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'

const auth = useAuthStore()
const toast = useToastStore()
const router = useRouter()

const form = reactive({
  full_name: auth.user?.full_name ?? '',
  avatar_url: auth.user?.avatar_url ?? '',
})
const saving = ref(false)
const error = ref('')

const docsUrl = 'http://127.0.0.1:8000/docs'
const isDev = import.meta.env.DEV
const joinedAt = computed(() => formatFullDate(auth.user?.created_at))

async function save(): Promise<void> {
  if (form.full_name.trim().length < 2) {
    error.value = '姓名至少需要 2 个字符'
    return
  }
  saving.value = true
  error.value = ''
  try {
    await auth.updateProfile({
      full_name: form.full_name.trim(),
      avatar_url: form.avatar_url.trim() || null,
    })
    toast.success('个人资料已更新')
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    saving.value = false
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
      <p class="mt-2 text-sm text-ink-500">管理你的个人资料与登录状态。</p>
    </div>

    <div class="mt-6 grid gap-4 lg:grid-cols-12">
      <section class="surface p-5 sm:p-6 lg:col-span-8">
        <h2 class="text-[15px] font-semibold text-ink-950">个人资料</h2>
        <p class="mt-1 text-xs text-ink-400">这些信息会展示在项目成员与任务负责人中。</p>

        <div
          v-if="error"
          class="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
          role="alert"
        >
          {{ error }}
        </div>

        <div class="mt-6 flex items-center gap-4">
          <AppAvatar
            :name="form.full_name || auth.user?.full_name || 'TeamFlow'"
            :src="form.avatar_url || auth.user?.avatar_url"
            size="lg"
          />
          <div>
            <p class="text-sm font-medium text-ink-800">
              {{ form.full_name || '你的名字' }}
            </p>
            <p class="mt-0.5 text-xs text-ink-400">{{ auth.user?.email }}</p>
          </div>
        </div>

        <form class="mt-6 space-y-4" novalidate @submit.prevent="save">
          <AppInput
            v-model="form.full_name"
            label="姓名"
            placeholder="你的名字"
            autocomplete="name"
            :error="error === '姓名至少需要 2 个字符' ? error : ''"
            required
            @input="error = ''"
          />

          <AppInput
            v-model="form.avatar_url"
            label="头像 URL"
            type="url"
            placeholder="https://example.com/avatar.png"
            hint="留空则使用姓名首字母生成的头像。"
          />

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
          <h2 class="text-[15px] font-semibold text-ink-950">账号</h2>
          <dl class="mt-4 space-y-3 text-xs">
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">加入时间</dt>
              <dd class="font-medium text-ink-700">{{ joinedAt }}</dd>
            </div>
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">会话有效期</dt>
              <dd class="font-medium text-ink-700">7 天</dd>
            </div>
            <div class="flex items-center justify-between gap-3">
              <dt class="text-ink-400">登录方式</dt>
              <dd class="font-medium text-ink-700">邮箱 + 密码</dd>
            </div>
          </dl>

          <div class="mt-5 border-t border-line pt-4">
            <AppButton
              variant="secondary"
              block
              size="sm"
              class="!text-red-600 hover:!border-red-200 hover:!bg-red-50"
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
  </div>
</template>

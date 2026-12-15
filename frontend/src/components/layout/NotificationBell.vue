<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Bell, CheckCheck, Inbox } from 'lucide-vue-next'

import { notificationsApi } from '@/api/notifications'
import { formatDateTime } from '@/lib/format'
import { useToastStore } from '@/stores/toast'
import type { AppNotification, NotificationType } from '@/types'

const router = useRouter()
const toast = useToastStore()

const root = ref<HTMLElement | null>(null)
const open = ref(false)
const items = ref<AppNotification[]>([])
const unread = ref(0)
const loading = ref(false)
const marking = ref(false)

const TYPE_META: Record<NotificationType, { label: string; className: string }> = {
  assigned: { label: '指派', className: 'bg-sky-50 text-sky-700' },
  status_changed: { label: '状态', className: 'bg-amber-50 text-amber-700' },
  comment: { label: '评论', className: 'bg-brand-50 text-brand-700' },
  mention: { label: '提及', className: 'bg-indigo-50 text-indigo-700' },
}

async function refreshUnread(): Promise<void> {
  try {
    unread.value = (await notificationsApi.unreadCount()).count
  } catch {
    // 轮询失败时保持上一次的未读数
  }
}

async function loadList(): Promise<void> {
  loading.value = true
  try {
    items.value = (await notificationsApi.list({ page_size: 10 })).items
  } catch {
    items.value = []
  } finally {
    loading.value = false
  }
}

async function toggle(): Promise<void> {
  open.value = !open.value
  if (!open.value) return
  await Promise.all([loadList(), refreshUnread()])
}

async function markAll(): Promise<void> {
  if (!unread.value || marking.value) return
  marking.value = true
  try {
    await notificationsApi.markAllRead()
    items.value = items.value.map((item) => ({ ...item, is_read: true }))
    unread.value = 0
  } catch {
    toast.error('标记已读失败，请稍后再试')
  } finally {
    marking.value = false
  }
}

async function openNotification(item: AppNotification): Promise<void> {
  open.value = false
  if (!item.is_read) {
    try {
      await notificationsApi.markRead(item.id)
      items.value = items.value.map((entry) =>
        entry.id === item.id ? { ...entry, is_read: true } : entry,
      )
      unread.value = Math.max(0, unread.value - 1)
    } catch {
      // 标记失败不阻塞跳转
    }
  }
  if (item.project_id) {
    await router.push({ name: 'project-detail', params: { id: item.project_id } })
  }
}

function onDocumentClick(event: MouseEvent): void {
  if (!open.value) return
  if (root.value && !root.value.contains(event.target as Node)) open.value = false
}

let timer: number | undefined

onMounted(() => {
  void refreshUnread()
  timer = window.setInterval(() => void refreshUnread(), 30_000)
  document.addEventListener('click', onDocumentClick)
})

onUnmounted(() => {
  window.clearInterval(timer)
  document.removeEventListener('click', onDocumentClick)
})
</script>

<template>
  <div ref="root" class="relative">
    <button
      type="button"
      class="relative grid h-9 w-9 place-items-center rounded-lg text-ink-600 transition hover:bg-ink-900/5"
      :aria-label="unread ? `通知，${unread} 条未读` : '通知'"
      :aria-expanded="open"
      @click="toggle"
    >
      <Bell class="h-[18px] w-[18px]" />
      <span
        v-if="unread"
        class="absolute -top-0.5 -right-0.5 grid h-4 min-w-4 place-items-center rounded-full bg-red-500 px-1 text-[9px] font-semibold text-white"
      >
        {{ unread > 99 ? '99+' : unread }}
      </span>
    </button>

    <Transition name="fade">
      <div
        v-if="open"
        class="absolute right-0 z-40 mt-2 w-80 overflow-hidden rounded-2xl border border-line bg-white shadow-xl"
      >
        <div class="flex items-center justify-between border-b border-line px-4 py-2.5">
          <span class="text-xs font-semibold text-ink-800">通知</span>
          <button
            type="button"
            class="inline-flex items-center gap-1 text-[11px] font-medium text-ink-500 transition hover:text-ink-900 disabled:opacity-40"
            :disabled="!unread || marking"
            @click="markAll"
          >
            <CheckCheck class="h-3.5 w-3.5" />
            全部已读
          </button>
        </div>

        <div class="max-h-80 overflow-y-auto">
          <p v-if="loading" class="px-4 py-6 text-center text-[11px] text-ink-400">加载中…</p>
          <div
            v-else-if="!items.length"
            class="flex flex-col items-center gap-2 px-4 py-8 text-center"
          >
            <Inbox class="h-5 w-5 text-ink-300" />
            <span class="text-[11px] text-ink-400">暂时没有通知</span>
          </div>
          <ul v-else class="divide-y divide-line/70">
            <li v-for="item in items" :key="item.id">
              <button
                type="button"
                class="flex w-full items-start gap-2 px-4 py-2.5 text-left transition hover:bg-ink-100/50"
                @click="openNotification(item)"
              >
                <span
                  class="mt-0.5 rounded-md px-1.5 py-0.5 text-[9.5px] font-semibold"
                  :class="TYPE_META[item.type].className"
                >
                  {{ TYPE_META[item.type].label }}
                </span>
                <span class="min-w-0 flex-1">
                  <span
                    class="block text-[11.5px] leading-5"
                    :class="item.is_read ? 'text-ink-500' : 'font-medium text-ink-800'"
                  >
                    {{ item.message }}
                  </span>
                  <span class="block text-[10px] text-ink-400">
                    {{ formatDateTime(item.created_at) }}
                  </span>
                </span>
                <span
                  v-if="!item.is_read"
                  class="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-brand-500"
                />
              </button>
            </li>
          </ul>
        </div>
      </div>
    </Transition>
  </div>
</template>

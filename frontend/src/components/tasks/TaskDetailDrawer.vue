<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from 'vue'
import {
  Activity,
  AtSign,
  CalendarDays,
  Download,
  MessageSquare,
  Paperclip,
  Pencil,
  Plus,
  Tag as TagIcon,
  Trash2,
  Upload,
  X,
} from 'lucide-vue-next'

import { attachmentsApi } from '@/api/attachments'
import { commentsApi } from '@/api/comments'
import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import { TASK_PRIORITY_META, TASK_STATUS_META } from '@/lib/constants'
import { dueMeta, formatDate, formatDateTime, formatFileSize } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type {
  ActivityAction,
  Attachment,
  ProjectMember,
  Task,
  TaskActivity,
  TaskComment,
} from '@/types'

const props = withDefaults(
  defineProps<{
    open: boolean
    task: Task | null
    members: ProjectMember[]
    isOwner?: boolean
  }>(),
  { isOwner: false },
)

const emit = defineEmits<{
  'update:open': [value: boolean]
}>()

const auth = useAuthStore()
const toast = useToastStore()

const comments = ref<TaskComment[]>([])
const activities = ref<TaskActivity[]>([])
const attachments = ref<Attachment[]>([])
const loading = ref(false)
const error = ref('')
const draft = ref('')
const posting = ref(false)
const mentionOpen = ref(false)
const composer = ref<HTMLTextAreaElement | null>(null)
const attachmentInput = ref<HTMLInputElement | null>(null)
const uploading = ref(false)
const downloadingId = ref<number | null>(null)

// 打开抽屉时的并发加载可能晚于用户操作返回，用版本号丢弃过期响应
let loadVersion = 0

const ACCEPTED_FILES =
  '.png,.jpg,.jpeg,.gif,.webp,.pdf,.docx,.xlsx,.pptx,.txt,.zip'

const FIELD_LABELS: Record<string, string> = {
  title: '标题',
  description: '描述',
  status: '状态',
  priority: '优先级',
  assignee_id: '负责人',
  due_date: '截止日期',
  tags: '标签',
}

const statusLabel = computed(() => TASK_STATUS_META[props.task?.status ?? 'todo'].label)
const priorityLabel = computed(
  () => TASK_PRIORITY_META[props.task?.priority ?? 'medium'].label,
)
const assignee = computed(() =>
  props.task?.assignee_id
    ? props.members.find((member) => member.user_id === props.task?.assignee_id) ?? null
    : null,
)
const due = computed(() => dueMeta(props.task?.due_date, props.task?.status))

function close(): void {
  emit('update:open', false)
}

function memberName(value: string | null): string {
  if (!value) return '未分配'
  const member = props.members.find((item) => String(item.user_id) === value)
  return member?.username ?? `成员 #${value}`
}

function statusText(value: string | null): string {
  const meta = TASK_STATUS_META[value as keyof typeof TASK_STATUS_META]
  return meta?.label ?? value ?? '未设置'
}

function priorityText(value: string | null): string {
  const meta = TASK_PRIORITY_META[value as keyof typeof TASK_PRIORITY_META]
  return meta?.label ?? value ?? '未设置'
}

function activityText(item: TaskActivity): string {
  const label = item.field ? FIELD_LABELS[item.field] ?? item.field : ''
  switch (item.action) {
    case 'created':
      return `创建了任务「${item.to_value ?? props.task?.title ?? ''}」`
    case 'commented':
      return '发表了评论'
    case 'tag_added':
      return `添加了标签「${item.to_value ?? ''}」`
    case 'tag_removed':
      return `移除了标签「${item.from_value ?? ''}」`
    case 'attachment_added':
      return `上传了附件「${item.to_value ?? ''}」`
    case 'attachment_removed':
      return `删除了附件「${item.from_value ?? ''}」`
    default:
      break
  }
  if (item.field === 'status') {
    return `将状态从「${statusText(item.from_value)}」改为「${statusText(item.to_value)}」`
  }
  if (item.field === 'priority') {
    return `将优先级从「${priorityText(item.from_value)}」改为「${priorityText(item.to_value)}」`
  }
  if (item.field === 'assignee_id') {
    return `将负责人从「${memberName(item.from_value)}」改为「${memberName(item.to_value)}」`
  }
  return `更新了${label}：${item.from_value ?? '空'} → ${item.to_value ?? '空'}`
}

function actionIcon(action: ActivityAction) {
  if (action === 'commented') return MessageSquare
  if (action === 'created') return Plus
  if (action === 'tag_added' || action === 'tag_removed') return TagIcon
  if (action === 'attachment_added' || action === 'attachment_removed') return Paperclip
  return Pencil
}

function canDeleteComment(comment: TaskComment): boolean {
  return comment.author.id === auth.user?.id || props.isOwner
}

function canDeleteAttachment(attachment: Attachment): boolean {
  return attachment.uploader_id === auth.user?.id || props.isOwner
}

async function refreshComments(): Promise<void> {
  if (!props.task) return
  const page = await commentsApi.list(props.task.id)
  comments.value = page.items
}

async function refreshAttachments(): Promise<void> {
  if (!props.task) return
  attachments.value = await attachmentsApi.list(props.task.id)
}

async function refreshActivities(): Promise<void> {
  if (!props.task) return
  const page = await commentsApi.activities(props.task.id)
  activities.value = page.items
}

async function load(): Promise<void> {
  if (!props.task) return
  const version = ++loadVersion
  loading.value = true
  error.value = ''
  try {
    const [commentPage, activityPage, attachmentList] = await Promise.all([
      commentsApi.list(props.task.id),
      commentsApi.activities(props.task.id),
      attachmentsApi.list(props.task.id),
    ])
    if (version !== loadVersion) return
    comments.value = commentPage.items
    activities.value = activityPage.items
    attachments.value = attachmentList
  } catch (err) {
    if (version === loadVersion) error.value = getErrorMessage(err)
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

async function submitComment(): Promise<void> {
  const body = draft.value.trim()
  if (!body || !props.task || posting.value) return
  posting.value = true
  try {
    await commentsApi.create(props.task.id, body)
    draft.value = ''
    mentionOpen.value = false
    // 使打开抽屉时尚未返回的 load 失效，再以服务端列表为准刷新
    loadVersion += 1
    await Promise.all([refreshComments(), refreshActivities()])
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    posting.value = false
  }
}

async function removeComment(comment: TaskComment): Promise<void> {
  if (!window.confirm('确定删除这条评论吗？')) return
  try {
    await commentsApi.remove(comment.id)
    comments.value = comments.value.filter((item) => item.id !== comment.id)
    await refreshActivities()
    toast.success('评论已删除')
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

async function onAttachmentPicked(event: Event): Promise<void> {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file || !props.task || uploading.value) return
  input.value = ''
  if (file.size === 0) {
    toast.error('文件内容为空（可能尚未从云端下载完成），请重新选择')
    return
  }
  uploading.value = true
  try {
    await attachmentsApi.upload(props.task.id, file)
    loadVersion += 1
    await Promise.all([refreshAttachments(), refreshActivities()])
    toast.success('附件已上传')
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    uploading.value = false
  }
}

async function downloadAttachment(attachment: Attachment): Promise<void> {
  if (downloadingId.value) return
  downloadingId.value = attachment.id
  try {
    await attachmentsApi.download(attachment)
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    downloadingId.value = null
  }
}

async function removeAttachment(attachment: Attachment): Promise<void> {
  if (!window.confirm(`确定删除附件「${attachment.file_name}」吗？`)) return
  try {
    await attachmentsApi.remove(attachment.id)
    attachments.value = attachments.value.filter((item) => item.id !== attachment.id)
    await refreshActivities()
    toast.success('附件已删除')
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

async function insertMention(username: string): Promise<void> {
  const token = `@${username} `
  const textarea = composer.value
  const value = draft.value
  const start = textarea?.selectionStart ?? value.length
  const end = textarea?.selectionEnd ?? start
  draft.value = value.slice(0, start) + token + value.slice(end)
  mentionOpen.value = false
  await nextTick()
  if (textarea) {
    textarea.focus()
    const caret = start + token.length
    textarea.setSelectionRange(caret, caret)
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.open) close()
}

watch(
  () => [props.open, props.task?.id] as const,
  ([open]) => {
    document.body.style.overflow = open ? 'hidden' : ''
    if (!open) return
    draft.value = ''
    mentionOpen.value = false
    comments.value = []
    activities.value = []
    attachments.value = []
    void load()
  },
  { immediate: true },
)

window.addEventListener('keydown', onKeydown)
onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="open && task"
        class="fixed inset-0 z-40"
        role="dialog"
        aria-modal="true"
        :aria-label="`任务详情：${task.title}`"
      >
        <div
          class="absolute inset-0 bg-ink-950/35 backdrop-blur-[2px]"
          aria-hidden="true"
          @click="close"
        />
        <aside class="absolute inset-y-0 right-0 flex w-full max-w-md flex-col bg-white shadow-2xl">
          <header class="flex items-start justify-between gap-3 border-b border-line px-5 py-4">
            <div class="min-w-0">
              <p class="text-[10px] font-semibold tracking-[0.08em] text-ink-400 uppercase">
                任务详情
              </p>
              <h2 class="mt-1 truncate text-[15px] font-semibold text-ink-950">{{ task.title }}</h2>
            </div>
            <button
              type="button"
              class="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700"
              aria-label="关闭任务详情"
              @click="close"
            >
              <X class="h-4 w-4" />
            </button>
          </header>

          <div class="flex-1 space-y-5 overflow-y-auto px-5 py-4">
            <div class="space-y-2.5">
              <div class="flex flex-wrap items-center gap-1.5">
                <span
                  class="rounded-md px-1.5 py-0.5 text-[10px] font-semibold"
                  :class="TASK_PRIORITY_META[task.priority].className"
                >
                  {{ priorityLabel }}
                </span>
                <span
                  class="rounded-md px-1.5 py-0.5 text-[10px] font-medium"
                  :class="TASK_STATUS_META[task.status].soft"
                >
                  {{ statusLabel }}
                </span>
                <span
                  class="inline-flex items-center gap-1 text-[10.5px]"
                  :class="{
                    'text-red-600': due.tone === 'danger',
                    'text-amber-600': due.tone === 'warning',
                    'text-ink-400': due.tone === 'muted',
                  }"
                >
                  <CalendarDays class="h-3 w-3" />
                  {{ task.due_date ? formatDate(task.due_date) : '无截止日期' }}
                </span>
              </div>

              <p v-if="task.description" class="whitespace-pre-wrap text-[12.5px] leading-5 text-ink-600">
                {{ task.description }}
              </p>
              <p v-else class="text-[12px] text-ink-400">暂无任务描述。</p>

              <div class="flex flex-wrap items-center gap-2">
                <div class="flex items-center gap-1.5">
                  <AppAvatar v-if="assignee" :name="assignee.username" size="xs" />
                  <span class="text-[11px] text-ink-500">
                    {{ assignee?.username ?? '未分配' }}
                  </span>
                </div>
                <span
                  v-for="tag in task.tags"
                  :key="tag.id"
                  class="rounded-full px-1.5 py-0.5 text-[10px] font-medium"
                  :style="{ backgroundColor: `${tag.color}1f`, color: tag.color }"
                >
                  {{ tag.name }}
                </span>
              </div>
            </div>

            <div
              v-if="error"
              class="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-[12px] text-red-700"
              role="alert"
            >
              {{ error }}
              <button type="button" class="ml-2 underline" @click="load">重试</button>
            </div>

            <section class="border-t border-line pt-4">
              <div class="flex items-center justify-between">
                <h3 class="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-700">
                  <Paperclip class="h-3.5 w-3.5 text-ink-400" />
                  附件
                </h3>
                <div class="flex items-center gap-2">
                  <span class="text-[10.5px] text-ink-400">{{ attachments.length }} 个</span>
                  <button
                    type="button"
                    class="inline-flex items-center gap-1 rounded-lg border border-line bg-white px-2 py-1 text-[11px] font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-900 disabled:opacity-50"
                    :disabled="uploading"
                    @click="attachmentInput?.click()"
                  >
                    <Upload class="h-3 w-3" />
                    {{ uploading ? '上传中…' : '上传附件' }}
                  </button>
                </div>
              </div>

              <input
                ref="attachmentInput"
                type="file"
                class="hidden"
                :accept="ACCEPTED_FILES"
                @change="onAttachmentPicked"
              />

              <p v-if="loading" class="mt-3 text-[11.5px] text-ink-400">加载中…</p>
              <p v-else-if="!attachments.length" class="mt-3 text-[11.5px] text-ink-400">
                暂无附件，单个文件不超过 10MB。
              </p>

              <ul v-else class="mt-3 space-y-2">
                <li
                  v-for="item in attachments"
                  :key="item.id"
                  class="flex items-center gap-2 rounded-xl border border-line/80 bg-white px-2.5 py-2"
                >
                  <span
                    class="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-ink-100/60 text-ink-500"
                  >
                    <Paperclip class="h-3.5 w-3.5" />
                  </span>
                  <div class="min-w-0 flex-1">
                    <p class="truncate text-[11.5px] font-medium text-ink-800">
                      {{ item.file_name }}
                    </p>
                    <p class="text-[10px] text-ink-400">
                      {{ formatFileSize(item.size_bytes) }} ·
                      {{ formatDateTime(item.created_at) }}
                    </p>
                  </div>
                  <button
                    type="button"
                    class="grid h-7 w-7 place-items-center rounded-md text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-800 disabled:opacity-40"
                    :disabled="downloadingId === item.id"
                    :aria-label="`下载 ${item.file_name}`"
                    @click="downloadAttachment(item)"
                  >
                    <Download class="h-3.5 w-3.5" />
                  </button>
                  <button
                    v-if="canDeleteAttachment(item)"
                    type="button"
                    class="grid h-7 w-7 place-items-center rounded-md text-ink-400 transition hover:bg-red-50 hover:text-red-600"
                    :aria-label="`删除 ${item.file_name}`"
                    @click="removeAttachment(item)"
                  >
                    <Trash2 class="h-3.5 w-3.5" />
                  </button>
                </li>
              </ul>
            </section>

            <section class="border-t border-line pt-4">
              <div class="flex items-center justify-between">
                <h3 class="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-700">
                  <MessageSquare class="h-3.5 w-3.5 text-ink-400" />
                  评论
                </h3>
                <span class="text-[10.5px] text-ink-400">{{ comments.length }} 条</span>
              </div>

              <p v-if="loading" class="mt-3 text-[11.5px] text-ink-400">加载中…</p>
              <p v-else-if="!comments.length" class="mt-3 text-[11.5px] text-ink-400">
                还没有评论，先说说你的想法。
              </p>

              <ul class="mt-3 space-y-2.5">
                <li
                  v-for="comment in comments"
                  :key="comment.id"
                  class="rounded-2xl border border-line/80 bg-ink-100/30 px-3 py-2.5"
                >
                  <div class="flex items-center gap-2">
                    <AppAvatar :name="comment.author.username" size="xs" />
                    <span class="text-[11.5px] font-medium text-ink-800">
                      {{ comment.author.username }}
                    </span>
                    <span class="text-[10px] text-ink-400">
                      {{ formatDateTime(comment.created_at) }}
                    </span>
                    <button
                      v-if="canDeleteComment(comment)"
                      type="button"
                      class="ml-auto grid h-6 w-6 place-items-center rounded-md text-ink-400 transition hover:bg-red-50 hover:text-red-600"
                      aria-label="删除评论"
                      @click="removeComment(comment)"
                    >
                      <Trash2 class="h-3 w-3" />
                    </button>
                  </div>
                  <p class="mt-2 whitespace-pre-wrap text-[12.5px] leading-5 text-ink-700">
                    {{ comment.body }}
                  </p>
                  <p v-if="comment.mentions.length" class="mt-1.5 text-[10.5px] text-ink-400">
                    提及：{{ comment.mentions.map((user) => `@${user.username}`).join(' ') }}
                  </p>
                </li>
              </ul>

              <form class="mt-3" novalidate @submit.prevent="submitComment">
                <textarea
                  ref="composer"
                  v-model="draft"
                  rows="3"
                  maxlength="2000"
                  placeholder="写下评论，用 @ 提及项目成员"
                  class="field min-h-20 resize-none text-[12.5px]"
                  @input="mentionOpen = false"
                />
                <div class="mt-2 flex items-center justify-between gap-2">
                  <div class="relative">
                    <button
                      type="button"
                      class="inline-flex items-center gap-1 rounded-lg border border-line bg-white px-2 py-1 text-[11px] font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-900"
                      @click="mentionOpen = !mentionOpen"
                    >
                      <AtSign class="h-3 w-3" />
                      提及成员
                    </button>
                    <div
                      v-if="mentionOpen"
                      class="absolute bottom-full left-0 z-10 mb-1 max-h-48 w-52 overflow-y-auto rounded-xl border border-line bg-white p-1 shadow-lg"
                    >
                      <button
                        v-for="member in members"
                        :key="member.user_id"
                        type="button"
                        class="flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[11.5px] text-ink-700 transition hover:bg-ink-900/5"
                        @click="insertMention(member.username)"
                      >
                        <AppAvatar :name="member.username" size="xs" />
                        {{ member.username }}
                      </button>
                    </div>
                  </div>
                  <AppButton
                    type="submit"
                    size="sm"
                    :loading="posting"
                    :disabled="!draft.trim()"
                  >
                    发表
                  </AppButton>
                </div>
              </form>
            </section>

            <section class="border-t border-line pt-4">
              <h3 class="inline-flex items-center gap-1.5 text-xs font-semibold text-ink-700">
                <Activity class="h-3.5 w-3.5 text-ink-400" />
                活动日志
              </h3>

              <p v-if="!loading && !activities.length" class="mt-3 text-[11.5px] text-ink-400">
                暂无动态。
              </p>

              <ol class="mt-3 space-y-3">
                <li v-for="item in activities" :key="item.id" class="flex gap-2.5">
                  <span
                    class="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full bg-ink-900/5 text-ink-400"
                  >
                    <component :is="actionIcon(item.action)" class="h-3 w-3" />
                  </span>
                  <div class="min-w-0">
                    <p class="text-[11.5px] leading-5 text-ink-600">
                      <span class="font-medium text-ink-800">
                        {{ item.actor_username ?? '系统' }}
                      </span>
                      {{ activityText(item) }}
                    </p>
                    <p class="text-[10px] text-ink-400">{{ formatDateTime(item.created_at) }}</p>
                  </div>
                </li>
              </ol>
            </section>
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

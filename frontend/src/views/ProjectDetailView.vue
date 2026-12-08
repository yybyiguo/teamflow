<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  ArrowLeft,
  CalendarDays,
  Plus,
  UserPlus,
  Users,
} from 'lucide-vue-next'

import { projectsApi } from '@/api/projects'
import { tasksApi } from '@/api/tasks'
import TaskCard from '@/components/tasks/TaskCard.vue'
import TaskModal from '@/components/tasks/TaskModal.vue'
import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppModal from '@/components/ui/AppModal.vue'
import { ROLE_META, TASK_STATUS_META, TASK_STATUS_ORDER } from '@/lib/constants'
import { formatDate, progressPercent } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useToastStore } from '@/stores/toast'
import type {
  ProjectDetail,
  ProjectRole,
  Task,
  TaskPayload,
  TaskStatus,
} from '@/types'

const route = useRoute()
const toast = useToastStore()

const projectId = computed(() => String(route.params.id))
const project = ref<ProjectDetail | null>(null)
const tasks = ref<Task[]>([])
const loading = ref(true)
const error = ref('')

const taskModalOpen = ref(false)
const editingTask = ref<Task | null>(null)
const defaultStatus = ref<TaskStatus>('todo')
const savingTask = ref(false)
const movingTaskId = ref<string | null>(null)

const memberModalOpen = ref(false)
const inviteEmail = ref('')
const inviteRole = ref<'member' | 'admin'>('member')
const inviteError = ref('')
const inviting = ref(false)

const columns = TASK_STATUS_ORDER.map((status) => ({
  status,
  ...TASK_STATUS_META[status],
}))

const tasksByStatus = computed<Record<TaskStatus, Task[]>>(() => {
  const grouped: Record<TaskStatus, Task[]> = { todo: [], in_progress: [], done: [] }
  for (const task of tasks.value) grouped[task.status].push(task)
  return grouped
})

const progress = computed(() =>
  project.value
    ? progressPercent(project.value.completed_task_count, project.value.task_count)
    : 0,
)
const canManageMembers = computed(
  () => project.value?.role === 'owner' || project.value?.role === 'admin',
)

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  error.value = ''
  try {
    const [projectData, taskData] = await Promise.all([
      projectsApi.get(projectId.value),
      tasksApi.list(projectId.value),
    ])
    project.value = projectData
    tasks.value = taskData
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}

function openCreate(status: TaskStatus = 'todo'): void {
  editingTask.value = null
  defaultStatus.value = status
  taskModalOpen.value = true
}

function openEdit(task: Task): void {
  editingTask.value = task
  taskModalOpen.value = true
}

async function saveTask(payload: TaskPayload): Promise<void> {
  savingTask.value = true
  try {
    if (editingTask.value) {
      await tasksApi.update(projectId.value, editingTask.value.id, payload)
      toast.success('任务已更新')
    } else {
      await tasksApi.create(projectId.value, payload)
      toast.success('任务已创建')
    }
    taskModalOpen.value = false
    await load(true)
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    savingTask.value = false
  }
}

async function removeTask(task: Task): Promise<void> {
  if (!window.confirm(`确定删除任务「${task.title}」吗？`)) return
  try {
    await tasksApi.remove(projectId.value, task.id)
    taskModalOpen.value = false
    toast.success('任务已删除')
    await load(true)
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

async function moveTask(task: Task, direction: -1 | 1): Promise<void> {
  const index = TASK_STATUS_ORDER.indexOf(task.status)
  const next = TASK_STATUS_ORDER[index + direction]
  if (!next || movingTaskId.value) return
  movingTaskId.value = task.id
  try {
    await tasksApi.update(projectId.value, task.id, { status: next })
    await load(true)
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    movingTaskId.value = null
  }
}

function openMemberModal(): void {
  inviteEmail.value = ''
  inviteRole.value = 'member'
  inviteError.value = ''
  memberModalOpen.value = true
}

async function inviteMember(): Promise<void> {
  if (!inviteEmail.value.trim()) {
    inviteError.value = '请输入对方注册时使用的邮箱'
    return
  }
  inviting.value = true
  inviteError.value = ''
  try {
    await projectsApi.addMember(projectId.value, {
      email: inviteEmail.value.trim(),
      role: inviteRole.value as ProjectRole,
    })
    memberModalOpen.value = false
    toast.success('成员已加入项目')
    await load(true)
  } catch (err) {
    inviteError.value = getErrorMessage(err)
  } finally {
    inviting.value = false
  }
}

watch(
  projectId,
  () => {
    project.value = null
    tasks.value = []
    void load()
  },
)

onMounted(() => load())
</script>

<template>
  <div>
    <RouterLink
      :to="{ name: 'projects' }"
      class="inline-flex items-center gap-1.5 text-xs font-medium text-ink-500 transition hover:text-ink-900"
    >
      <ArrowLeft class="h-3.5 w-3.5" />
      所有项目
    </RouterLink>

    <div v-if="loading && !project" class="mt-4">
      <div class="surface h-52 animate-pulse p-6">
        <div class="h-8 w-64 rounded bg-ink-100" />
        <div class="mt-4 h-3 w-96 max-w-full rounded bg-ink-100" />
        <div class="mt-8 h-2 w-full rounded bg-ink-100" />
      </div>
      <div class="mt-6 grid gap-4 lg:grid-cols-3">
        <div v-for="index in 3" :key="index" class="h-80 animate-pulse rounded-3xl bg-white/60" />
      </div>
    </div>

    <div
      v-else-if="error && !project"
      class="surface mt-4 flex flex-col items-center px-6 py-16 text-center"
    >
      <p class="text-base font-semibold text-ink-900">{{ error }}</p>
      <p class="mt-2 text-sm text-ink-400">它可能已被删除，或你没有访问权限。</p>
      <RouterLink :to="{ name: 'projects' }" class="mt-5">
        <AppButton variant="secondary" size="sm">返回项目列表</AppButton>
      </RouterLink>
    </div>

    <template v-else-if="project">
      <div class="surface mt-4 overflow-hidden">
        <div class="h-1.5" :style="{ backgroundColor: project.color }" />
        <div class="p-5 sm:p-7">
          <div class="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
            <div class="flex min-w-0 gap-4">
              <span
                class="grid h-14 w-14 shrink-0 place-items-center rounded-2xl text-xl font-bold"
                :style="{ backgroundColor: `${project.color}1a`, color: project.color }"
              >
                {{ project.name.slice(0, 1) }}
              </span>
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-2">
                  <h1
                    class="truncate text-[24px] leading-tight font-semibold tracking-[-0.03em] text-ink-950 sm:text-[28px]"
                  >
                    {{ project.name }}
                  </h1>
                  <span
                    v-if="project.status === 'archived'"
                    class="rounded-md bg-ink-900/5 px-2 py-0.5 text-[10px] font-medium text-ink-500"
                  >
                    已归档
                  </span>
                  <span class="rounded-md bg-brand-50 px-2 py-0.5 text-[10px] font-medium text-brand-700">
                    {{ ROLE_META[project.role] }}
                  </span>
                </div>
                <p class="mt-2 max-w-2xl text-sm leading-6 text-ink-500">
                  {{ project.description || '这个项目还没有描述。' }}
                </p>
                <div class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px] text-ink-400">
                  <span class="inline-flex items-center gap-1.5">
                    <CalendarDays class="h-3.5 w-3.5" />
                    截止 {{ project.due_date ? formatDate(project.due_date) : '未设置' }}
                  </span>
                  <span class="inline-flex items-center gap-1.5">
                    <Users class="h-3.5 w-3.5" />
                    {{ project.member_count }} 位成员
                  </span>
                </div>
              </div>
            </div>

            <div class="flex shrink-0 items-center gap-2">
              <AppButton @click="openCreate('todo')">
                <template #icon>
                  <Plus class="h-4 w-4" />
                </template>
                添加任务
              </AppButton>
            </div>
          </div>

          <div
            class="mt-6 flex flex-col gap-4 border-t border-line pt-5 sm:flex-row sm:items-center sm:justify-between"
          >
            <div class="flex items-center gap-3">
              <div class="flex -space-x-1">
                <AppAvatar
                  v-for="member in project.members.slice(0, 5)"
                  :key="member.user.id"
                  :name="member.user.full_name"
                  :src="member.user.avatar_url"
                  size="sm"
                />
              </div>
              <button
                v-if="canManageMembers"
                type="button"
                class="inline-flex items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 py-1.5 text-[11px] font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-900"
                @click="openMemberModal"
              >
                <UserPlus class="h-3.5 w-3.5" />
                邀请成员
              </button>
            </div>

            <div class="flex items-center gap-3 sm:w-72">
              <div class="h-1.5 flex-1 overflow-hidden rounded-full bg-ink-100">
                <div
                  class="h-full rounded-full transition-all duration-500"
                  :style="{ width: `${progress}%`, backgroundColor: project.color }"
                />
              </div>
              <span class="shrink-0 text-[11px] font-medium text-ink-500">
                {{ project.completed_task_count }} / {{ project.task_count }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div class="mt-6 grid gap-4 lg:grid-cols-3">
        <section
          v-for="column in columns"
          :key="column.status"
          class="flex min-h-[380px] flex-col rounded-3xl border border-line/80 bg-ink-100/35 p-3"
        >
          <div class="flex items-center justify-between px-1.5 py-1">
            <div class="flex items-center gap-2">
              <span class="h-2 w-2 rounded-full" :class="column.dot" />
              <h2 class="text-xs font-semibold text-ink-700">{{ column.label }}</h2>
              <span class="rounded-md bg-white px-1.5 py-0.5 text-[10px] font-medium text-ink-400">
                {{ tasksByStatus[column.status].length }}
              </span>
            </div>
            <button
              type="button"
              class="grid h-6 w-6 place-items-center rounded-md text-ink-400 transition hover:bg-white hover:text-ink-800"
              :aria-label="`在${column.label}中添加任务`"
              @click="openCreate(column.status)"
            >
              <Plus class="h-3.5 w-3.5" />
            </button>
          </div>

          <div class="mt-2 flex flex-1 flex-col gap-2.5">
            <TaskCard
              v-for="task in tasksByStatus[column.status]"
              :key="task.id"
              :task="task"
              :class="movingTaskId === task.id ? 'pointer-events-none opacity-60' : ''"
              @edit="openEdit"
              @move="moveTask"
            />

            <button
              v-if="!tasksByStatus[column.status].length"
              type="button"
              class="flex flex-1 flex-col items-center justify-center rounded-2xl border border-dashed border-ink-300/60 px-4 py-10 text-center transition hover:border-ink-300 hover:bg-white/60"
              @click="openCreate(column.status)"
            >
              <span class="text-xs font-medium text-ink-500">暂无任务</span>
              <span class="mt-1 text-[11px] text-ink-400">点击添加第一项</span>
            </button>

            <button
              v-else
              type="button"
              class="flex items-center justify-center gap-1.5 rounded-xl border border-dashed border-transparent py-2 text-[11px] font-medium text-ink-400 transition hover:border-ink-300/60 hover:bg-white/50 hover:text-ink-700"
              @click="openCreate(column.status)"
            >
              <Plus class="h-3 w-3" />
              添加任务
            </button>
          </div>
        </section>
      </div>

      <TaskModal
        :open="taskModalOpen"
        :task="editingTask"
        :members="project.members"
        :default-status="defaultStatus"
        :saving="savingTask"
        @update:open="taskModalOpen = $event"
        @submit="saveTask"
        @remove="removeTask"
      />

      <AppModal
        :model-value="memberModalOpen"
        title="邀请成员"
        description="对方需要先拥有 TeamFlow 账号。"
        @update:model-value="memberModalOpen = $event"
      >
        <form class="space-y-4" novalidate @submit.prevent="inviteMember">
          <div
            v-if="inviteError"
            class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
            role="alert"
          >
            {{ inviteError }}
          </div>
          <AppInput
            v-model="inviteEmail"
            label="成员邮箱"
            type="email"
            placeholder="teammate@company.com"
            :error="inviteError === '请输入对方注册时使用的邮箱' ? inviteError : ''"
            required
            @input="inviteError = ''"
          />
          <div>
            <label for="invite-role" class="field-label">项目角色</label>
            <select id="invite-role" v-model="inviteRole" class="field">
              <option value="member">成员 · 可查看和编辑任务</option>
              <option value="admin">管理员 · 可管理成员与项目</option>
            </select>
          </div>
        </form>

        <template #footer>
          <AppButton variant="secondary" @click="memberModalOpen = false">取消</AppButton>
          <AppButton :loading="inviting" @click="inviteMember">发送邀请</AppButton>
        </template>
      </AppModal>
    </template>
  </div>
</template>

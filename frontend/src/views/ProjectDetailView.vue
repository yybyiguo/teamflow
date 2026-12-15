<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import {
  Archive,
  ArrowLeft,
  CalendarDays,
  Pencil,
  Plus,
  RotateCcw,
  Tags,
  Trash2,
  UserPlus,
  Users,
  X,
} from 'lucide-vue-next'

import { projectsApi } from '@/api/projects'
import { tagsApi } from '@/api/tags'
import { tasksApi } from '@/api/tasks'
import TaskCard from '@/components/tasks/TaskCard.vue'
import TaskDetailDrawer from '@/components/tasks/TaskDetailDrawer.vue'
import TaskModal from '@/components/tasks/TaskModal.vue'
import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppModal from '@/components/ui/AppModal.vue'
import { ROLE_META, TASK_STATUS_META, TASK_STATUS_ORDER } from '@/lib/constants'
import { formatDate, progressPercent, projectAccent } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type {
  MemberRole,
  Project,
  ProjectMember,
  Tag,
  Task,
  TaskPayload,
  TaskStatus,
} from '@/types'

const route = useRoute()
const auth = useAuthStore()
const toast = useToastStore()

const projectId = computed(() => Number(route.params.id))
const project = ref<Project | null>(null)
const members = ref<ProjectMember[]>([])
const tags = ref<Tag[]>([])
const tasks = ref<Task[]>([])
const loading = ref(true)
const error = ref('')

const filters = reactive<{
  tagIds: number[]
  dueFrom: string
  dueTo: string
  sortBy: 'created_at' | 'updated_at' | 'due_date' | 'priority'
}>({
  tagIds: [],
  dueFrom: '',
  dueTo: '',
  sortBy: 'created_at',
})

const tagModalOpen = ref(false)
const newTagName = ref('')
const newTagColor = ref('#0f9f7f')
const tagError = ref('')
const savingTag = ref(false)

const taskModalOpen = ref(false)
const editingTask = ref<Task | null>(null)
const detailTask = ref<Task | null>(null)
const detailOpen = ref(false)
const defaultStatus = ref<TaskStatus>('todo')
const savingTask = ref(false)
const movingTaskId = ref<number | null>(null)
const draggingTaskId = ref<number | null>(null)
const dragOverStatus = ref<TaskStatus | null>(null)

const membersModalOpen = ref(false)
const inviteValue = ref('')
const inviteError = ref('')
const inviting = ref(false)

const editModalOpen = ref(false)
const editForm = ref({ name: '', description: '' })
const editError = ref('')
const savingProject = ref(false)

const columns = TASK_STATUS_ORDER.map((status) => ({
  status,
  ...TASK_STATUS_META[status],
}))

const isOwner = computed(() => project.value?.owner_id === auth.user?.id)
const role = computed<MemberRole>(() => (isOwner.value ? 'owner' : 'member'))
const accent = computed(() =>
  project.value ? projectAccent(project.value.key) : { solid: '#0f9f7f', soft: '#0f9f7f1a' },
)

const memberById = computed(
  () => new Map(members.value.map((member) => [member.user_id, member])),
)

const tasksByStatus = computed<Record<TaskStatus, Task[]>>(() => {
  const grouped: Record<TaskStatus, Task[]> = { todo: [], in_progress: [], done: [] }
  for (const task of tasks.value) grouped[task.status].push(task)
  return grouped
})

const progress = computed(() =>
  project.value
    ? progressPercent(project.value.done_task_count, project.value.task_count)
    : 0,
)

const hasFilters = computed(
  () =>
    filters.tagIds.length > 0 ||
    Boolean(filters.dueFrom) ||
    Boolean(filters.dueTo) ||
    filters.sortBy !== 'created_at',
)

function canDeleteTask(task: Task): boolean {
  return task.creator_id === auth.user?.id || isOwner.value
}

async function loadTasks(): Promise<void> {
  const page = await tasksApi.list(projectId.value, {
    page_size: 100,
    sort_by: filters.sortBy,
    order: 'desc',
    ...(filters.tagIds.length ? { tag_ids: filters.tagIds } : {}),
    ...(filters.dueFrom ? { due_from: filters.dueFrom } : {}),
    ...(filters.dueTo ? { due_to: filters.dueTo } : {}),
  })
  tasks.value = page.items
}

async function load(silent = false): Promise<void> {
  if (!silent) loading.value = true
  error.value = ''
  try {
    const [projectData, memberData, tagData] = await Promise.all([
      projectsApi.get(projectId.value),
      projectsApi.listMembers(projectId.value),
      tagsApi.list(projectId.value),
    ])
    project.value = projectData
    members.value = memberData
    tags.value = tagData
    await loadTasks()
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}

function toggleFilterTag(tagId: number): void {
  const index = filters.tagIds.indexOf(tagId)
  if (index === -1) {
    filters.tagIds.push(tagId)
  } else {
    filters.tagIds.splice(index, 1)
  }
}

function resetFilters(): void {
  filters.tagIds = []
  filters.dueFrom = ''
  filters.dueTo = ''
  filters.sortBy = 'created_at'
}

async function reloadTasks(): Promise<void> {
  try {
    await loadTasks()
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

let filterTimer: number | undefined

watch(
  () => [filters.tagIds.join(','), filters.dueFrom, filters.dueTo, filters.sortBy],
  () => {
    if (loading.value) return
    window.clearTimeout(filterTimer)
    filterTimer = window.setTimeout(() => void reloadTasks(), 150)
  },
)

function openTags(): void {
  newTagName.value = ''
  newTagColor.value = '#0f9f7f'
  tagError.value = ''
  tagModalOpen.value = true
}

async function createTag(): Promise<void> {
  const name = newTagName.value.trim()
  if (!name) {
    tagError.value = '请填写标签名称'
    return
  }
  savingTag.value = true
  tagError.value = ''
  try {
    tags.value.push(await tagsApi.create(projectId.value, { name, color: newTagColor.value }))
    newTagName.value = ''
    toast.success('标签已创建')
  } catch (err) {
    tagError.value = getErrorMessage(err)
  } finally {
    savingTag.value = false
  }
}

async function renameTag(tag: Tag): Promise<void> {
  const name = window.prompt('修改标签名称', tag.name)?.trim()
  if (!name || name === tag.name) return
  try {
    const updated = await tagsApi.update(tag.id, { name })
    tags.value = tags.value.map((item) => (item.id === updated.id ? updated : item))
    await reloadTasks()
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

async function removeTag(tag: Tag): Promise<void> {
  if (!window.confirm(`删除标签「${tag.name}」？任务上的该标签会一并移除。`)) return
  try {
    await tagsApi.remove(tag.id)
    tags.value = tags.value.filter((item) => item.id !== tag.id)
    filters.tagIds = filters.tagIds.filter((id) => id !== tag.id)
    await loadTasks()
    toast.success('标签已删除')
  } catch (err) {
    toast.error(getErrorMessage(err))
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

function openDetail(task: Task): void {
  detailTask.value = task
  detailOpen.value = true
}

async function saveTask(payload: TaskPayload): Promise<void> {
  savingTask.value = true
  try {
    if (editingTask.value) {
      await tasksApi.update(editingTask.value.id, payload)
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
    await tasksApi.remove(task.id)
    taskModalOpen.value = false
    toast.success('任务已删除')
    await load(true)
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

function applyStatusLocally(taskId: number, from: TaskStatus, to: TaskStatus): void {
  const task = tasks.value.find((item) => item.id === taskId)
  if (task && task.status === from) task.status = to

  if (project.value) {
    if (from === 'done' && to !== 'done') {
      project.value.done_task_count = Math.max(0, project.value.done_task_count - 1)
    } else if (from !== 'done' && to === 'done') {
      project.value.done_task_count += 1
    }
  }
}

async function changeTaskStatus(task: Task, status: TaskStatus): Promise<void> {
  if (task.status === status || movingTaskId.value) return
  const previous = task.status
  movingTaskId.value = task.id
  applyStatusLocally(task.id, previous, status)
  try {
    await tasksApi.update(task.id, { status })
    await load(true)
  } catch (err) {
    applyStatusLocally(task.id, status, previous)
    toast.error(getErrorMessage(err))
  } finally {
    movingTaskId.value = null
  }
}

function moveTask(task: Task, direction: -1 | 1): void {
  const index = TASK_STATUS_ORDER.indexOf(task.status)
  const next = TASK_STATUS_ORDER[index + direction]
  if (!next) return
  void changeTaskStatus(task, next)
}

function onTaskDragStart(task: Task): void {
  draggingTaskId.value = task.id
}

function onTaskDragEnd(): void {
  draggingTaskId.value = null
  dragOverStatus.value = null
}

function onColumnDragOver(event: DragEvent, status: TaskStatus): void {
  event.preventDefault()
  if (event.dataTransfer) event.dataTransfer.dropEffect = 'move'
  if (dragOverStatus.value !== status) dragOverStatus.value = status
}

function onColumnDragLeave(status: TaskStatus): void {
  if (dragOverStatus.value === status) dragOverStatus.value = null
}

function onColumnDrop(status: TaskStatus): void {
  const taskId = draggingTaskId.value
  dragOverStatus.value = null
  if (taskId == null) return
  const task = tasks.value.find((item) => item.id === taskId)
  if (!task) return
  void changeTaskStatus(task, status)
}

async function toggleArchive(): Promise<void> {
  if (!project.value) return
  const archiving = project.value.status === 'active'
  if (!window.confirm(archiving ? '归档后项目仍可查看，确定归档吗？' : '确定恢复这个项目吗？')) {
    return
  }
  try {
    project.value = archiving
      ? await projectsApi.archive(project.value.id)
      : await projectsApi.unarchive(project.value.id)
    toast.success(archiving ? '项目已归档' : '项目已恢复')
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

function openMembers(): void {
  inviteValue.value = ''
  inviteError.value = ''
  membersModalOpen.value = true
}

function openEditProject(): void {
  if (!project.value) return
  editForm.value = {
    name: project.value.name,
    description: project.value.description ?? '',
  }
  editError.value = ''
  editModalOpen.value = true
}

async function saveProject(): Promise<void> {
  if (!project.value) return
  if (!editForm.value.name.trim()) {
    editError.value = '请填写项目名称'
    return
  }
  savingProject.value = true
  editError.value = ''
  try {
    project.value = await projectsApi.update(project.value.id, {
      name: editForm.value.name.trim(),
      description: editForm.value.description.trim() || null,
    })
    editModalOpen.value = false
    toast.success('项目已更新')
  } catch (err) {
    editError.value = getErrorMessage(err)
  } finally {
    savingProject.value = false
  }
}

async function inviteMember(): Promise<void> {
  const value = inviteValue.value.trim()
  if (!value) {
    inviteError.value = '请输入对方的邮箱或用户名'
    return
  }
  inviting.value = true
  inviteError.value = ''
  try {
    await projectsApi.addMember(
      projectId.value,
      value.includes('@') ? { email: value } : { username: value },
    )
    inviteValue.value = ''
    toast.success('成员已加入项目')
    await load(true)
  } catch (err) {
    inviteError.value = getErrorMessage(err)
  } finally {
    inviting.value = false
  }
}

async function removeMember(member: ProjectMember): Promise<void> {
  if (!window.confirm(`确定将「${member.username}」移出项目吗？`)) return
  try {
    await projectsApi.removeMember(projectId.value, member.user_id)
    toast.success('成员已移除')
    await load(true)
  } catch (err) {
    toast.error(getErrorMessage(err))
  }
}

watch(projectId, () => {
  project.value = null
  members.value = []
  tasks.value = []
  void load()
})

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
        <div class="h-1.5" :style="{ backgroundColor: accent.solid }" />
        <div class="p-5 sm:p-7">
          <div class="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
            <div class="flex min-w-0 gap-4">
              <span
                class="grid h-14 w-14 shrink-0 place-items-center rounded-2xl text-xl font-bold"
                :style="{ backgroundColor: accent.soft, color: accent.solid }"
              >
                {{ project.name.slice(0, 1) }}
              </span>
              <div class="min-w-0">
                <div class="flex flex-wrap items-center gap-2">
                  <h1 class="truncate text-[24px] leading-tight font-semibold tracking-[-0.03em] text-ink-950 sm:text-[28px]">
                    {{ project.name }}
                  </h1>
                  <span class="rounded-md bg-ink-900/5 px-2 py-0.5 font-mono text-[10px] font-medium text-ink-500">
                    {{ project.key }}
                  </span>
                  <span
                    v-if="project.status === 'archived'"
                    class="rounded-md bg-amber-50 px-2 py-0.5 text-[10px] font-medium text-amber-700"
                  >
                    已归档
                  </span>
                  <span class="rounded-md bg-brand-50 px-2 py-0.5 text-[10px] font-medium text-brand-700">
                    {{ ROLE_META[role] }}
                  </span>
                </div>
                <p class="mt-2 max-w-2xl text-sm leading-6 text-ink-500">
                  {{ project.description || '这个项目还没有描述。' }}
                </p>
                <div class="mt-3 flex flex-wrap items-center gap-x-5 gap-y-2 text-[11px] text-ink-400">
                  <span class="inline-flex items-center gap-1.5">
                    <CalendarDays class="h-3.5 w-3.5" />
                    更新于 {{ formatDate(project.updated_at) }}
                  </span>
                  <span class="inline-flex items-center gap-1.5">
                    <Users class="h-3.5 w-3.5" />
                    {{ project.member_count }} 位成员
                  </span>
                </div>
              </div>
            </div>

            <div class="flex shrink-0 flex-wrap items-center gap-2">
              <AppButton
                v-if="isOwner"
                variant="secondary"
                size="sm"
                @click="openEditProject"
              >
                <template #icon>
                  <Pencil class="h-4 w-4" />
                </template>
                编辑
              </AppButton>
              <AppButton
                v-if="isOwner"
                variant="secondary"
                size="sm"
                @click="toggleArchive"
              >
                <template #icon>
                  <RotateCcw v-if="project.status === 'archived'" class="h-4 w-4" />
                  <Archive v-else class="h-4 w-4" />
                </template>
                {{ project.status === 'archived' ? '恢复项目' : '归档' }}
              </AppButton>
              <AppButton size="sm" @click="openCreate('todo')">
                <template #icon>
                  <Plus class="h-4 w-4" />
                </template>
                添加任务
              </AppButton>
            </div>
          </div>

          <div class="mt-6 flex flex-col gap-4 border-t border-line pt-5 sm:flex-row sm:items-center sm:justify-between">
            <div class="flex items-center gap-3">
              <div class="flex -space-x-1">
                <AppAvatar
                  v-for="member in members.slice(0, 5)"
                  :key="member.user_id"
                  :name="member.username"
                  size="sm"
                />
              </div>
              <button
                type="button"
                class="inline-flex items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 py-1.5 text-[11px] font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-900"
                @click="openMembers"
              >
                <UserPlus class="h-3.5 w-3.5" />
                {{ isOwner ? '邀请成员' : '查看成员' }}
              </button>
            </div>

            <div class="flex items-center gap-3 sm:w-72">
              <div class="h-1.5 flex-1 overflow-hidden rounded-full bg-ink-100">
                <div
                  class="h-full rounded-full transition-all duration-500"
                  :style="{ width: `${progress}%`, backgroundColor: accent.solid }"
                />
              </div>
              <span class="shrink-0 text-[11px] font-medium text-ink-500">
                {{ project.done_task_count }} / {{ project.task_count }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div class="mt-6 flex flex-col gap-3 rounded-2xl border border-line bg-white/70 p-3.5 xl:flex-row xl:items-center xl:justify-between">
        <div class="flex flex-wrap items-center gap-2">
          <span class="inline-flex items-center gap-1.5 text-[11px] font-medium text-ink-500">
            <Tags class="h-3.5 w-3.5" />
            标签
          </span>
          <button
            v-for="tag in tags"
            :key="tag.id"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-[11px] font-medium transition"
            :class="
              filters.tagIds.includes(tag.id)
                ? 'border-transparent text-white'
                : 'border-line bg-white text-ink-500 hover:border-ink-300 hover:text-ink-800'
            "
            :style="filters.tagIds.includes(tag.id) ? { backgroundColor: tag.color } : undefined"
            @click="toggleFilterTag(tag.id)"
          >
            <span
              v-if="!filters.tagIds.includes(tag.id)"
              class="h-1.5 w-1.5 rounded-full"
              :style="{ backgroundColor: tag.color }"
            />
            {{ tag.name }}
          </button>
          <span v-if="!tags.length" class="text-[11px] text-ink-400">暂无标签</span>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <span class="text-[11px] text-ink-400">截止</span>
          <input
            v-model="filters.dueFrom"
            type="date"
            aria-label="截止日期起"
            class="h-8 rounded-lg border border-line bg-white px-2 text-[11px] text-ink-600"
          />
          <span class="text-[11px] text-ink-400">—</span>
          <input
            v-model="filters.dueTo"
            type="date"
            aria-label="截止日期止"
            class="h-8 rounded-lg border border-line bg-white px-2 text-[11px] text-ink-600"
          />
          <select
            v-model="filters.sortBy"
            aria-label="排序方式"
            class="h-8 rounded-lg border border-line bg-white px-2 text-[11px] text-ink-600"
          >
            <option value="created_at">最新创建</option>
            <option value="updated_at">最近更新</option>
            <option value="due_date">截止日期</option>
            <option value="priority">优先级</option>
          </select>
          <button
            v-if="hasFilters"
            type="button"
            class="inline-flex h-8 items-center gap-1 rounded-lg px-2 text-[11px] font-medium text-ink-500 transition hover:bg-ink-900/5 hover:text-ink-900"
            @click="resetFilters"
          >
            <X class="h-3 w-3" />
            清除筛选
          </button>
          <button
            type="button"
            class="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-white px-2.5 text-[11px] font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-900"
            @click="openTags"
          >
            <Tags class="h-3.5 w-3.5" />
            管理标签
          </button>
        </div>
      </div>

      <div class="mt-6 grid gap-4 lg:grid-cols-3">
        <section
          v-for="column in columns"
          :key="column.status"
          class="flex min-h-[380px] flex-col rounded-3xl border p-3 transition-colors"
          :class="
            dragOverStatus === column.status
              ? 'border-brand-400 bg-brand-50/50 ring-2 ring-brand-400/25'
              : 'border-line/80 bg-ink-100/35'
          "
          @dragover="onColumnDragOver($event, column.status)"
          @dragleave="onColumnDragLeave(column.status)"
          @drop="onColumnDrop(column.status)"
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
              :assignee="task.assignee_id ? memberById.get(task.assignee_id) : null"
              :class="[
                movingTaskId === task.id ? 'pointer-events-none opacity-60' : '',
                draggingTaskId === task.id ? 'opacity-50' : '',
              ]"
              @edit="openEdit"
              @open="openDetail"
              @move="moveTask"
              @drag-start="onTaskDragStart"
              @drag-end="onTaskDragEnd"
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
        :members="members"
        :tags="tags"
        :default-status="defaultStatus"
        :saving="savingTask"
        :can-delete="editingTask ? canDeleteTask(editingTask) : false"
        @update:open="taskModalOpen = $event"
        @submit="saveTask"
        @remove="removeTask"
      />

      <TaskDetailDrawer
        :open="detailOpen"
        :task="detailTask"
        :members="members"
        :is-owner="isOwner"
        @update:open="detailOpen = $event"
      />

      <AppModal
        :model-value="editModalOpen"
        title="编辑项目"
        description="项目 key 创建后不可修改。"
        @update:model-value="editModalOpen = $event"
      >
        <form class="space-y-4" novalidate @submit.prevent="saveProject">
          <div
            v-if="editError"
            class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
            role="alert"
          >
            {{ editError }}
          </div>
          <AppInput
            v-model="editForm.name"
            label="项目名称"
            maxlength="50"
            required
          />
          <div>
            <label for="edit-project-description" class="field-label">项目描述</label>
            <textarea
              id="edit-project-description"
              v-model="editForm.description"
              class="field min-h-24 resize-none"
              maxlength="5000"
            />
          </div>
        </form>

        <template #footer>
          <AppButton variant="secondary" @click="editModalOpen = false">取消</AppButton>
          <AppButton :loading="savingProject" @click="saveProject">保存</AppButton>
        </template>
      </AppModal>

      <AppModal
        :model-value="membersModalOpen"
        title="项目成员"
        description="成员可以查看项目、创建和编辑任务。"
        @update:model-value="membersModalOpen = $event"
      >
        <div class="space-y-4">
          <form v-if="isOwner" class="space-y-3" novalidate @submit.prevent="inviteMember">
            <div
              v-if="inviteError"
              class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
              role="alert"
            >
              {{ inviteError }}
            </div>
            <div class="flex items-end gap-2">
              <div class="flex-1">
                <AppInput
                  v-model="inviteValue"
                  label="邀请成员"
                  placeholder="邮箱或已注册用户名"
                  @input="inviteError = ''"
                />
              </div>
              <AppButton :loading="inviting" class="mb-0.5" @click="inviteMember">
                邀请
              </AppButton>
            </div>
            <p class="text-[11px] text-ink-400">对方需要先注册 TeamFlow 账号。</p>
          </form>

          <div class="divide-y divide-line/70 rounded-2xl border border-line">
            <div
              v-for="member in members"
              :key="member.user_id"
              class="flex items-center gap-3 px-4 py-3"
            >
              <AppAvatar :name="member.username" size="sm" />
              <div class="min-w-0 flex-1">
                <p class="truncate text-[13px] font-medium text-ink-800">{{ member.username }}</p>
                <p class="truncate text-[11px] text-ink-400">{{ member.email }}</p>
              </div>
              <span class="rounded-md bg-ink-900/5 px-1.5 py-0.5 text-[10px] font-medium text-ink-500">
                {{ ROLE_META[member.role] }}
              </span>
              <button
                v-if="isOwner && member.user_id !== project.owner_id"
                type="button"
                class="grid h-7 w-7 place-items-center rounded-md text-ink-400 transition hover:bg-red-50 hover:text-red-600"
                :aria-label="`移除 ${member.username}`"
                @click="removeMember(member)"
              >
                <X class="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>

        <template #footer>
          <AppButton variant="secondary" @click="membersModalOpen = false">关闭</AppButton>
        </template>
      </AppModal>

      <AppModal
        :model-value="tagModalOpen"
        title="标签管理"
        description="标签属于当前项目，可用于给任务分类和筛选。"
        @update:model-value="tagModalOpen = $event"
      >
        <div class="space-y-4">
          <form class="space-y-3" novalidate @submit.prevent="createTag">
            <div
              v-if="tagError"
              class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
              role="alert"
            >
              {{ tagError }}
            </div>
            <div class="flex items-end gap-2">
              <div class="flex-1">
                <AppInput
                  v-model="newTagName"
                  label="新标签"
                  placeholder="例如：设计"
                  maxlength="20"
                  @input="tagError = ''"
                />
              </div>
              <input
                v-model="newTagColor"
                type="color"
                aria-label="标签颜色"
                class="mb-0.5 h-9 w-10 cursor-pointer rounded-lg border border-line bg-white p-1"
              />
              <AppButton :loading="savingTag" class="mb-0.5" @click="createTag">
                创建
              </AppButton>
            </div>
          </form>

          <div v-if="tags.length" class="divide-y divide-line/70 rounded-2xl border border-line">
            <div
              v-for="tag in tags"
              :key="tag.id"
              class="flex items-center gap-3 px-4 py-2.5"
            >
              <span class="h-2.5 w-2.5 rounded-full" :style="{ backgroundColor: tag.color }" />
              <span class="min-w-0 flex-1 truncate text-[13px] font-medium text-ink-800">
                {{ tag.name }}
              </span>
              <button
                type="button"
                class="grid h-7 w-7 place-items-center rounded-md text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-800"
                :aria-label="`重命名 ${tag.name}`"
                @click="renameTag(tag)"
              >
                <Pencil class="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                class="grid h-7 w-7 place-items-center rounded-md text-ink-400 transition hover:bg-red-50 hover:text-red-600"
                :aria-label="`删除 ${tag.name}`"
                @click="removeTag(tag)"
              >
                <Trash2 class="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
          <p v-else class="text-[11px] text-ink-400">还没有标签，先创建一个吧。</p>
        </div>

        <template #footer>
          <AppButton variant="secondary" @click="tagModalOpen = false">关闭</AppButton>
        </template>
      </AppModal>
    </template>
  </div>
</template>

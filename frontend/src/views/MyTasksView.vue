<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { CircleCheckBig, Circle, ListFilter, Loader2 } from 'lucide-vue-next'

import { dashboardApi } from '@/api/dashboard'
import { projectsApi } from '@/api/projects'
import { tasksApi } from '@/api/tasks'
import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { TASK_PRIORITY_META, TASK_STATUS_META } from '@/lib/constants'
import { dueMeta, formatDate } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { Project, Task } from '@/types'

type Filter = 'all' | 'todo' | 'in_progress'

const auth = useAuthStore()
const toast = useToastStore()
const tasks = ref<Task[]>([])
const projects = ref<Project[]>([])
const loading = ref(true)
const error = ref('')
const filter = ref<Filter>('all')
const togglingId = ref<number | null>(null)

const tabs: Array<{ value: Filter; label: string }> = [
  { value: 'all', label: '全部' },
  { value: 'todo', label: '待处理' },
  { value: 'in_progress', label: '进行中' },
]

const projectNames = computed(
  () => new Map(projects.value.map((project) => [project.id, project.name])),
)
const filtered = computed(() =>
  filter.value === 'all' ? tasks.value : tasks.value.filter((task) => task.status === filter.value),
)

const counts = computed<Record<Filter, number>>(() => {
  const result: Record<Filter, number> = {
    all: tasks.value.length,
    todo: 0,
    in_progress: 0,
  }
  for (const task of tasks.value) {
    if (task.status !== 'done') result[task.status] += 1
  }
  return result
})

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const [myTasks, projectPage] = await Promise.all([
      dashboardApi.myTasks(),
      projectsApi.list({ page_size: 100 }),
    ])
    tasks.value = myTasks
    projects.value = projectPage.items
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}

async function toggleDone(task: Task): Promise<void> {
  if (togglingId.value) return
  togglingId.value = task.id
  try {
    await tasksApi.update(task.id, {
      status: task.status === 'done' ? 'todo' : 'done',
    })
    toast.success(task.status === 'done' ? '任务已重新打开' : '任务已完成')
    await load()
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    togglingId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="eyebrow">Focus</p>
        <h1 class="mt-2 text-[28px] font-semibold tracking-[-0.035em] text-ink-950">我的任务</h1>
        <p class="mt-2 text-sm text-ink-500">
          分配给你的未完成任务，共 {{ tasks.length }} 项。
        </p>
      </div>
      <div class="flex items-center gap-2 text-[11px] text-ink-400">
        <ListFilter class="h-3.5 w-3.5" />
        按截止日期排序
      </div>
    </div>

    <div class="mt-6 flex flex-wrap gap-2">
      <button
        v-for="tab in tabs"
        :key="tab.value"
        type="button"
        class="inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition"
        :class="
          filter === tab.value
            ? 'border-ink-950 bg-ink-950 text-white'
            : 'border-line bg-white text-ink-500 hover:border-ink-300 hover:text-ink-900'
        "
        @click="filter = tab.value"
      >
        {{ tab.label }}
        <span
          class="rounded-md px-1 text-[10px]"
          :class="filter === tab.value ? 'bg-white/15 text-white/70' : 'bg-ink-100 text-ink-500'"
        >
          {{ counts[tab.value] }}
        </span>
      </button>
    </div>

    <div v-if="loading" class="surface mt-4 animate-pulse divide-y divide-line/70 p-2">
      <div v-for="index in 5" :key="index" class="flex items-center gap-3 px-4 py-4">
        <div class="h-5 w-5 rounded-full bg-ink-100" />
        <div class="flex-1">
          <div class="h-3.5 w-1/2 rounded bg-ink-100" />
          <div class="mt-2 h-2.5 w-1/4 rounded bg-ink-100" />
        </div>
      </div>
    </div>

    <div v-else-if="error" class="surface mt-4 flex flex-col items-center px-6 py-12 text-center">
      <p class="text-sm font-medium text-ink-800">{{ error }}</p>
      <AppButton class="mt-4" variant="secondary" size="sm" @click="load">重新加载</AppButton>
    </div>

    <div v-else-if="filtered.length" class="surface mt-4 overflow-hidden">
      <div class="divide-y divide-line/70">
        <div
          v-for="task in filtered"
          :key="task.id"
          class="group flex items-start gap-3 px-4 py-4 transition hover:bg-ink-100/30 sm:items-center sm:px-5"
        >
          <button
            type="button"
            class="mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-full text-ink-300 transition hover:bg-brand-50 hover:text-brand-600 disabled:opacity-50 sm:mt-0"
            :aria-label="task.status === 'done' ? '重新打开任务' : '标记任务完成'"
            :disabled="togglingId === task.id"
            @click="toggleDone(task)"
          >
            <Loader2 v-if="togglingId === task.id" class="h-4 w-4 animate-spin text-brand-600" />
            <CircleCheckBig v-else-if="task.status === 'done'" class="h-4.5 w-4.5 text-brand-600" />
            <Circle v-else class="h-4 w-4 group-hover:hidden" />
            <CircleCheckBig v-if="task.status !== 'done'" class="hidden h-4 w-4 group-hover:block" />
          </button>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-2">
              <p
                class="text-[13.5px] font-medium text-ink-800"
                :class="task.status === 'done' ? 'text-ink-400 line-through' : ''"
              >
                {{ task.title }}
              </p>
              <span
                class="rounded-md px-1.5 py-0.5 text-[10px] font-medium"
                :class="TASK_PRIORITY_META[task.priority].className"
              >
                {{ TASK_PRIORITY_META[task.priority].label }}
              </span>
              <span
                v-if="task.status !== 'todo'"
                class="rounded-md px-1.5 py-0.5 text-[10px] font-medium"
                :class="`${TASK_STATUS_META[task.status].soft} ${TASK_STATUS_META[task.status].text}`"
              >
                {{ TASK_STATUS_META[task.status].label }}
              </span>
            </div>
            <div class="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-ink-400">
              <RouterLink
                :to="{ name: 'project-detail', params: { id: task.project_id } }"
                class="inline-flex items-center gap-1 hover:text-brand-700"
              >
                <span class="h-1.5 w-1.5 rounded-full bg-ink-300" />
                {{ projectNames.get(task.project_id) ?? '项目任务' }}
              </RouterLink>
              <span
                :class="{
                  'text-red-600': dueMeta(task.due_date, task.status).tone === 'danger',
                  'text-amber-600': dueMeta(task.due_date, task.status).tone === 'warning',
                }"
              >
                {{ dueMeta(task.due_date, task.status).label }}
              </span>
            </div>
          </div>

          <div class="hidden shrink-0 items-center gap-2 sm:flex">
            <AppAvatar
              :name="auth.user?.username ?? '我'"
              :src="auth.user?.avatar_url"
              size="xs"
            />
            <span class="w-20 text-right text-[10px] text-ink-400">
              {{ formatDate(task.created_at) }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <div v-else class="mt-4">
      <EmptyState
        title="这里暂时没有任务"
        :description="
          filter === 'all'
            ? '当项目中的任务分配给你时，会出现在这里。'
            : '这个状态下没有任务，切换筛选看看。'
        "
      >
        <template #icon>
          <CircleCheckBig class="h-5 w-5" />
        </template>
        <template #action>
          <RouterLink :to="{ name: 'projects' }">
            <AppButton variant="secondary">去项目看看</AppButton>
          </RouterLink>
        </template>
      </EmptyState>
    </div>
  </div>
</template>

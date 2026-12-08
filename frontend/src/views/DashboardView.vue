<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'
import {
  ArrowRight,
  CalendarClock,
  Check,
  Circle,
  FolderKanban,
  ListTodo,
  Loader2,
  Plus,
  TriangleAlert,
} from 'lucide-vue-next'

import AppButton from '@/components/ui/AppButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { dashboardApi } from '@/api/dashboard'
import { tasksApi } from '@/api/tasks'
import { greeting, firstName, formatDate, todayLabel } from '@/lib/format'
import { getErrorMessage } from '@/lib/errors'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import type { DashboardSummary, Task } from '@/types'

const auth = useAuthStore()
const toast = useToastStore()

const summary = ref<DashboardSummary | null>(null)
const loading = ref(true)
const error = ref('')
const completingId = ref<string | null>(null)

const openTaskCount = computed(() =>
  summary.value ? Math.max(0, summary.value.total_tasks - summary.value.completed_tasks) : 0,
)

const statCards = computed(() => {
  const data = summary.value
  if (!data) return []
  return [
    {
      label: '进行中的项目',
      value: data.active_projects,
      hint: `共 ${data.total_projects} 个项目`,
      icon: FolderKanban,
      tone: 'bg-brand-50 text-brand-700',
    },
    {
      label: '待办任务',
      value: openTaskCount.value,
      hint: `已完成 ${data.completed_tasks} 个`,
      icon: ListTodo,
      tone: 'bg-indigo-50 text-indigo-700',
    },
    {
      label: '本周到期',
      value: data.due_this_week,
      hint: '未来 7 天内',
      icon: CalendarClock,
      tone: 'bg-amber-50 text-amber-700',
    },
    {
      label: '已逾期',
      value: data.overdue_tasks,
      hint: data.overdue_tasks > 0 ? '建议优先处理' : '节奏保持得不错',
      icon: TriangleAlert,
      tone: 'bg-red-50 text-red-600',
    },
  ]
})

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    summary.value = await dashboardApi.summary()
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}

async function completeTask(task: Task): Promise<void> {
  if (completingId.value) return
  completingId.value = task.id
  try {
    await tasksApi.update(task.project_id, task.id, { status: 'done' })
    toast.success('任务已完成')
    await load()
  } catch (err) {
    toast.error(getErrorMessage(err))
  } finally {
    completingId.value = null
  }
}

onMounted(load)
</script>

<template>
  <div>
    <div class="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="text-[11px] font-medium tracking-wide text-ink-400">
          {{ todayLabel() }}
        </p>
        <h1 class="mt-2 text-[28px] leading-tight font-semibold tracking-[-0.035em] text-ink-950 sm:text-[32px]">
          {{ greeting() }}，{{ firstName(auth.user?.full_name ?? '朋友') }}
        </h1>
        <p class="mt-2 text-sm text-ink-500">
          你有
          <span class="font-semibold text-ink-800">{{ openTaskCount }}</span>
          个待办任务，保持节奏，一件一件来。
        </p>
      </div>

      <RouterLink :to="{ name: 'projects', query: { create: '1' } }">
        <AppButton>
          <template #icon>
            <Plus class="h-4 w-4" />
          </template>
          新建项目
        </AppButton>
      </RouterLink>
    </div>

    <div v-if="loading && !summary" class="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <div v-for="index in 4" :key="index" class="surface h-[132px] animate-pulse p-5">
        <div class="h-9 w-9 rounded-xl bg-ink-100" />
        <div class="mt-4 h-6 w-16 rounded bg-ink-100" />
        <div class="mt-2 h-3 w-24 rounded bg-ink-100" />
      </div>
    </div>

    <template v-else>
      <div
        v-if="error && !summary"
        class="surface mt-8 flex flex-col items-center px-6 py-12 text-center"
      >
        <p class="text-sm font-medium text-ink-800">{{ error }}</p>
        <AppButton class="mt-4" variant="secondary" size="sm" @click="load">重新加载</AppButton>
      </div>

      <template v-else-if="summary">
        <div class="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <div
            v-for="card in statCards"
            :key="card.label"
            class="surface p-5 transition hover:-translate-y-0.5"
          >
            <div class="flex items-start justify-between">
              <span class="grid h-9 w-9 place-items-center rounded-xl" :class="card.tone">
                <component :is="card.icon" class="h-4 w-4" :stroke-width="1.9" />
              </span>
              <span class="text-[10px] font-medium text-ink-300">LIVE</span>
            </div>
            <p class="mt-4 text-[28px] leading-none font-semibold tracking-tight text-ink-950">
              {{ card.value }}
            </p>
            <div class="mt-2 flex items-baseline justify-between gap-2">
              <p class="text-[12px] font-medium text-ink-500">{{ card.label }}</p>
              <p class="truncate text-[10px] text-ink-400">{{ card.hint }}</p>
            </div>
          </div>
        </div>

        <div
          v-if="summary.total_projects === 0"
          class="mt-6"
        >
          <EmptyState
            title="从第一个项目开始"
            description="创建项目、拆解任务、邀请伙伴。你的工作台会随着每一步推进而丰满起来。"
          >
            <template #icon>
              <FolderKanban class="h-5 w-5" />
            </template>
            <template #action>
              <RouterLink :to="{ name: 'projects', query: { create: '1' } }">
                <AppButton>
                  <template #icon>
                    <Plus class="h-4 w-4" />
                  </template>
                  创建第一个项目
                </AppButton>
              </RouterLink>
            </template>
          </EmptyState>
        </div>

        <div v-else class="mt-6 grid gap-4 lg:grid-cols-12">
          <section class="surface p-5 sm:p-6 lg:col-span-7">
            <div class="flex items-start justify-between gap-3">
              <div>
                <h2 class="text-[15px] font-semibold text-ink-950">我的任务</h2>
                <p class="mt-1 text-xs text-ink-400">分配给你、尚未完成的事项</p>
              </div>
              <RouterLink
                :to="{ name: 'my-tasks' }"
                class="inline-flex items-center gap-1 text-xs font-medium text-brand-700 hover:text-brand-800"
              >
                全部
                <ArrowRight class="h-3 w-3" />
              </RouterLink>
            </div>

            <div v-if="summary.my_open_tasks.length" class="mt-4 divide-y divide-line/70">
              <div
                v-for="task in summary.my_open_tasks"
                :key="task.id"
                class="group flex items-center gap-3 py-3 first:pt-1 last:pb-1"
              >
                <button
                  type="button"
                  class="grid h-6 w-6 shrink-0 place-items-center rounded-full text-ink-300 transition hover:bg-brand-50 hover:text-brand-600 disabled:opacity-50"
                  :aria-label="`完成任务：${task.title}`"
                  :disabled="completingId === task.id"
                  @click="completeTask(task)"
                >
                  <Loader2
                    v-if="completingId === task.id"
                    class="h-4 w-4 animate-spin text-brand-600"
                  />
                  <Check v-else class="hidden h-4 w-4 group-hover:block" />
                  <Circle v-if="completingId !== task.id" class="h-4 w-4 group-hover:hidden" />
                </button>
                <div class="min-w-0 flex-1">
                  <p class="truncate text-[13px] font-medium text-ink-800">{{ task.title }}</p>
                  <p class="mt-0.5 truncate text-[11px] text-ink-400">
                    {{ task.project_name ?? '项目任务' }}
                  </p>
                </div>
                <span class="shrink-0 text-[11px] text-ink-400">
                  {{ formatDate(task.due_date) }}
                </span>
              </div>
            </div>

            <div v-else class="mt-6 rounded-2xl bg-ink-100/40 px-4 py-8 text-center">
              <p class="text-sm font-medium text-ink-700">今天没有待办任务</p>
              <p class="mt-1 text-xs text-ink-400">去项目看板里挑一件事，或者享受片刻空闲。</p>
            </div>
          </section>

          <section class="surface p-5 sm:p-6 lg:col-span-5">
            <div class="flex items-start justify-between gap-3">
              <div>
                <h2 class="text-[15px] font-semibold text-ink-950">项目概览</h2>
                <p class="mt-1 text-xs text-ink-400">最近有更新的项目</p>
              </div>
              <RouterLink
                :to="{ name: 'projects' }"
                class="inline-flex items-center gap-1 text-xs font-medium text-brand-700 hover:text-brand-800"
              >
                全部
                <ArrowRight class="h-3 w-3" />
              </RouterLink>
            </div>

            <div class="mt-4 space-y-1">
              <RouterLink
                v-for="project in summary.recent_projects"
                :key="project.id"
                :to="{ name: 'project-detail', params: { id: project.id } }"
                class="group flex items-center gap-3 rounded-xl px-2 py-2.5 transition hover:bg-ink-100/40"
              >
                <span
                  class="h-2.5 w-2.5 shrink-0 rounded-full"
                  :style="{ backgroundColor: project.color }"
                />
                <div class="min-w-0 flex-1">
                  <p class="truncate text-[13px] font-medium text-ink-800">
                    {{ project.name }}
                  </p>
                  <div class="mt-1.5 h-1 overflow-hidden rounded-full bg-ink-100">
                    <div
                      class="h-full rounded-full"
                      :style="{
                        width: `${project.task_count ? Math.round((project.completed_task_count / project.task_count) * 100) : 0}%`,
                        backgroundColor: project.color,
                      }"
                    />
                  </div>
                </div>
                <span class="shrink-0 text-[10px] text-ink-400">
                  {{ project.completed_task_count }}/{{ project.task_count }}
                </span>
              </RouterLink>
            </div>

            <RouterLink
              :to="{ name: 'projects' }"
              class="mt-4 flex items-center justify-center gap-1.5 rounded-xl border border-dashed border-line py-2.5 text-xs font-medium text-ink-500 transition hover:border-ink-300 hover:text-ink-800"
            >
              查看所有项目
              <ArrowRight class="h-3 w-3" />
            </RouterLink>
          </section>
        </div>
      </template>
    </template>
  </div>
</template>

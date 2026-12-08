<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { ArrowUpRight, CalendarDays, Users } from 'lucide-vue-next'

import { ROLE_META } from '@/lib/constants'
import { formatDate, progressPercent, projectAccent } from '@/lib/format'
import { useAuthStore } from '@/stores/auth'
import type { MemberRole, Project } from '@/types'

const props = defineProps<{ project: Project }>()
const auth = useAuthStore()

const progress = computed(() =>
  progressPercent(props.project.done_task_count, props.project.task_count),
)
const accent = computed(() => projectAccent(props.project.key))
const role = computed<MemberRole>(() =>
  props.project.owner_id === auth.user?.id ? 'owner' : 'member',
)
</script>

<template>
  <RouterLink
    :to="{ name: 'project-detail', params: { id: project.id } }"
    class="surface group relative flex flex-col overflow-hidden p-5 transition duration-200 hover:-translate-y-0.5 hover:border-ink-300/80 hover:shadow-float"
  >
    <div
      class="absolute inset-x-0 top-0 h-1"
      :style="{ backgroundColor: accent.solid }"
    />

    <div class="flex items-start gap-3">
      <span
        class="grid h-10 w-10 shrink-0 place-items-center rounded-xl text-sm font-bold"
        :style="{ backgroundColor: accent.soft, color: accent.solid }"
      >
        {{ project.name.slice(0, 1) }}
      </span>
      <div class="min-w-0 flex-1">
        <div class="flex items-center gap-2">
          <h3 class="truncate text-[15px] font-semibold tracking-tight text-ink-950">
            {{ project.name }}
          </h3>
          <span
            v-if="project.status === 'archived'"
            class="shrink-0 rounded-md bg-ink-900/5 px-1.5 py-0.5 text-[10px] font-medium text-ink-500"
          >
            已归档
          </span>
        </div>
        <p class="mt-1 line-clamp-2 min-h-[40px] text-[13px] leading-5 text-ink-500">
          {{ project.description || '还没有项目描述' }}
        </p>
      </div>
      <ArrowUpRight
        class="h-4 w-4 shrink-0 text-ink-300 transition group-hover:text-ink-700"
      />
    </div>

    <div class="mt-5">
      <div class="flex items-center justify-between text-[11px]">
        <span class="text-ink-400">任务进度</span>
        <span class="font-medium text-ink-600">
          {{ project.done_task_count }} / {{ project.task_count }}
        </span>
      </div>
      <div class="mt-2 h-1.5 overflow-hidden rounded-full bg-ink-100">
        <div
          class="h-full rounded-full transition-all duration-500"
          :style="{ width: `${progress}%`, backgroundColor: accent.solid }"
        />
      </div>
    </div>

    <div class="mt-5 flex items-center justify-between border-t border-line/80 pt-3">
      <div class="flex items-center gap-3 text-[11px] text-ink-400">
        <span class="rounded-md bg-ink-900/5 px-1.5 py-0.5 font-mono text-[10px] font-medium text-ink-500">
          {{ project.key }}
        </span>
        <span class="inline-flex items-center gap-1.5">
          <Users class="h-3.5 w-3.5" />
          {{ project.member_count }}
        </span>
        <span class="inline-flex items-center gap-1.5">
          <CalendarDays class="h-3.5 w-3.5" />
          {{ formatDate(project.updated_at) }}
        </span>
      </div>
      <span
        class="rounded-md px-1.5 py-0.5 text-[10px] font-medium"
        :class="
          role === 'owner'
            ? 'bg-brand-50 text-brand-700'
            : 'bg-ink-900/5 text-ink-500'
        "
      >
        {{ ROLE_META[role] }}
      </span>
    </div>
  </RouterLink>
</template>

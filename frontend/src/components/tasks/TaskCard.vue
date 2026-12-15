<script setup lang="ts">
import { computed } from 'vue'
import { CalendarDays, ChevronLeft, ChevronRight, Pencil } from 'lucide-vue-next'

import AppAvatar from '@/components/ui/AppAvatar.vue'
import { TASK_PRIORITY_META, TASK_STATUS_META, TASK_STATUS_ORDER } from '@/lib/constants'
import { dueMeta } from '@/lib/format'
import type { ProjectMember, Task } from '@/types'

const props = defineProps<{
  task: Task
  assignee?: ProjectMember | null
}>()

const emit = defineEmits<{
  open: [task: Task]
  edit: [task: Task]
  move: [task: Task, direction: -1 | 1]
  dragStart: [task: Task, event: DragEvent]
  dragEnd: [task: Task]
}>()

const priority = computed(() => TASK_PRIORITY_META[props.task.priority])
const status = computed(() => TASK_STATUS_META[props.task.status])
const due = computed(() => dueMeta(props.task.due_date, props.task.status))
const statusIndex = computed(() => TASK_STATUS_ORDER.indexOf(props.task.status))

function onDragStart(event: DragEvent): void {
  if (event.dataTransfer) {
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData('text/plain', String(props.task.id))
  }
  emit('dragStart', props.task, event)
}

function onDragEnd(): void {
  emit('dragEnd', props.task)
}
</script>

<template>
  <article
    draggable="true"
    class="group cursor-pointer rounded-2xl border border-line bg-white p-3.5 transition duration-150 hover:border-ink-300/80 hover:shadow-card active:cursor-grabbing"
    @dragstart="onDragStart"
    @dragend="onDragEnd"
    @click="emit('open', task)"
  >
    <div class="flex items-center justify-between gap-2">
      <span
        class="rounded-md px-1.5 py-0.5 text-[10px] font-semibold"
        :class="priority.className"
      >
        {{ priority.label }}
      </span>
      <button
        type="button"
        class="grid h-6 w-6 place-items-center rounded-md text-ink-400 opacity-70 transition hover:bg-ink-900/5 hover:text-ink-700 sm:opacity-0 sm:group-hover:opacity-100"
        aria-label="编辑任务"
        @click.stop="emit('edit', task)"
      >
        <Pencil class="h-3 w-3" />
      </button>
    </div>

    <h4
      class="mt-2.5 text-[13.5px] leading-5 font-medium text-ink-900"
      :class="task.status === 'done' ? 'text-ink-400 line-through' : ''"
    >
      <button
        type="button"
        class="text-left"
        :aria-label="`查看任务详情：${task.title}`"
        @click.stop="emit('open', task)"
      >
        {{ task.title }}
      </button>
    </h4>
    <p v-if="task.description" class="mt-1 line-clamp-2 text-[11.5px] leading-5 text-ink-400">
      {{ task.description }}
    </p>

    <div v-if="task.tags.length" class="mt-2 flex flex-wrap gap-1">
      <span
        v-for="tag in task.tags.slice(0, 3)"
        :key="tag.id"
        class="rounded-full px-1.5 py-0.5 text-[10px] font-medium"
        :style="{ backgroundColor: `${tag.color}1f`, color: tag.color }"
      >
        {{ tag.name }}
      </span>
      <span v-if="task.tags.length > 3" class="text-[10px] text-ink-400">
        +{{ task.tags.length - 3 }}
      </span>
    </div>

    <div class="mt-3 flex items-center justify-between gap-2">
      <div class="flex min-w-0 items-center gap-1.5">
        <AppAvatar
          v-if="assignee"
          :name="assignee.username"
          size="xs"
        />
        <span class="truncate text-[11px] text-ink-500">
          {{ assignee?.username ?? '未分配' }}
        </span>
      </div>
      <span
        class="inline-flex shrink-0 items-center gap-1 text-[10.5px]"
        :class="{
          'text-red-600': due.tone === 'danger',
          'text-amber-600': due.tone === 'warning',
          'text-ink-400': due.tone === 'muted',
        }"
      >
        <CalendarDays class="h-3 w-3" />
        {{ due.label }}
      </span>
    </div>

    <div class="mt-2.5 flex items-center justify-between border-t border-line/70 pt-2">
      <span class="text-[10px] text-ink-400">{{ status.label }}</span>
      <div class="flex items-center gap-0.5">
        <button
          type="button"
          class="grid h-6 w-6 place-items-center rounded-md text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700 disabled:cursor-not-allowed disabled:opacity-25"
          :disabled="statusIndex === 0"
          aria-label="移到上一阶段"
          @click.stop="emit('move', task, -1)"
        >
          <ChevronLeft class="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          class="grid h-6 w-6 place-items-center rounded-md text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700 disabled:cursor-not-allowed disabled:opacity-25"
          :disabled="statusIndex === TASK_STATUS_ORDER.length - 1"
          aria-label="移到下一阶段"
          @click.stop="emit('move', task, 1)"
        >
          <ChevronRight class="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  </article>
</template>

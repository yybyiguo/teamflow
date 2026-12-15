<script setup lang="ts">
import { reactive, ref, watch } from 'vue'
import { Trash2 } from 'lucide-vue-next'

import AppButton from '@/components/ui/AppButton.vue'
import AppModal from '@/components/ui/AppModal.vue'
import { TASK_PRIORITY_META, TASK_STATUS_META, TASK_STATUS_ORDER } from '@/lib/constants'
import type {
  ProjectMember,
  Tag,
  Task,
  TaskPayload,
  TaskPriority,
  TaskStatus,
} from '@/types'

const props = withDefaults(
  defineProps<{
    open: boolean
    task: Task | null
    members: ProjectMember[]
    tags?: Tag[]
    defaultStatus?: TaskStatus
    saving?: boolean
    canDelete?: boolean
  }>(),
  { tags: () => [], defaultStatus: 'todo', saving: false, canDelete: false },
)

const emit = defineEmits<{
  'update:open': [value: boolean]
  submit: [payload: TaskPayload]
  remove: [task: Task]
}>()

interface FormState {
  title: string
  description: string
  status: TaskStatus
  priority: TaskPriority
  assignee_id: string
  due_date: string
  tag_ids: number[]
}

const form = reactive<FormState>({
  title: '',
  description: '',
  status: 'todo',
  priority: 'medium',
  assignee_id: '',
  due_date: '',
  tag_ids: [],
})
const titleError = ref('')

const priorityOptions = Object.keys(TASK_PRIORITY_META) as TaskPriority[]

function reset(): void {
  form.title = props.task?.title ?? ''
  form.description = props.task?.description ?? ''
  form.status = props.task?.status ?? props.defaultStatus
  form.priority = props.task?.priority ?? 'medium'
  form.assignee_id = props.task?.assignee_id ? String(props.task.assignee_id) : ''
  form.due_date = props.task?.due_date ?? ''
  form.tag_ids = props.task?.tags.map((tag) => tag.id) ?? []
  titleError.value = ''
}

function toggleTag(tagId: number): void {
  const index = form.tag_ids.indexOf(tagId)
  if (index === -1) {
    form.tag_ids.push(tagId)
  } else {
    form.tag_ids.splice(index, 1)
  }
}

watch(
  () => [props.open, props.task] as const,
  ([open]) => {
    if (open) reset()
  },
  { immediate: true },
)

function close(): void {
  emit('update:open', false)
}

function submit(): void {
  if (!form.title.trim()) {
    titleError.value = '请填写任务标题'
    return
  }
  titleError.value = ''
  emit('submit', {
    title: form.title.trim(),
    description: form.description.trim() || null,
    status: form.status,
    priority: form.priority,
    assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
    due_date: form.due_date || null,
    tag_ids: form.tag_ids,
  })
}
</script>

<template>
  <AppModal
    :model-value="open"
    :title="task ? '编辑任务' : '新建任务'"
    :description="task ? '调整任务信息或推进阶段。' : '把下一步拆小，然后开始。'"
    @update:model-value="emit('update:open', $event)"
  >
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <div>
        <label for="task-title" class="field-label">任务标题 <span class="text-brand-600">*</span></label>
        <input
          id="task-title"
          v-model="form.title"
          class="field"
          :class="titleError ? 'border-red-400 focus:border-red-500 focus:ring-red-500/10' : ''"
          placeholder="例如：完成首页视觉稿 v2"
          maxlength="100"
          autofocus
          @input="titleError = ''"
        />
        <p v-if="titleError" class="mt-1.5 text-xs text-red-600">{{ titleError }}</p>
      </div>

      <div>
        <label for="task-description" class="field-label">描述</label>
        <textarea
          id="task-description"
          v-model="form.description"
          class="field min-h-24 resize-none"
          placeholder="补充背景、验收标准或相关链接…"
          maxlength="5000"
        />
      </div>

      <div class="grid gap-4 sm:grid-cols-2">
        <div>
          <label for="task-status" class="field-label">状态</label>
          <select id="task-status" v-model="form.status" class="field">
            <option v-for="value in TASK_STATUS_ORDER" :key="value" :value="value">
              {{ TASK_STATUS_META[value].label }}
            </option>
          </select>
        </div>
        <div>
          <label for="task-assignee" class="field-label">负责人</label>
          <select id="task-assignee" v-model="form.assignee_id" class="field">
            <option value="">未分配</option>
            <option v-for="member in members" :key="member.user_id" :value="String(member.user_id)">
              {{ member.username }}
            </option>
          </select>
        </div>
      </div>

      <div>
        <span class="field-label">优先级</span>
        <div class="grid grid-cols-4 gap-2">
          <button
            v-for="value in priorityOptions"
            :key="value"
            type="button"
            class="rounded-xl border px-2 py-2 text-xs font-medium transition"
            :class="
              form.priority === value
                ? 'border-ink-900 bg-ink-950 text-white'
                : 'border-line bg-white text-ink-500 hover:border-ink-300 hover:text-ink-800'
            "
            @click="form.priority = value"
          >
            {{ TASK_PRIORITY_META[value].label }}
          </button>
        </div>
      </div>

      <div>
        <label for="task-due" class="field-label">截止日期</label>
        <input id="task-due" v-model="form.due_date" type="date" class="field" />
      </div>

      <div>
        <span class="field-label">标签</span>
        <div v-if="tags.length" class="flex flex-wrap gap-2">
          <button
            v-for="tag in tags"
            :key="tag.id"
            type="button"
            class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium transition"
            :class="
              form.tag_ids.includes(tag.id)
                ? 'border-transparent text-white'
                : 'border-line bg-white text-ink-500 hover:border-ink-300 hover:text-ink-800'
            "
            :style="
              form.tag_ids.includes(tag.id)
                ? { backgroundColor: tag.color }
                : undefined
            "
            @click="toggleTag(tag.id)"
          >
            <span
              v-if="!form.tag_ids.includes(tag.id)"
              class="h-1.5 w-1.5 rounded-full"
              :style="{ backgroundColor: tag.color }"
            />
            {{ tag.name }}
          </button>
        </div>
        <p v-else class="text-[11px] text-ink-400">
          该项目还没有标签，可在项目页面的标签管理中创建。
        </p>
      </div>
    </form>

    <template #footer>
      <div class="flex w-full items-center justify-between">
        <AppButton
          v-if="task && canDelete"
          variant="ghost"
          size="sm"
          type="button"
          class="!text-red-600 hover:!bg-red-50"
          @click="emit('remove', task)"
        >
          <template #icon>
            <Trash2 class="h-4 w-4" />
          </template>
          删除
        </AppButton>
        <span v-else />

        <div class="flex items-center gap-2">
          <AppButton variant="secondary" type="button" @click="close">取消</AppButton>
          <AppButton :loading="saving" @click="submit">保存任务</AppButton>
        </div>
      </div>
    </template>
  </AppModal>
</template>

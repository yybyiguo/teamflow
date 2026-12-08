<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Check, FolderKanban, Plus, Search } from 'lucide-vue-next'

import { projectsApi } from '@/api/projects'
import ProjectCard from '@/components/projects/ProjectCard.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppInput from '@/components/ui/AppInput.vue'
import AppModal from '@/components/ui/AppModal.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { PROJECT_COLORS } from '@/lib/constants'
import { getErrorMessage } from '@/lib/errors'
import { useToastStore } from '@/stores/toast'
import type { Project, ProjectStatus } from '@/types'

const route = useRoute()
const router = useRouter()
const toast = useToastStore()

const projects = ref<Project[]>([])
const total = ref(0)
const loading = ref(true)
const error = ref('')

const search = ref('')
const status = ref<'all' | ProjectStatus>('all')
const statusTabs: Array<{ value: 'all' | ProjectStatus; label: string }> = [
  { value: 'all', label: '全部' },
  { value: 'active', label: '进行中' },
  { value: 'archived', label: '已归档' },
]

const showCreate = ref(false)
const creating = ref(false)
const createError = ref('')
const form = reactive({
  name: '',
  description: '',
  color: PROJECT_COLORS[0]!,
  due_date: '',
})

let searchTimer: number | undefined

watch(search, () => {
  window.clearTimeout(searchTimer)
  searchTimer = window.setTimeout(() => void load(), 300)
})

watch(status, () => void load())

async function load(): Promise<void> {
  loading.value = true
  error.value = ''
  try {
    const data = await projectsApi.list({
      page_size: 60,
      search: search.value.trim() || undefined,
      status: status.value === 'all' ? undefined : status.value,
    })
    projects.value = data.items
    total.value = data.total
  } catch (err) {
    error.value = getErrorMessage(err)
  } finally {
    loading.value = false
  }
}

function openCreate(): void {
  form.name = ''
  form.description = ''
  form.color = PROJECT_COLORS[0]!
  form.due_date = ''
  createError.value = ''
  showCreate.value = true
}

async function createProject(): Promise<void> {
  if (!form.name.trim()) {
    createError.value = '请填写项目名称'
    return
  }
  creating.value = true
  createError.value = ''
  try {
    const project = await projectsApi.create({
      name: form.name.trim(),
      description: form.description.trim() || null,
      color: form.color,
      due_date: form.due_date || null,
    })
    showCreate.value = false
    toast.success('项目已创建')
    await router.push({ name: 'project-detail', params: { id: project.id } })
  } catch (err) {
    createError.value = getErrorMessage(err)
  } finally {
    creating.value = false
  }
}

onMounted(async () => {
  if (route.query.create === '1') {
    openCreate()
    const query = { ...route.query }
    delete query.create
    await router.replace({ query })
  }
  await load()
})
</script>

<template>
  <div>
    <div class="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
      <div>
        <p class="eyebrow">Projects</p>
        <h1 class="mt-2 text-[28px] font-semibold tracking-[-0.035em] text-ink-950">项目</h1>
        <p class="mt-2 text-sm text-ink-500">
          共 {{ total }} 个项目，按更新时间排序。
        </p>
      </div>
      <AppButton @click="openCreate">
        <template #icon>
          <Plus class="h-4 w-4" />
        </template>
        新建项目
      </AppButton>
    </div>

    <div class="mt-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
      <div class="relative w-full sm:max-w-xs">
        <Search class="absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-ink-400" />
        <input
          v-model="search"
          class="field pl-9"
          type="search"
          placeholder="搜索项目名称…"
          aria-label="搜索项目"
        />
      </div>
      <div class="inline-flex w-fit rounded-xl border border-line bg-white p-1">
        <button
          v-for="tab in statusTabs"
          :key="tab.value"
          type="button"
          class="rounded-lg px-3 py-1.5 text-xs font-medium transition"
          :class="
            status === tab.value
              ? 'bg-ink-950 text-white'
              : 'text-ink-500 hover:text-ink-900'
          "
          @click="status = tab.value"
        >
          {{ tab.label }}
        </button>
      </div>
    </div>

    <div v-if="loading" class="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <div v-for="index in 6" :key="index" class="surface h-[250px] animate-pulse p-5">
        <div class="flex gap-3">
          <div class="h-10 w-10 rounded-xl bg-ink-100" />
          <div class="flex-1">
            <div class="h-4 w-32 rounded bg-ink-100" />
            <div class="mt-3 h-3 w-full rounded bg-ink-100" />
          </div>
        </div>
        <div class="mt-8 h-1.5 w-full rounded bg-ink-100" />
        <div class="mt-6 h-3 w-24 rounded bg-ink-100" />
      </div>
    </div>

    <div
      v-else-if="error"
      class="surface mt-6 flex flex-col items-center px-6 py-12 text-center"
    >
      <p class="text-sm font-medium text-ink-800">{{ error }}</p>
      <AppButton class="mt-4" variant="secondary" size="sm" @click="load">重新加载</AppButton>
    </div>

    <div v-else-if="projects.length" class="mt-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <ProjectCard v-for="project in projects" :key="project.id" :project="project" />
    </div>

    <div v-else class="mt-6">
      <EmptyState
        :title="search || status !== 'all' ? '没有符合条件的项目' : '创建你的第一个项目'"
        :description="
          search || status !== 'all'
            ? '试试更换关键词或筛选条件。'
            : '项目是任务的容器。给它一个名字和截止日期，然后开始拆解。'
        "
      >
        <template #icon>
          <FolderKanban class="h-5 w-5" />
        </template>
        <template #action>
          <AppButton v-if="!search && status === 'all'" @click="openCreate">
            <template #icon>
              <Plus class="h-4 w-4" />
            </template>
            新建项目
          </AppButton>
          <AppButton
            v-else
            variant="secondary"
            @click="
              search = '';
              status = 'all'
            "
          >
            清除筛选
          </AppButton>
        </template>
      </EmptyState>
    </div>

    <AppModal
      :model-value="showCreate"
      title="新建项目"
      description="给项目一个清晰的目标，之后随时可以调整。"
      @update:model-value="showCreate = $event"
    >
      <form class="space-y-4" novalidate @submit.prevent="createProject">
        <div
          v-if="createError"
          class="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-[13px] text-red-700"
          role="alert"
        >
          {{ createError }}
        </div>

        <AppInput
          v-model="form.name"
          label="项目名称"
          placeholder="例如：官网体验改版"
          :error="createError === '请填写项目名称' ? createError : ''"
          required
          @input="createError = ''"
        />

        <div>
          <label for="project-description" class="field-label">项目描述</label>
          <textarea
            id="project-description"
            v-model="form.description"
            class="field min-h-24 resize-none"
            placeholder="一句话说明目标、范围或交付物…"
            maxlength="2000"
          />
        </div>

        <div>
          <span class="field-label">项目颜色</span>
          <div class="flex flex-wrap gap-2.5">
            <button
              v-for="color in PROJECT_COLORS"
              :key="color"
              type="button"
              class="grid h-8 w-8 place-items-center rounded-full transition"
              :class="form.color === color ? 'ring-2 ring-ink-900 ring-offset-2' : ''"
              :style="{ backgroundColor: color }"
              :aria-label="`选择颜色 ${color}`"
              :aria-pressed="form.color === color"
              @click="form.color = color"
            >
              <Check v-if="form.color === color" class="h-4 w-4 text-white" />
            </button>
          </div>
        </div>

        <div>
          <label for="project-due" class="field-label">截止日期（可选）</label>
          <input id="project-due" v-model="form.due_date" type="date" class="field" />
        </div>
      </form>

      <template #footer>
        <AppButton variant="secondary" @click="showCreate = false">取消</AppButton>
        <AppButton :loading="creating" @click="createProject">创建项目</AppButton>
      </template>
    </AppModal>
  </div>
</template>

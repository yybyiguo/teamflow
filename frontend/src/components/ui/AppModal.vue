<script setup lang="ts">
import { nextTick, onUnmounted, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = withDefaults(
  defineProps<{
    modelValue: boolean
    title: string
    description?: string
    size?: 'md' | 'lg'
  }>(),
  { size: 'md' },
)

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  close: []
}>()

const panel = ref<HTMLElement | null>(null)

function close(): void {
  emit('update:modelValue', false)
  emit('close')
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === 'Escape' && props.modelValue) close()
}

watch(
  () => props.modelValue,
  async (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
    if (open) {
      await nextTick()
      panel.value?.focus()
    }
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
        v-if="modelValue"
        class="fixed inset-0 z-50 flex items-end justify-center p-4 sm:items-center sm:p-6"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
      >
        <div
          class="absolute inset-0 bg-ink-950/45 backdrop-blur-[2px]"
          aria-hidden="true"
          @click="close"
        />
        <div
          ref="panel"
          tabindex="-1"
          class="modal-panel surface relative max-h-[90vh] w-full overflow-y-auto focus:outline-none"
          :class="size === 'lg' ? 'max-w-2xl' : 'max-w-lg'"
        >
          <div class="flex items-start justify-between gap-4 border-b border-line px-6 py-5">
            <div>
              <h2 class="text-lg font-semibold tracking-tight text-ink-950">{{ title }}</h2>
              <p v-if="description" class="mt-1 text-sm text-ink-500">{{ description }}</p>
            </div>
            <button
              type="button"
              class="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700 focus-visible:ring-2 focus-visible:ring-brand-500/30 focus-visible:outline-none"
              aria-label="关闭"
              @click="close"
            >
              <X class="h-4 w-4" />
            </button>
          </div>

          <div class="px-6 py-5">
            <slot />
          </div>

          <div v-if="$slots.footer" class="flex justify-end gap-2 border-t border-line px-6 py-4">
            <slot name="footer" />
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

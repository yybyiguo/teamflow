<script setup lang="ts">
import type { Component } from 'vue'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-vue-next'

import { useToastStore, type ToastTone } from '@/stores/toast'

const toastStore = useToastStore()

const toneClasses: Record<ToastTone, string> = {
  success: 'border-brand-100 bg-white',
  error: 'border-red-100 bg-white',
  info: 'border-line bg-white',
}

const iconClasses: Record<ToastTone, string> = {
  success: 'text-brand-600',
  error: 'text-red-600',
  info: 'text-ink-500',
}

const icons: Record<ToastTone, Component> = {
  success: CheckCircle2,
  error: AlertCircle,
  info: Info,
}
</script>

<template>
  <Teleport to="body">
    <div
      class="pointer-events-none fixed inset-x-0 bottom-4 z-[60] flex flex-col items-center gap-2 px-4 sm:right-6 sm:bottom-6 sm:left-auto sm:items-end"
    >
      <TransitionGroup name="toast" tag="div" class="flex w-full max-w-sm flex-col gap-2">
        <div
          v-for="toast in toastStore.toasts"
          :key="toast.id"
          class="pointer-events-auto flex w-full items-start gap-3 rounded-2xl border px-4 py-3 shadow-float"
          :class="toneClasses[toast.tone]"
          role="status"
        >
          <component
            :is="icons[toast.tone]"
            class="mt-0.5 h-4.5 w-4.5 shrink-0"
            :class="iconClasses[toast.tone]"
          />
          <p class="flex-1 text-sm leading-5 font-medium text-ink-800">{{ toast.message }}</p>
          <button
            type="button"
            class="text-ink-400 transition hover:text-ink-700"
            aria-label="关闭提示"
            @click="toastStore.dismiss(toast.id)"
          >
            <X class="h-4 w-4" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { Sparkles } from 'lucide-vue-next'

defineProps<{
  title: string
  description?: string
}>()
</script>

<template>
  <div
    class="flex flex-col items-center justify-center rounded-3xl border border-dashed border-ink-300/70 bg-white/50 px-6 py-14 text-center"
  >
    <div class="mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-brand-50 text-brand-600">
      <slot name="icon">
        <Sparkles class="h-5 w-5" />
      </slot>
    </div>
    <h3 class="text-base font-semibold text-ink-900">{{ title }}</h3>
    <p v-if="description" class="mt-1.5 max-w-sm text-sm leading-6 text-ink-500">
      {{ description }}
    </p>
    <div v-if="$slots.action" class="mt-5">
      <slot name="action" />
    </div>
  </div>
</template>

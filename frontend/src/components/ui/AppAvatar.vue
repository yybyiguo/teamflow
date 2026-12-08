<script setup lang="ts">
import { computed } from 'vue'

import { avatarStyle, initials } from '@/lib/format'

const props = withDefaults(
  defineProps<{
    name: string
    src?: string | null
    size?: 'xs' | 'sm' | 'md' | 'lg'
  }>(),
  { size: 'sm' },
)

const sizes = {
  xs: 'h-6 w-6 text-[10px]',
  sm: 'h-8 w-8 text-[11px]',
  md: 'h-10 w-10 text-xs',
  lg: 'h-14 w-14 text-base',
}

const style = computed(() => avatarStyle(props.name))
</script>

<template>
  <span
    :title="name"
    class="inline-grid shrink-0 place-items-center overflow-hidden rounded-full font-semibold ring-2 ring-white"
    :class="sizes[size]"
    :style="src ? undefined : style"
  >
    <img v-if="src" :src="src" :alt="name" class="h-full w-full object-cover" />
    <span v-else aria-hidden="true">{{ initials(name) }}</span>
  </span>
</template>

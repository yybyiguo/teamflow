<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { ArrowLeft } from 'lucide-vue-next'

import AppButton from '@/components/ui/AppButton.vue'
</script>

<template>
  <div class="grid min-h-screen place-items-center bg-canvas px-5">
    <div class="text-center">
      <RouterLink to="/" class="inline-flex items-center gap-2.5">
        <span
          class="grid h-10 w-10 place-items-center rounded-xl bg-ink-950 text-lg font-extrabold text-lime-accent"
        >
          T
        </span>
        <span class="text-[17px] font-semibold tracking-tight text-ink-950">TeamFlow</span>
      </RouterLink>

      <p class="mt-10 text-[80px] leading-none font-semibold tracking-[-0.06em] text-ink-950/10 sm:text-[112px]">
        404
      </p>
      <h1 class="mt-2 text-2xl font-semibold tracking-tight text-ink-950">页面不在这里</h1>
      <p class="mx-auto mt-3 max-w-sm text-sm leading-6 text-ink-500">
        链接可能已经失效，或者你走进了一条还没有修好的小路。
      </p>

      <RouterLink to="/" class="mt-6 inline-block">
        <AppButton>
          <template #icon>
            <ArrowLeft class="h-4 w-4" />
          </template>
          回到工作台
        </AppButton>
      </RouterLink>
    </div>
  </div>
</template>

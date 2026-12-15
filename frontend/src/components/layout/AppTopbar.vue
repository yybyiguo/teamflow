<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { Menu, Plus } from 'lucide-vue-next'

import NotificationBell from '@/components/layout/NotificationBell.vue'
import AppAvatar from '@/components/ui/AppAvatar.vue'
import AppButton from '@/components/ui/AppButton.vue'
import { useAuthStore } from '@/stores/auth'

defineEmits<{ menu: [] }>()

const route = useRoute()
const auth = useAuthStore()

const title = computed(() => (typeof route.meta.title === 'string' ? route.meta.title : '工作台'))
</script>

<template>
  <header
    class="sticky top-0 z-30 border-b border-line/80 bg-canvas/85 backdrop-blur-md"
  >
    <div class="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-10">
      <button
        type="button"
        class="grid h-9 w-9 place-items-center rounded-lg text-ink-600 transition hover:bg-ink-900/5 lg:hidden"
        aria-label="打开菜单"
        @click="$emit('menu')"
      >
        <Menu class="h-5 w-5" />
      </button>

      <div class="min-w-0">
        <p class="text-[10px] font-semibold tracking-[0.16em] text-ink-400 uppercase">
          Workspace
        </p>
        <p class="truncate text-[15px] font-semibold tracking-tight text-ink-950">
          {{ title }}
        </p>
      </div>

      <div class="ml-auto flex items-center gap-2.5">
        <RouterLink
          :to="{ name: 'projects', query: { create: '1' } }"
          class="hidden sm:inline-flex"
        >
          <AppButton size="sm">
            <template #icon>
              <Plus class="h-4 w-4" />
            </template>
            新建项目
          </AppButton>
        </RouterLink>
        <NotificationBell />
        <RouterLink
          :to="{ name: 'settings' }"
          class="rounded-full transition hover:ring-2 hover:ring-brand-500/20"
          aria-label="个人设置"
        >
          <AppAvatar
            :name="auth.user?.username ?? 'TeamFlow'"
            :src="auth.user?.avatar_url"
            size="sm"
          />
        </RouterLink>
      </div>
    </div>
  </header>
</template>

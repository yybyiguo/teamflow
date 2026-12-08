<script setup lang="ts">
import type { Component } from 'vue'
import { computed } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import {
  CircleCheckBig,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Plus,
  Settings,
  X,
} from 'lucide-vue-next'

import AppAvatar from '@/components/ui/AppAvatar.vue'
import { useAuthStore } from '@/stores/auth'

defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

interface NavItem {
  name: string
  label: string
  icon: Component
}

const navItems: NavItem[] = [
  { name: 'dashboard', label: '概览', icon: LayoutDashboard },
  { name: 'projects', label: '项目', icon: FolderKanban },
  { name: 'my-tasks', label: '我的任务', icon: CircleCheckBig },
  { name: 'settings', label: '设置', icon: Settings },
]

const activeName = computed(() =>
  route.name === 'project-detail' ? 'projects' : String(route.name ?? ''),
)

async function logout(): Promise<void> {
  if (!window.confirm('确定要退出登录吗？')) return
  await auth.logout()
  emit('close')
  await router.push({ name: 'login' })
}
</script>

<template>
  <Transition name="fade">
    <div
      v-if="open"
      class="fixed inset-0 z-40 bg-ink-950/50 backdrop-blur-[2px] lg:hidden"
      aria-hidden="true"
      @click="emit('close')"
    />
  </Transition>

  <aside
    class="fixed inset-y-0 left-0 z-50 flex w-[264px] flex-col bg-ink-950 px-4 pt-6 pb-4 text-white transition-transform duration-300 lg:translate-x-0"
    :class="open ? 'translate-x-0' : '-translate-x-full'"
  >
    <div class="flex items-center justify-between px-2">
      <RouterLink to="/" class="inline-flex items-center gap-2.5" @click="emit('close')">
        <span
          class="grid h-9 w-9 place-items-center rounded-xl bg-lime-accent text-base font-extrabold text-ink-950"
        >
          T
        </span>
        <span class="text-[16px] font-semibold tracking-tight">TeamFlow</span>
      </RouterLink>
      <button
        type="button"
        class="grid h-8 w-8 place-items-center rounded-lg text-white/40 hover:bg-white/5 hover:text-white lg:hidden"
        aria-label="收起菜单"
        @click="emit('close')"
      >
        <X class="h-4 w-4" />
      </button>
    </div>

    <p class="mt-7 px-3 text-[10px] font-semibold tracking-[0.16em] text-white/25 uppercase">
      工作台
    </p>
    <nav class="mt-2 space-y-1">
      <RouterLink
        v-for="item in navItems"
        :key="item.name"
        :to="{ name: item.name }"
        class="group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13.5px] font-medium transition"
        :class="
          activeName === item.name
            ? 'bg-white/[0.09] text-white'
            : 'text-white/50 hover:bg-white/[0.05] hover:text-white'
        "
        @click="emit('close')"
      >
        <component :is="item.icon" class="h-[18px] w-[18px]" :stroke-width="1.8" />
        <span>{{ item.label }}</span>
        <span
          v-if="activeName === item.name"
          class="ml-auto h-1.5 w-1.5 rounded-full bg-lime-accent"
        />
      </RouterLink>
    </nav>

    <RouterLink
      :to="{ name: 'projects', query: { create: '1' } }"
      class="mt-5 flex items-center justify-center gap-2 rounded-xl border border-dashed border-white/15 py-2.5 text-[12.5px] font-medium text-white/60 transition hover:border-white/30 hover:bg-white/[0.04] hover:text-white"
      @click="emit('close')"
    >
      <Plus class="h-3.5 w-3.5" />
      新建项目
    </RouterLink>

    <div class="mt-auto border-t border-white/10 pt-4">
      <div class="flex items-center gap-3 rounded-2xl px-2 py-1">
        <AppAvatar
          :name="auth.user?.full_name ?? 'TeamFlow'"
          :src="auth.user?.avatar_url"
          size="md"
        />
        <div class="min-w-0 flex-1">
          <p class="truncate text-[13px] font-medium text-white">
            {{ auth.user?.full_name }}
          </p>
          <p class="truncate text-[11px] text-white/35">{{ auth.user?.email }}</p>
        </div>
        <button
          type="button"
          class="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-white/35 transition hover:bg-white/5 hover:text-white"
          title="退出登录"
          aria-label="退出登录"
          @click="logout"
        >
          <LogOut class="h-4 w-4" />
        </button>
      </div>
    </div>
  </aside>
</template>

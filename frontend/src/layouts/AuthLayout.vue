<script setup lang="ts">
import { RouterLink } from 'vue-router'
import { Check, Layers, ShieldCheck, Sparkles } from 'lucide-vue-next'

import AppAvatar from '@/components/ui/AppAvatar.vue'
</script>

<template>
  <div class="grid min-h-screen lg:grid-cols-[1.06fr_1fr]">
    <aside class="auth-glow relative hidden overflow-hidden p-10 lg:flex lg:flex-col xl:p-14">
      <div class="auth-grid absolute inset-0" aria-hidden="true" />
      <div
        class="absolute -top-32 -left-24 h-80 w-80 rounded-full border border-white/5"
        aria-hidden="true"
      />
      <div
        class="absolute top-24 right-[-80px] h-64 w-64 rounded-full border border-brand-300/10"
        aria-hidden="true"
      />

      <RouterLink to="/" class="relative z-10 inline-flex w-fit items-center gap-3">
        <span
          class="grid h-10 w-10 place-items-center rounded-xl bg-lime-accent text-lg font-extrabold text-ink-950"
        >
          T
        </span>
        <span class="text-[17px] font-semibold tracking-tight text-white">TeamFlow</span>
      </RouterLink>

      <div class="relative z-10 my-auto max-w-xl py-12">
        <p class="eyebrow !text-brand-300">为专注的团队而做</p>
        <h1 class="mt-5 text-[42px] leading-[1.1] font-semibold tracking-[-0.035em] text-white xl:text-[54px]">
          把想法，变成
          <span class="text-brand-300">看得见的进度。</span>
        </h1>
        <p class="mt-6 max-w-md text-[15px] leading-7 text-white/55">
          项目、任务与伙伴，收在一个清爽的工作台里。少一点同步成本，多一点真正的推进。
        </p>

        <div class="mt-10 max-w-md space-y-3">
          <div class="rounded-2xl border border-white/10 bg-white/[0.06] p-4 backdrop-blur-sm">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2.5">
                <span class="h-2 w-2 rounded-full bg-brand-300" />
                <span class="text-sm font-medium text-white">官网体验改版</span>
              </div>
              <span class="rounded-md bg-white/10 px-2 py-0.5 text-[10px] font-semibold text-white/70">
                进行中
              </span>
            </div>
            <div class="mt-4 h-1.5 overflow-hidden rounded-full bg-white/10">
              <div class="h-full w-[64%] rounded-full bg-brand-300" />
            </div>
            <div class="mt-3 flex items-center justify-between">
              <div class="flex -space-x-2">
                <AppAvatar name="林小满" size="xs" />
                <AppAvatar name="陈可" size="xs" />
                <AppAvatar name="林知远" size="xs" />
              </div>
              <span class="text-[11px] text-white/40">8 / 12 个任务</span>
            </div>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div class="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <Sparkles class="h-4 w-4 text-brand-300" />
              <p class="mt-3 text-sm font-medium text-white">清晰的节奏</p>
              <p class="mt-1 text-[11px] leading-5 text-white/40">看板拖拽式推进</p>
            </div>
            <div class="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
              <ShieldCheck class="h-4 w-4 text-brand-300" />
              <p class="mt-3 text-sm font-medium text-white">轻量的权限</p>
              <p class="mt-1 text-[11px] leading-5 text-white/40">所有者 / 管理员 / 成员</p>
            </div>
          </div>
        </div>

        <ul class="mt-8 flex flex-wrap gap-x-5 gap-y-2 text-[12px] text-white/45">
          <li class="inline-flex items-center gap-1.5">
            <Check class="h-3.5 w-3.5 text-brand-300" /> 多项目视图
          </li>
          <li class="inline-flex items-center gap-1.5">
            <Check class="h-3.5 w-3.5 text-brand-300" /> 任务优先级
          </li>
          <li class="inline-flex items-center gap-1.5">
            <Layers class="h-3.5 w-3.5 text-brand-300" /> 实时进度汇总
          </li>
        </ul>
      </div>

      <div class="relative z-10 flex items-center gap-2 text-[11px] text-white/30">
        <span>© 2026 TeamFlow</span>
        <span class="h-1 w-1 rounded-full bg-white/20" />
        <span>FastAPI + Vue 全栈</span>
      </div>
    </aside>

    <main class="flex min-h-screen flex-col bg-canvas px-5 py-6 sm:px-8 lg:px-14 lg:py-8">
      <div class="flex items-center justify-between">
        <RouterLink to="/" class="inline-flex items-center gap-2.5 lg:hidden">
          <span
            class="grid h-9 w-9 place-items-center rounded-xl bg-ink-950 text-base font-extrabold text-lime-accent"
          >
            T
          </span>
          <span class="text-[15px] font-semibold tracking-tight text-ink-950">TeamFlow</span>
        </RouterLink>
        <div class="ml-auto">
          <slot name="switch" />
        </div>
      </div>

      <div class="flex flex-1 items-center justify-center py-10">
        <div class="w-full max-w-[430px] animate-rise">
          <slot />
        </div>
      </div>

      <p class="text-center text-[11px] text-ink-400">
        安全登录 · 会话保持 7 天 · 随时可在设置中退出
      </p>
    </main>
  </div>
</template>

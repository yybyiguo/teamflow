<script setup lang="ts">
import { onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import ToastHost from '@/components/ui/ToastHost.vue'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

function handleExpired(): void {
  auth.clearSession()
  if (route.meta.requiresAuth) {
    void router.push({ name: 'login', query: { expired: '1', redirect: route.fullPath } })
  }
}

onMounted(() => window.addEventListener('teamflow:auth-expired', handleExpired))
onUnmounted(() => window.removeEventListener('teamflow:auth-expired', handleExpired))
</script>

<template>
  <RouterView />
  <ToastHost />
</template>

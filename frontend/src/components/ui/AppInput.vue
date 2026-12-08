<script setup lang="ts">
import { computed, useId } from 'vue'

const props = withDefaults(
  defineProps<{
    label?: string
    type?: string
    placeholder?: string
    autocomplete?: string
    error?: string
    hint?: string
    required?: boolean
    disabled?: boolean
    id?: string
  }>(),
  {
    type: 'text',
    required: false,
    disabled: false,
  },
)

defineOptions({ inheritAttrs: false })

const model = defineModel<string>({ default: '' })
const generatedId = useId()
const inputId = computed(() => props.id ?? `field-${generatedId}`)
</script>

<template>
  <div>
    <label v-if="label" :for="inputId" class="field-label">
      {{ label }}
      <span v-if="required" class="text-brand-600">*</span>
    </label>
    <div class="relative">
      <input
        :id="inputId"
        v-model="model"
        v-bind="$attrs"
        :type="type"
        :placeholder="placeholder"
        :autocomplete="autocomplete"
        :required="required"
        :disabled="disabled"
        :aria-invalid="Boolean(error) || undefined"
        :aria-describedby="error ? `${inputId}-error` : undefined"
        class="field"
        :class="[
          error ? 'border-red-400 focus:border-red-500 focus:ring-red-500/10' : '',
          $slots.suffix ? 'pr-11' : '',
        ]"
      />
      <div v-if="$slots.suffix" class="absolute inset-y-0 right-2 flex items-center">
        <slot name="suffix" />
      </div>
    </div>
    <p v-if="error" :id="`${inputId}-error`" class="mt-1.5 text-xs text-red-600">
      {{ error }}
    </p>
    <p v-else-if="hint" class="mt-1.5 text-xs text-ink-400">{{ hint }}</p>
  </div>
</template>

<script setup lang="ts">
defineProps<{ label: string, valeur: string | number, detail?: string, icon?: string }>()
</script>

<template>
  <UCard :ui="{ body: 'p-4 sm:p-4' }">
    <div class="flex items-start justify-between gap-2">
      <div>
        <p class="text-sm text-muted">{{ label }}</p>
        <p class="text-2xl font-semibold mt-1">{{ valeur }}</p>
        <p v-if="detail" class="text-xs text-muted mt-1">{{ detail }}</p>
      </div>
      <!-- #action : par exemple un bouton d'aide, à la place de l'icône -->
      <slot name="action">
        <UIcon v-if="icon" :name="icon" class="size-5 text-primary shrink-0" />
      </slot>
    </div>
    <slot />
  </UCard>
</template>

<script setup lang="ts">
// Cases à cocher d'une facette, avec le nombre de labos de chaque valeur (calculé par l'API sous tous les
// autres filtres). Une valeur cochée reste affichée même à 0 ; « min » empêche de tout décocher.
import type { Facette } from '~/types'

const props = withDefaults(defineProps<{ titre: string, options: Facette[], libelles?: Record<string, string>, min?: number, max?: number }>(),
  { libelles: () => ({}), min: 0, max: 8 })
const modele = defineModel<string[]>({ default: () => [] })
const tout = ref(false)

const lignes = computed(() => {
  const vues = new Set(props.options.map(o => o.valeur))
  const absentes = modele.value.filter(v => !vues.has(v)).map(v => ({ valeur: v, libelle: props.libelles[v] ?? v, nombre: 0 }))
  return [...props.options, ...absentes]
})
const visibles = computed(() => (tout.value ? lignes.value : lignes.value.slice(0, props.max)))

function basculer(v: string, coche: boolean | 'indeterminate') {
  if (coche === true) modele.value = [...modele.value, v]
  else if (modele.value.length > props.min) modele.value = modele.value.filter(x => x !== v)
}
</script>

<template>
  <div>
    <p class="text-xs font-medium text-muted uppercase tracking-wide mb-1.5">{{ titre }}</p>
    <p v-if="!lignes.length" class="text-xs text-dimmed">Aucune valeur.</p>
    <div v-for="o in visibles" :key="o.valeur" class="flex items-center justify-between gap-2 py-0.5">
      <UCheckbox
        :model-value="modele.includes(o.valeur)" :label="o.libelle" size="sm" class="min-w-0"
        :ui="{ label: 'truncate', wrapper: 'min-w-0' }"
        @update:model-value="c => basculer(o.valeur, c)"
      />
      <span class="text-xs tabular-nums" :class="o.nombre ? 'text-muted' : 'text-dimmed'">{{ o.nombre }}</span>
    </div>
    <UButton
      v-if="lignes.length > max" size="xs" variant="link" color="neutral" class="px-0"
      :label="tout ? 'Moins' : `Tout voir (${lignes.length})`" @click="tout = !tout"
    />
  </div>
</template>

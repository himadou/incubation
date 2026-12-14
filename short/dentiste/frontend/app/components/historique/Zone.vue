<script setup lang="ts">
// Zone du labo : code postal, puis commune (un code postal en couvre souvent plusieurs), et rayon à vol d'oiseau.
// Sans commune choisie : France entière.
import type { Commune } from '~/types'

export type ZoneLabo = { code_postal: string, code_commune: string, rayon_km: number }
const zone = defineModel<ZoneLabo>({ required: true })
const api = useApi()
const communes = ref<Commune[]>([])
const cp = ref(zone.value.code_postal)

let demande = 0
async function chercher(choisie = '') {
  const n = ++demande          // seule la dernière demande compte (code postal effacé pendant le chargement)
  const trouvees = /^\d{5}$/.test(cp.value)
    ? (await appel(api.GET('/v1/zones/communes', { params: { query: { code_postal: cp.value } } }))) ?? []
    : []
  if (n !== demande) return
  communes.value = trouvees
  // une seule commune : choisie d'office ; plusieurs : à l'utilisateur de dire laquelle
  const seule = communes.value.length === 1 ? communes.value[0]!.code_insee : ''
  const code = communes.value.some(c => c.code_insee === choisie) ? choisie : seule
  if (code !== zone.value.code_commune || cp.value !== zone.value.code_postal) {
    zone.value = { ...zone.value, code_postal: cp.value, code_commune: code }
  }
}
onMounted(() => chercher(zone.value.code_commune))
watch(cp, (v) => { if (v === '' || v.length === 5) chercher() })
const commune = computed({
  get: () => zone.value.code_commune || undefined,
  set: v => (zone.value = { ...zone.value, code_commune: v ?? '' })
})
const rayon = computed({
  get: () => zone.value.rayon_km,
  set: v => (zone.value = { ...zone.value, rayon_km: v || 40 })
})
</script>

<template>
  <div class="flex flex-wrap items-end gap-3">
    <UFormField label="Code postal du labo" size="sm">
      <UInput v-model.trim="cp" class="w-32" placeholder="61200" maxlength="5" inputmode="numeric" />
    </UFormField>
    <UFormField label="Commune" size="sm">
      <USelect
        v-model="commune" class="w-56" :disabled="!communes.length" aria-label="Commune du labo"
        :placeholder="communes.length ? 'Choisir la commune' : 'France entière'"
        :items="communes.map(c => ({ value: c.code_insee, label: c.nom }))"
      />
    </UFormField>
    <UFormField label="Rayon (km)" size="sm">
      <UInputNumber v-model="rayon" :min="5" :max="300" :step="5" class="w-32" :disabled="!zone.code_commune" />
    </UFormField>
    <UButton v-if="cp" size="sm" variant="ghost" color="neutral" icon="i-lucide-x" label="France entière" @click="cp = ''" />
  </div>
</template>

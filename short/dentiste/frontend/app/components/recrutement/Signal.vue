<script setup lang="ts">
// Saisie d'un signal de prospection active vu à la main (offre d'essai, recrutement commercial…) : source
// obligatoire (URL ou description) et date du constat. Jamais moissonné.
const props = defineProps<{ siren: string }>()
const emit = defineEmits<{ enregistre: [], annuler: [] }>()
const api = useApi()
const { referentiels } = useReferentiels()
const signal = ref({ type: 'offre_essai', source: '', constate_le: new Date().toISOString().slice(0, 10), valeur: '', note: '' })

async function enregistrer() {
  const r = await appel(api.POST('/v1/labos/{siren}/signaux', {
    params: { path: { siren: props.siren } }, body: { ...signal.value, constate_le: signal.value.constate_le || null }
  }), 'Signal enregistré')
  if (r) emit('enregistre')
}
</script>

<template>
  <div class="rounded-md bg-elevated p-3 space-y-2">
    <div class="grid grid-cols-2 gap-2">
      <UFormField label="Type">
        <USelect v-model="signal.type" :items="(referentiels?.labos.types_signal ?? []).map(t => ({ value: t.valeur, label: t.libelle }))" class="w-full" />
      </UFormField>
      <UFormField label="Constaté le"><UInput v-model="signal.constate_le" type="date" class="w-full" /></UFormField>
    </div>
    <UFormField label="Source (URL ou description)" required>
      <UInput v-model="signal.source" placeholder="https://… ou « vu au salon ADF »" class="w-full" />
    </UFormField>
    <UFormField label="Valeur"><UInput v-model="signal.valeur" placeholder="ex. premier cas offert" class="w-full" /></UFormField>
    <UFormField label="Note"><UInput v-model="signal.note" class="w-full" /></UFormField>
    <div class="flex justify-end gap-2">
      <UButton size="sm" color="neutral" variant="ghost" label="Annuler" @click="emit('annuler')" />
      <UButton size="sm" label="Enregistrer le signal" :disabled="!signal.source.trim()" @click="enregistrer" />
    </div>
  </div>
</template>

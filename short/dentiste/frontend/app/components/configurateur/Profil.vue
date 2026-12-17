<script setup lang="ts">
// Profil du fichier client (plans/plan-export-terrain.md, lot 1 bis) : remplace les choix « Toutes / Essentielles /
// Choisir ». Terrain par défaut (colonnes de suivi comprises, D8), Complet = l'ancien fichier standard ; les autres se
// créent en dupliquant. Le parent met dans la spécification la liste résolue (colonnes, libellés, options).
import type { ProfilFichier } from '~/types'

const profil = defineModel<ProfilFichier | undefined>({ required: true })
const props = defineProps<{ avecZone: boolean }>()
const { referentiels } = useReferentiels()
const api = useApi()

const nomChoisi = ref('Terrain')
const profils = ref<ProfilFichier[]>([])
async function charger() {
  const r = await appel(api.GET('/v1/profils-export/{export}', { params: { path: { export: 'fichier' } } }))
  if (!r) return
  profils.value = r as ProfilFichier[]
  if (!profils.value.some(p => p.nom === nomChoisi.value)) nomChoisi.value = 'Terrain'
}
onMounted(charger)
watch([nomChoisi, profils], () => { profil.value = profils.value.find(p => p.nom === nomChoisi.value) }, { immediate: true })

const items = computed(() => profils.value.map(p => ({
  label: p.nom + (p.nom === 'Terrain' ? ' (par défaut)' : ''), value: p.nom,
  description: p.lecture_seule ? 'intégré' : 'enregistré'
})))
const colonnes = computed(() => referentiels.value?.export_fichier ?? { cabinets: [] })
const resume = computed(() => (profil.value?.cabinets ?? [])
  .filter(c => !(c.code === 'id_structure' && profil.value?.id_masque) && (props.avecZone || c.code !== 'distance_km'))
  .map(c => c.libelle || c.code)
  .join(', '))

const edition = ref<{ modele: ProfilFichier, original: string | null } | null>(null)
function dupliquer() {
  if (profil.value) edition.value = { modele: { ...profil.value, nom: `${profil.value.nom} (copie)` }, original: null }
}
function modifier() {
  if (profil.value && !profil.value.lecture_seule) edition.value = { modele: profil.value, original: profil.value.nom }
}
async function fini(nom: string) {
  edition.value = null
  await charger()
  nomChoisi.value = nom
}
async function supprimer() {
  const p = profil.value
  if (!p || p.lecture_seule || !window.confirm(`Supprimer le profil « ${p.nom} » ?`)) return
  await appel(api.DELETE('/v1/profils-export/{export}/{nom}', { params: { path: { export: 'fichier', nom: p.nom } } }), 'Profil supprimé')
  await charger()
}
</script>

<template>
  <div class="space-y-2">
    <div class="flex flex-wrap items-end gap-2">
      <UFormField label="Profil" description="Colonnes, ordre et libellés de la feuille « Cabinets »." class="min-w-64">
        <USelect v-model="nomChoisi" :items="items" class="w-full" data-testid="profil-fichier" />
      </UFormField>
      <UButton size="sm" variant="outline" icon="i-lucide-copy" label="Dupliquer et modifier" :disabled="!profil" @click="dupliquer" />
      <template v-if="profil && !profil.lecture_seule">
        <UButton size="sm" variant="outline" icon="i-lucide-pencil" label="Modifier" @click="modifier" />
        <UButton size="sm" variant="ghost" color="error" icon="i-lucide-trash-2" aria-label="Supprimer le profil" @click="supprimer" />
      </template>
    </div>
    <UAlert v-for="a in profil?.avertissements ?? []" :key="a" color="warning" variant="subtle" icon="i-lucide-triangle-alert" :description="a" />
    <p v-if="profil" class="text-sm">
      <span class="font-medium">Colonnes :</span> <span class="text-muted">{{ resume }}</span>
    </p>
    <p v-if="profil?.lecture_seule" class="text-xs text-muted">
      Profil intégré : à dupliquer pour le modifier.
      <template v-if="profil.nom === 'Complet'">Toutes les colonnes, sous leur nom technique (l'ancien fichier « standard »).</template>
    </p>
    <UModal :open="!!edition" title="Profil du fichier client" :ui="{ content: 'max-w-3xl' }" @update:open="v => { if (!v) edition = null }">
      <template #body>
        <HistoriqueProfilEditeur
          v-if="edition" :modele="edition.modele" :original="edition.original" :colonnes="colonnes" export="fichier"
          @fini="fini" @annule="edition = null"
        />
      </template>
    </UModal>
  </div>
</template>

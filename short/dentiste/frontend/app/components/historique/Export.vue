<script setup lang="ts">
// Export XLSX. Version client (v5.3, R4.5) : les signaux de structures et les indices par commune
// (backend : export_signaux.py ; profils intégrés Terrain et Complet, aucun nom de praticien). Version interne :
// l'historique lisible (export_mouvements.py ; profils Complet, Interne et ceux qu'on enregistre), jamais pour un client.
// Les derniers réglages restent dans ce navigateur ; la période et la zone sont celles de la page.
import type { ProfilExport } from '~/types'

const props = defineProps<{ filtres: Record<string, unknown>, total: number }>()
const du = defineModel<string>('du', { required: true })
const au = defineModel<string>('au', { required: true })
const { referentiels } = useReferentiels()
const api = useApi()

type Version = 'client' | 'interne'
// profil vide : celui par défaut de la version
type ProfilSignaux = 'Terrain' | 'Complet'
type Reglages = { version: Version, profil: string, a_faire: boolean, guide: boolean, signaux: ProfilSignaux }
const CLE = 'historique-export-v2'
const DEFAUT = (): Reglages => ({ version: 'client', profil: '', a_faire: true, guide: true, signaux: 'Terrain' })
const reglages = ref<Reglages>(DEFAUT())
try {
  reglages.value = { ...DEFAUT(), ...JSON.parse(localStorage.getItem(CLE) ?? '{}') }
} catch { /* réglages illisibles ou stockage refusé : valeurs par défaut */ }
watch(reglages, (r) => {
  try { localStorage.setItem(CLE, JSON.stringify(r)) } catch { /* stockage refusé : les réglages ne seront pas gardés */ }
}, { deep: true })

const VERSIONS = [
  { value: 'client', label: 'Client', description: 'Signaux de structures et indices par commune : aucun praticien nommé.' },
  { value: 'interne', label: 'Interne', description: 'Toutes les lignes, oppositions signalées : ne pas transmettre.' }
]

const profils = ref<ProfilExport[]>([])
async function chargerProfils() {
  const r = await appel(api.GET('/v1/profils-export/{export}', { params: { path: { export: 'mouvements' }, query: { version: reglages.value.version } } }))
  if (!r) return
  profils.value = r as ProfilExport[]
  // profil enregistré supprimé depuis : retour au défaut
  if (reglages.value.profil && !r.some(p => p.nom === reglages.value.profil)) reglages.value.profil = ''
}
watch(() => reglages.value.version, v => v === 'interne' && chargerProfils(), { immediate: true })

const PROFILS_SIGNAUX = [
  { value: 'Terrain', label: 'Terrain (par défaut)', description: 'Structure, téléphone, événement, que faire, suivi.' },
  { value: 'Complet', label: 'Complet', description: 'Terrain + SIRET, FINESS, sources et dates.' }
]
const colonnesSignaux = computed(() => {
  const cols = referentiels.value?.export_signaux ?? []
  return cols.filter(c => !c.masquee && (avecZone.value || !c.zone) && (reglages.value.signaux === 'Complet' || c.terrain))
    .map(c => c.libelle).join(', ')
})

const parDefaut = computed(() => reglages.value.version === 'interne' ? 'Complet' : 'Terrain')
const nomProfil = computed({
  get: () => reglages.value.profil || parDefaut.value,
  set: (v: string) => { reglages.value.profil = v === parDefaut.value ? '' : v }
})
const profil = computed(() => profils.value.find(p => p.nom === nomProfil.value))
const itemsProfils = computed(() => profils.value.map(p => ({
  label: p.nom + (p.nom === parDefaut.value ? ' (par défaut)' : ''), value: p.nom,
  description: p.lecture_seule ? 'intégré' : 'enregistré'
})))
const avecZone = computed(() => !!props.filtres.code_commune)
const resume = (f: 'a_faire' | 'detail') => {
  const cols = referentiels.value?.export_mouvements[f] ?? []
  return (profil.value?.[f] ?? [])
    .map(c => ({ c, d: cols.find(x => x.code === c.code) }))
    .filter(({ d }) => d && !d.masquee && (avecZone.value || !d.zone))
    .map(({ c, d }) => c.libelle || d?.libelle)
    .join(', ')
}

// édition : copie d'un profil (dupliquer) ou profil enregistré (modifier)
const edition = ref<{ modele: ProfilExport, original: string | null } | null>(null)
function dupliquer() {
  if (!profil.value) return
  edition.value = { modele: { ...profil.value, nom: `${profil.value.nom} (copie)` }, original: null }
}
function modifier() {
  if (profil.value && !profil.value.lecture_seule) edition.value = { modele: profil.value, original: profil.value.nom }
}
async function fini(nom: string) {
  edition.value = null
  await chargerProfils()
  nomProfil.value = nom
}
async function supprimer() {
  const p = profil.value
  if (!p || p.lecture_seule || !window.confirm(`Supprimer le profil « ${p.nom} » ?`)) return
  await appel(api.DELETE('/v1/profils-export/{export}/{nom}', { params: { path: { export: 'mouvements', nom: p.nom } } }), 'Profil supprimé')
  await chargerProfils()     // le profil disparu de la liste ramène au défaut
}

const lienSignaux = computed(() => {
  const f = props.filtres
  const q = new URLSearchParams({ profil: reglages.value.signaux })
  if (f.code_commune) {
    q.append('commune', String(f.code_commune))
    q.append('rayon_km', String(f.rayon_km))
  } else {
    for (const d of (f.departement as string[] | undefined) ?? []) q.append('departement', d)
  }
  if (f.du) q.append('du', String(f.du))
  if (f.au) q.append('au', String(f.au))
  return `${useApiBase()}/v1/signaux/export?${q}`
})
const lien = computed(() => {
  const r = reglages.value
  if (r.version === 'client') return lienSignaux.value
  const q = new URLSearchParams({ version: r.version })
  if (r.profil) q.append('profil', r.profil)
  if (!r.a_faire) q.append('a_faire', 'false')
  if (!r.guide) q.append('guide', 'false')
  for (const [cle, v] of Object.entries(props.filtres)) {
    for (const x of Array.isArray(v) ? v : [v]) if (x !== undefined && x !== false) q.append(cle, String(x))
  }
  return `${useApiBase()}/v1/evenements/export?${q}`
})
const toutePeriode = () => { du.value = ''; au.value = '' }
</script>

<template>
  <UModal title="Export XLSX" description="Les lignes de la page, avec ses filtres et sa zone." :ui="{ content: 'max-w-3xl', footer: 'justify-between' }">
    <UButton color="neutral" variant="outline" icon="i-lucide-sheet" label="Export XLSX" />
    <template #body>
      <HistoriqueProfilEditeur
        v-if="edition && referentiels" :modele="edition.modele" :original="edition.original"
        :colonnes="referentiels.export_mouvements" @fini="fini" @annule="edition = null"
      />
      <div v-else class="space-y-6">
        <URadioGroup v-model="reglages.version" legend="Version" :items="VERSIONS" orientation="horizontal" variant="card" :ui="{ item: 'flex-1' }" />
        <UAlert
          v-if="reglages.version === 'interne'" color="warning" variant="subtle" icon="i-lucide-lock"
          title="Ne pas transmettre" description="Ce fichier contient les personnes qui ont refusé d'être contactées."
        />
        <UAlert
          v-else color="info" variant="subtle" icon="i-lucide-building-2"
          title="Signaux de structures"
          description="Seuls les sociétés d'exercice, les centres de santé et les cabinets de groupe rattachés à leur société sont livrés un par un ; les autres installations sont comptées par commune. Lignes « à vérifier », en opposition ou en diffusion Sirene partielle jamais livrées. Les filtres d'événement de la page ne s'appliquent pas."
        />
        <div class="flex flex-wrap items-end gap-3">
          <UFormField label="Depuis le" size="sm"><UInput v-model="du" type="date" /></UFormField>
          <UFormField label="Jusqu'au" size="sm"><UInput v-model="au" type="date" /></UFormField>
          <UButton v-if="du || au" size="sm" variant="ghost" color="neutral" label="Toute la période" @click="toutePeriode" />
          <span v-else class="text-sm text-muted pb-1.5">Toute la période</span>
        </div>
        <div v-if="reglages.version === 'client'" class="space-y-3">
          <UFormField label="Profil" description="Colonnes livrées.">
            <URadioGroup v-model="reglages.signaux" :items="PROFILS_SIGNAUX" orientation="horizontal" variant="card" :ui="{ item: 'flex-1' }" />
          </UFormField>
          <p class="text-sm"><span class="font-medium">Signaux :</span> <span class="text-muted">{{ colonnesSignaux }}</span></p>
          <p class="text-sm"><span class="font-medium">Feuilles :</span> <span class="text-muted">Lisez-moi, Signaux, Indices par commune, Guide</span></p>
        </div>
        <div v-else class="space-y-3">
          <div class="flex flex-wrap items-end gap-2">
            <UFormField label="Profil" description="Colonnes, ordre et libellés." class="min-w-64">
              <USelect v-model="nomProfil" :items="itemsProfils" class="w-full" />
            </UFormField>
            <UButton size="sm" variant="outline" icon="i-lucide-copy" label="Dupliquer et modifier" :disabled="!profil" @click="dupliquer" />
            <template v-if="profil && !profil.lecture_seule">
              <UButton size="sm" variant="outline" icon="i-lucide-pencil" label="Modifier" @click="modifier" />
              <UButton size="sm" variant="ghost" color="error" icon="i-lucide-trash-2" aria-label="Supprimer le profil" @click="supprimer" />
            </template>
          </div>
          <UAlert v-for="a in profil?.avertissements ?? []" :key="a" color="warning" variant="subtle" icon="i-lucide-triangle-alert" :description="a" />
          <div v-if="profil" class="text-sm space-y-1">
            <p v-if="reglages.a_faire"><span class="font-medium">À faire :</span> <span class="text-muted">{{ resume('a_faire') }}</span></p>
            <p><span class="font-medium">Détail :</span> <span class="text-muted">{{ resume('detail') }}</span></p>
            <p v-if="profil.lecture_seule" class="text-xs text-muted">
              Profil intégré : à dupliquer pour le modifier.
            </p>
          </div>
        </div>
        <fieldset v-if="reglages.version === 'interne'" class="flex flex-wrap gap-x-6 gap-y-2">
          <legend class="text-sm font-medium mb-2">Feuilles</legend>
          <UCheckbox v-model="reglages.a_faire" label="À faire" />
          <UCheckbox :model-value="true" disabled label="Détail" />
          <UCheckbox v-model="reglages.guide" label="Guide" :disabled="profil && !profil.guide" />
          <UCheckbox :model-value="true" disabled label="Lisez-moi" />
        </fieldset>
        <p v-if="reglages.version === 'interne'" class="text-xs text-muted">La fiabilité est toujours livrée. « id_mouvement » aussi, dans une colonne masquée : il permet de retrouver une ligne d'un fichier à l'autre.</p>
      </div>
    </template>
    <template #footer>
      <UButton variant="ghost" color="neutral" icon="i-lucide-rotate-ccw" label="Rétablir les réglages par défaut" :disabled="!!edition" @click="reglages = DEFAUT()" />
      <UButton :href="lien" icon="i-lucide-download" :disabled="!!edition" :label="reglages.version === 'client' ? 'Télécharger les signaux' : `Télécharger (${total} ligne${total > 1 ? 's' : ''})`" />
    </template>
  </UModal>
</template>

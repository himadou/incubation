<script setup lang="ts">
// Export XLSX des mouvements filtrés (backend : export_mouvements.py, seule source des colonnes et de leurs défauts).
// Les derniers réglages restent dans ce navigateur ; la période est celle de la page.
import type { ColonneExport } from '~/types'

const props = defineProps<{ filtres: Record<string, unknown>, total: number }>()
const du = defineModel<string>('du', { required: true })
const au = defineModel<string>('au', { required: true })
const { referentiels } = useReferentiels()

type Feuille = 'a_faire' | 'detail'
type Version = 'client' | 'interne'
// colonnes choisies par version ; absentes : celles par défaut (toutes en version interne)
type Reglages = { version: Version, a_faire: boolean, guide: boolean, choix: Partial<Record<Version, Partial<Record<Feuille, string[]>>>> }
const CLE = 'historique-export'
const DEFAUT = (): Reglages => ({ version: 'client', a_faire: true, guide: true, choix: {} })
const reglages = ref<Reglages>(DEFAUT())
try {
  reglages.value = { ...DEFAUT(), ...JSON.parse(localStorage.getItem(CLE) ?? '{}') }
} catch { /* réglages illisibles ou stockage refusé : valeurs par défaut */ }
watch(reglages, (r) => {
  try { localStorage.setItem(CLE, JSON.stringify(r)) } catch { /* stockage refusé : les réglages ne seront pas gardés */ }
}, { deep: true })

const VERSIONS = [
  { value: 'client', label: 'Client', description: 'Lignes des personnes opposées retirées ; colonnes habituelles par défaut.' },
  { value: 'interne', label: 'Interne', description: 'Toutes les lignes et, par défaut, toutes les colonnes : ne pas transmettre.' }
]
const FEUILLES: { code: Feuille, titre: string }[] = [{ code: 'a_faire', titre: 'Colonnes de « À faire »' }, { code: 'detail', titre: 'Colonnes de « Détail »' }]
const avecZone = computed(() => !!props.filtres.code_commune)
const proposees = (f: Feuille): ColonneExport[] => referentiels.value?.export_mouvements[f] ?? []
const visibles = (f: Feuille) => proposees(f).filter(c => avecZone.value || !c.zone)
const colonnes = computed(() => reglages.value.choix[reglages.value.version] ?? {})
const cochee = (f: Feuille, c: ColonneExport) => c.obligatoire
  || (colonnes.value[f]?.includes(c.code) ?? (reglages.value.version === 'interne' || c.defaut))
function cocher(f: Feuille, code: string, oui: boolean) {
  const choisies = proposees(f).filter(c => c.code === code ? oui : cochee(f, c)).map(c => c.code)
  reglages.value.choix = { ...reglages.value.choix, [reglages.value.version]: { ...colonnes.value, [f]: choisies } }
}

const lien = computed(() => {
  const r = reglages.value
  const q = new URLSearchParams({ version: r.version })
  if (!r.a_faire) q.append('a_faire', 'false')
  if (!r.guide) q.append('guide', 'false')
  for (const { code: f } of FEUILLES) {
    // une colonne gardée dans le navigateur mais retirée du backend serait refusée
    const connues = new Set(proposees(f).map(c => c.code))
    for (const c of colonnes.value[f] ?? []) if (connues.has(c)) q.append(`colonnes_${f}`, c)
  }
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
      <div class="space-y-6">
        <URadioGroup v-model="reglages.version" legend="Version" :items="VERSIONS" orientation="horizontal" variant="card" :ui="{ item: 'flex-1' }" />
        <UAlert
          v-if="reglages.version === 'interne'" color="warning" variant="subtle" icon="i-lucide-lock"
          title="Ne pas transmettre" description="Ce fichier contient les personnes qui ont refusé d'être contactées."
        />
        <div class="flex flex-wrap items-end gap-3">
          <UFormField label="Depuis le" size="sm"><UInput v-model="du" type="date" /></UFormField>
          <UFormField label="Jusqu'au" size="sm"><UInput v-model="au" type="date" /></UFormField>
          <UButton v-if="du || au" size="sm" variant="ghost" color="neutral" label="Toute la période" @click="toutePeriode" />
          <span v-else class="text-sm text-muted pb-1.5">Toute la période</span>
        </div>
        <fieldset class="flex flex-wrap gap-x-6 gap-y-2">
          <legend class="text-sm font-medium mb-2">Feuilles</legend>
          <UCheckbox v-model="reglages.a_faire" label="À faire" />
          <UCheckbox :model-value="true" disabled label="Détail" />
          <UCheckbox v-model="reglages.guide" label="Guide" />
          <UCheckbox :model-value="true" disabled label="Lisez-moi" />
        </fieldset>
        <div class="space-y-6">
          <template v-for="f in FEUILLES" :key="f.code">
            <fieldset v-if="f.code === 'detail' || reglages.a_faire">
              <legend class="text-sm font-medium mb-2">{{ f.titre }}</legend>
              <div class="grid grid-cols-2 sm:grid-cols-3 gap-x-4 gap-y-2">
                <UCheckbox
                  v-for="c in visibles(f.code)" :key="c.code" :label="c.libelle" :title="c.aide"
                  :model-value="cochee(f.code, c)" :disabled="c.obligatoire" @update:model-value="v => cocher(f.code, c.code, v === true)"
                />
              </div>
            </fieldset>
          </template>
          <p class="text-xs text-muted">La fiabilité est toujours livrée. « id_mouvement » aussi, dans une colonne masquée : il permet de retrouver une ligne d'un fichier à l'autre.</p>
        </div>
      </div>
    </template>
    <template #footer>
      <UButton variant="ghost" color="neutral" icon="i-lucide-rotate-ccw" label="Rétablir les réglages par défaut" @click="reglages = DEFAUT()" />
      <UButton :href="lien" icon="i-lucide-download" :label="`Télécharger (${total} ligne${total > 1 ? 's' : ''})`" />
    </template>
  </UModal>
</template>

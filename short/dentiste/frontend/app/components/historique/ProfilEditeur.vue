<script setup lang="ts">
// Éditeur d'un profil d'export enregistré (plans/plan-export-terrain.md, lot 1) : colonnes de « À faire » et de
// « Détail », leur ordre et leur libellé. Les règles (colonnes obligatoires, libellés uniques) sont vérifiées par l'API ;
// ici, les colonnes obligatoires ne peuvent simplement pas être retirées.
import type { ColonneExport, ColonneProfil, ProfilExport } from '~/types'

type Feuille = 'a_faire' | 'detail'
const props = defineProps<{
  modele: ProfilExport
  original: string | null // nom du profil enregistré modifié ; null : nouveau profil
  colonnes: Record<Feuille, ColonneExport[]>
}>()
const emit = defineEmits<{ fini: [nom: string], annule: [] }>()

const api = useApi()
// libellé vide dans l'éditeur, null pour l'API : le nom technique
type Ligne = { code: string, libelle: string }
const copie = (cols: ColonneProfil[]): Ligne[] => cols.map(c => ({ code: c.code, libelle: c.libelle ?? '' }))
const p = ref({ ...props.modele, a_faire: copie(props.modele.a_faire), detail: copie(props.modele.detail) })
const FEUILLES: { code: Feuille, titre: string }[] = [{ code: 'a_faire', titre: '« À faire »' }, { code: 'detail', titre: '« Détail »' }]
const ajout = ref<Record<Feuille, string | undefined>>({ a_faire: undefined, detail: undefined })
const enCours = ref(false)

const definition = (f: Feuille, code: string) => props.colonnes[f].find(c => c.code === code)
const restantes = (f: Feuille) => props.colonnes[f]
  .filter(c => !p.value[f].some(x => x.code === c.code))
  .map(c => ({ label: c.libelle, value: c.code }))

function deplacer(f: Feuille, i: number, sens: -1 | 1) {
  const liste = p.value[f]
  const j = i + sens
  if (j < 0 || j >= liste.length) return
  const [x] = liste.splice(i, 1) as [Ligne]
  liste.splice(j, 0, x)
}
function retirer(f: Feuille, i: number) {
  p.value[f].splice(i, 1)
}
function ajouter(f: Feuille) {
  const code = ajout.value[f]
  if (!code) return
  p.value[f].push({ code, libelle: definition(f, code)?.libelle ?? '' })
  ajout.value[f] = undefined
}

async function enregistrer() {
  enCours.value = true
  const api_ = (cols: Ligne[]): ColonneProfil[] => cols.map(c => ({ code: c.code, libelle: c.libelle.trim() || null }))
  const corps: ProfilExport = {
    ...p.value, nom: p.value.nom.trim(), a_faire: api_(p.value.a_faire), detail: api_(p.value.detail),
    lecture_seule: false, avertissements: []
  }
  const r = props.original === null
    ? await appel(api.POST('/v1/profils-export/{export}', { params: { path: { export: 'mouvements' } }, body: corps }), 'Profil enregistré')
    : await appel(api.PUT('/v1/profils-export/{export}/{nom}', { params: { path: { export: 'mouvements', nom: props.original } }, body: corps }), 'Profil enregistré')
  enCours.value = false
  if (r) emit('fini', r.nom)
}
</script>

<template>
  <div class="space-y-5">
    <UFormField label="Nom du profil" required>
      <UInput v-model="p.nom" class="w-full" maxlength="60" />
    </UFormField>
    <div class="flex flex-wrap gap-x-6 gap-y-2">
      <UCheckbox v-model="p.guide" label="Feuille « Guide »" />
      <UCheckbox v-model="p.commune_repli" label="Commune inconnue : afficher le code postal" />
      <UCheckbox v-model="p.regrouper" label="« À faire » : une ligne par visite (même adresse)" />
      <UCheckbox v-model="p.tri_priorite" label="« À faire » : priorité, puis distance" />
      <UCheckbox v-model="p.vocabulaire_simple" label="Sans sigles (RPPS, Sirene…)" />
    </div>
    <fieldset v-for="f in FEUILLES" :key="f.code" class="space-y-2">
      <legend class="text-sm font-medium mb-1">
        Colonnes de {{ f.titre }}, dans l'ordre
      </legend>
      <div v-for="(c, i) in p[f.code]" :key="c.code" class="flex items-center gap-2">
        <span class="w-6 text-xs text-muted text-right">{{ i + 1 }}</span>
        <UInput
          v-model="c.libelle" size="xs" class="flex-1" maxlength="60"
          :placeholder="definition(f.code, c.code)?.libelle" :title="definition(f.code, c.code)?.aide"
        />
        <span class="w-44 truncate text-xs text-muted" :title="c.code">{{ c.code }}{{ definition(f.code, c.code)?.masquee ? ' (masquée)' : '' }}</span>
        <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-arrow-up" aria-label="Monter" :disabled="i === 0" @click="deplacer(f.code, i, -1)" />
        <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-arrow-down" aria-label="Descendre" :disabled="i === p[f.code].length - 1" @click="deplacer(f.code, i, 1)" />
        <UButton
          size="xs" variant="ghost" color="error" icon="i-lucide-x" aria-label="Retirer"
          :disabled="definition(f.code, c.code)?.obligatoire" :title="definition(f.code, c.code)?.obligatoire ? 'Colonne obligatoire' : 'Retirer'"
          @click="retirer(f.code, i)"
        />
      </div>
      <div v-if="restantes(f.code).length" class="flex items-center gap-2 pl-8">
        <USelect v-model="ajout[f.code]" :items="restantes(f.code)" size="xs" class="flex-1" placeholder="Ajouter une colonne…" />
        <UButton size="xs" variant="outline" icon="i-lucide-plus" label="Ajouter" :disabled="!ajout[f.code]" @click="ajouter(f.code)" />
      </div>
    </fieldset>
    <p class="text-xs text-muted">
      Libellé vide : le nom technique. Obligatoires : « id_mouvement » (masquée), la fiabilité et, dans « À faire », les trois colonnes de suivi.
    </p>
    <div class="flex justify-end gap-2">
      <UButton variant="ghost" color="neutral" label="Annuler" @click="emit('annule')" />
      <UButton icon="i-lucide-save" label="Enregistrer le profil" :loading="enCours" :disabled="!p.nom.trim()" @click="enregistrer" />
    </div>
  </div>
</template>

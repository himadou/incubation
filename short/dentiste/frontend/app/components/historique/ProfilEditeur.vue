<script setup lang="ts">
// Éditeur d'un profil d'export enregistré (plans/plan-export-terrain.md, lots 1 et 1 bis) : colonnes de chaque feuille,
// leur ordre et leur libellé. Deux exports : « mouvements » (À faire, Détail) et « fichier » (fichier client du
// Configurateur : Cabinets). Les règles (colonnes obligatoires, libellés uniques) sont vérifiées par l'API ; ici, les
// colonnes obligatoires ne peuvent simplement pas être retirées.
import type { ColonneExport, ColonneProfil, ProfilExport, ProfilFichier } from '~/types'

type Export = 'mouvements' | 'fichier'
type Profil = ProfilExport | ProfilFichier
const props = withDefaults(defineProps<{
  modele: Profil
  original: string | null // nom du profil enregistré modifié ; null : nouveau profil
  colonnes: Record<string, ColonneExport[]>
  export?: Export
}>(), { export: 'mouvements' })
const emit = defineEmits<{ fini: [nom: string], annule: [] }>()

const api = useApi()
const FEUILLES: Record<Export, { code: string, titre: string }[]> = {
  mouvements: [{ code: 'a_faire', titre: '« À faire »' }, { code: 'detail', titre: '« Détail »' }],
  fichier: [{ code: 'cabinets', titre: '« Cabinets »' }]
}
const feuilles = FEUILLES[props.export]
// options booléennes de chaque export (mêmes noms que l'API)
const OPTIONS: Record<Export, { code: string, label: string }[]> = {
  mouvements: [
    { code: 'guide', label: 'Feuille « Guide »' },
    { code: 'commune_repli', label: 'Commune inconnue : afficher le code postal' },
    { code: 'regrouper', label: '« À faire » : une ligne par visite (même adresse)' },
    { code: 'tri_priorite', label: '« À faire » : priorité, puis distance' },
    { code: 'vocabulaire_simple', label: 'Sans sigles (RPPS, Sirene…)' }
  ],
  fichier: [
    { code: 'commune_repli', label: 'Commune inconnue : afficher le code postal' },
    { code: 'id_masque', label: 'Masquer la colonne id_structure' },
    { code: 'telephone_lisible', label: 'Téléphones au format 03 80 12 34 56' },
    { code: 'tri_priorite', label: 'Lignes par priorité, puis distance' }
  ]
}

// libellé vide dans l'éditeur, null pour l'API : le nom technique
type Ligne = { code: string, libelle: string }
const modele = props.modele as unknown as Record<string, unknown>
const nom = ref(String(modele.nom ?? ''))
const options = ref<Record<string, boolean>>(Object.fromEntries(OPTIONS[props.export].map(o => [o.code, !!modele[o.code]])))
const lignes = ref<Record<string, Ligne[]>>(Object.fromEntries(feuilles.map(f => [
  f.code, ((modele[f.code] ?? []) as ColonneProfil[]).map(c => ({ code: c.code, libelle: c.libelle ?? '' }))
])))
const ajout = ref<Record<string, string | undefined>>({})
const enCours = ref(false)

const definition = (f: string, code: string) => props.colonnes[f]?.find(c => c.code === code)
const restantes = (f: string) => (props.colonnes[f] ?? [])
  .filter(c => !lignes.value[f]?.some(x => x.code === c.code))
  .map(c => ({ label: c.libelle, value: c.code }))

function deplacer(f: string, i: number, sens: -1 | 1) {
  const liste = lignes.value[f]!
  const j = i + sens
  if (j < 0 || j >= liste.length) return
  const [x] = liste.splice(i, 1) as [Ligne]
  liste.splice(j, 0, x)
}
function retirer(f: string, i: number) {
  lignes.value[f]!.splice(i, 1)
}
function ajouter(f: string) {
  const code = ajout.value[f]
  if (!code) return
  const libelle = definition(f, code)?.libelle
  lignes.value[f]!.push({ code, libelle: !libelle || libelle === code ? '' : libelle })
  ajout.value[f] = undefined
}

async function enregistrer() {
  enCours.value = true
  const versApi = (cols: Ligne[]): ColonneProfil[] => cols.map(c => ({ code: c.code, libelle: c.libelle.trim() || null }))
  const corps = {
    ...modele, ...options.value, nom: nom.value.trim(),
    ...Object.fromEntries(feuilles.map(f => [f.code, versApi(lignes.value[f.code] ?? [])])),
    lecture_seule: false, avertissements: []
  } as unknown as Profil
  const r = props.original === null
    ? await appel(api.POST('/v1/profils-export/{export}', { params: { path: { export: props.export } }, body: corps }), 'Profil enregistré')
    : await appel(api.PUT('/v1/profils-export/{export}/{nom}', { params: { path: { export: props.export, nom: props.original } }, body: corps }), 'Profil enregistré')
  enCours.value = false
  if (r) emit('fini', r.nom)
}
</script>

<template>
  <div class="space-y-5">
    <UFormField label="Nom du profil" required>
      <UInput v-model="nom" class="w-full" maxlength="60" />
    </UFormField>
    <div class="flex flex-wrap gap-x-6 gap-y-2">
      <UCheckbox v-for="o in OPTIONS[props.export]" :key="o.code" v-model="options[o.code]" :label="o.label" />
    </div>
    <fieldset v-for="f in feuilles" :key="f.code" class="space-y-2">
      <legend class="text-sm font-medium mb-1">
        Colonnes de {{ f.titre }}, dans l'ordre
      </legend>
      <div v-for="(c, i) in lignes[f.code]" :key="c.code" class="flex items-center gap-2">
        <span class="w-6 text-xs text-muted text-right">{{ i + 1 }}</span>
        <UInput
          v-model="c.libelle" size="xs" class="flex-1" maxlength="60"
          :placeholder="definition(f.code, c.code)?.libelle" :title="definition(f.code, c.code)?.aide"
        />
        <span class="w-44 truncate text-xs text-muted" :title="c.code">{{ c.code }}{{ definition(f.code, c.code)?.masquee ? ' (masquée)' : '' }}</span>
        <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-arrow-up" aria-label="Monter" :disabled="i === 0" @click="deplacer(f.code, i, -1)" />
        <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-arrow-down" aria-label="Descendre" :disabled="i === (lignes[f.code]?.length ?? 0) - 1" @click="deplacer(f.code, i, 1)" />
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
      <template v-if="props.export === 'mouvements'">
        Libellé vide : le nom technique. Obligatoires : « id_mouvement » (masquée), la fiabilité et, dans « À faire », les trois colonnes de suivi.
      </template>
      <template v-else>
        Libellé vide : le nom technique. Obligatoire : « id_structure », qui retrouve un cabinet d'une livraison à l'autre.
      </template>
    </p>
    <div class="flex justify-end gap-2">
      <UButton variant="ghost" color="neutral" label="Annuler" @click="emit('annule')" />
      <UButton icon="i-lucide-save" label="Enregistrer le profil" :loading="enCours" :disabled="!nom.trim()" @click="enregistrer" />
    </div>
  </div>
</template>

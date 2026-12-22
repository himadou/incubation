<script setup lang="ts">
// Recrutement des labos (brief plans/brief-recrutement-labos.md, étape 4) : choisir les laboratoires à contacter
// pour le test de la demande. Données Sirene importées en local (`prospection labos import`) ; filtres, rayon,
// score et compteurs calculés par l'API. Les filtres vivent dans l'URL (liens partageables, bouton retour).
import type { TableColumn } from '@nuxt/ui'
import type { Commune, EtatImportLabos, LaboResume, ListeLabos, RechercheLabos, Tache } from '~/types'

const api = useApi()
const route = useRoute()
const router = useRouter()
const { referentiels, zones, charger: chargerReferentiels } = useReferentiels()

const f = ref<RechercheLabos>(depuisQuery(route.query))
const resultat = ref<ListeLabos>()
const etatImport = ref<EtatImportLabos>()
const chargement = ref(false)
// fiche ouverte : depuis le tableau, ou par ?labo=<siren> (lien depuis Prospects)
const ouvert = ref<Pick<LaboResume, 'siren' | 'nom' | 'commune'> | null>(
  typeof route.query.labo === 'string' ? { siren: route.query.labo, nom: '', commune: null } : null)
const ficheOuverte = computed({ get: () => !!ouvert.value, set: (v) => { if (!v) ouvert.value = null } })

// --- point de référence ---------------------------------------------------------------------------------
type TypeRef = 'aucun' | 'structure' | 'code_postal' | 'commune' | 'coordonnees'
const TYPES_REF = [
  { value: 'aucun', label: 'Aucun (pas de rayon)' }, { value: 'structure', label: 'Cabinet (structure RPPS)' },
  { value: 'code_postal', label: 'Code postal' }, { value: 'commune', label: 'Commune' }
]
const typeRef = ref<TypeRef>(f.value.ref_structure ? 'structure' : f.value.ref_code_postal ? 'code_postal'
  : f.value.ref_commune ? 'commune' : f.value.ref_lat !== undefined ? 'coordonnees' : 'aucun')
const saisieStructure = ref(f.value.ref_structure ?? '')
const saisieCp = ref(f.value.ref_code_postal ?? '')
const cpCommune = ref('')
const communes = ref<Commune[]>([])

const SANS_REF = { ref_structure: null, ref_code_postal: null, ref_commune: null, ref_lat: null, ref_lon: null }
function poserReference(champs: Partial<RechercheLabos>) {
  const tri = champs.ref_structure || champs.ref_code_postal || champs.ref_commune ? f.value.tri : (f.value.tri === 'distance' ? 'score' : f.value.tri)
  f.value = { ...f.value, ...SANS_REF, ...champs, tri, page: 1 }
}
watch(typeRef, (t) => {
  if (t === 'aucun') poserReference({})
  if (t === 'structure' && saisieStructure.value) poserReference({ ref_structure: saisieStructure.value.trim() })
  if (t === 'code_postal' && /^\d{5}$/.test(saisieCp.value)) poserReference({ ref_code_postal: saisieCp.value })
})
watch(saisieCp, (v) => { if (typeRef.value === 'code_postal' && /^\d{5}$/.test(v)) poserReference({ ref_code_postal: v }) })
function validerStructure() {
  if (saisieStructure.value.trim()) poserReference({ ref_structure: saisieStructure.value.trim() })
}
watch(cpCommune, async (v) => {
  communes.value = /^\d{5}$/.test(v) ? (await appel(api.GET('/v1/zones/communes', { params: { query: { code_postal: v } } }))) ?? [] : []
  if (communes.value.length === 1) poserReference({ ref_commune: communes.value[0]!.code_insee })
})
const rayon = computed({
  get: () => f.value.rayon_km ?? 40,
  set: (v: number) => { f.value = { ...f.value, rayon_km: v, page: 1 } }
})
const aReference = computed(() => !!(f.value.ref_structure || f.value.ref_code_postal || f.value.ref_commune || f.value.ref_lat !== undefined && f.value.ref_lat !== null))
const reference = computed(() => ({
  ref_structure: f.value.ref_structure, ref_code_postal: f.value.ref_code_postal, ref_commune: f.value.ref_commune,
  ref_lat: f.value.ref_lat, ref_lon: f.value.ref_lon, rayon_km: f.value.rayon_km, periode_jours: f.value.periode_jours
}))

// --- chargement, URL ------------------------------------------------------------------------------------
let minuterie: ReturnType<typeof setTimeout> | undefined
let demande = 0
async function charger() {
  const n = ++demande
  chargement.value = true
  const r = await appel(api.GET('/v1/labos', { params: { query: versParams(f.value) } }))
  if (n !== demande) return                       // une réponse plus récente arrive
  chargement.value = false
  if (r) resultat.value = r
}
watch(f, () => {
  selection.value = {}
  const q = versQuery(f.value)
  if (JSON.stringify(q) !== JSON.stringify(versQuery(depuisQuery(route.query)))) router.replace({ query: q as never })
  clearTimeout(minuterie)
  minuterie = setTimeout(charger, 250)
}, { deep: true })
// bouton retour / lien collé : l'URL fait foi
watch(() => route.query, (q) => {
  if (JSON.stringify(versQuery(depuisQuery(q))) !== JSON.stringify(versQuery(f.value))) f.value = depuisQuery(q)
})

onMounted(async () => {
  await chargerReferentiels()
  await chargerEtatImport()
  await charger()
  if (etatImport.value?.tache_en_cours) suivreImport(etatImport.value.tache_en_cours)
})

// --- mise à jour des données : import France par le worker (chaque semaine, ou bouton) --------------------------
const importEnCours = ref<Tache>()
async function chargerEtatImport() {
  etatImport.value = await appel(api.GET('/v1/labos/etat-import'))
}
async function mettreAJour() {
  const t = await appel(api.POST('/v1/labos/import'))
  if (t) await suivreImport(t.id)
}
async function suivreImport(id: number) {
  const fin = await suivreTache(id, x => (importEnCours.value = x))
  importEnCours.value = undefined
  await chargerEtatImport()
  if (fin?.statut === 'termine') {
    const b = fin.resultat as { labos?: number, changements?: Record<string, number> } | null
    const ch = b?.changements ?? {}
    const autres = (ch.tranche ?? 0) + (ch.forme ?? 0) + (ch.etablissements ?? 0) + (ch.opposition ?? 0)
    notifier({
      title: 'Labos mis à jour', color: 'success',
      description: `${b?.labos ?? 0} labos ; ${ch.nouveau ?? 0} nouveau(x), ${ch.absent ?? 0} disparu(s), ${autres} changement(s)`
    })
    await charger()
  } else if (fin?.statut === 'echec') {
    notifier({ title: 'Mise à jour des labos en échec', description: fin.erreur?.split('\n').at(-1) ?? '', color: 'error' })
  }
}
const infoImport = computed(() => {
  const e = etatImport.value
  if (!e) return ''
  const dernier = e.dernier_import?.fin ? `Dernier import le ${dateFr(e.dernier_import.fin)}` : 'Aucun import'
  return `${dernier}. Le worker refait l'import de toute la France tous les ${e.intervalle_jours} jours (prochain le ${dateFr(e.prochain_import)}).`
})

function prereglage(filtres: Record<string, unknown>) {
  const garde = Object.fromEntries(CHAMPS_REFERENCE.map(k => [k, f.value[k]]))
  f.value = { ...filtresParDefaut(), ...garde, ...filtres, page: 1 } as RechercheLabos
}
function reinitialiser() {
  const garde = Object.fromEntries(CHAMPS_REFERENCE.map(k => [k, f.value[k]]))
  f.value = { ...filtresParDefaut(), ...garde } as RechercheLabos
}

// --- tableau --------------------------------------------------------------------------------------------
const UButton = resolveComponent('UButton')
const UCheckbox = resolveComponent('UCheckbox')
// sélection (labos jamais contactés seulement) ; vidée à chaque changement de filtre ou de page
const selection = ref<Record<string, boolean>>({})
const selectionnes = computed(() => (resultat.value?.labos ?? []).filter(x => selection.value[x.siren]))
const selectionnable = (x: LaboResume) => x.statut_recrutement === 'nouveau'
const colonneSelection: TableColumn<LaboResume> = {
  id: 'choix',
  header: ({ table }) => h(UCheckbox, {
    'modelValue': table.getIsSomePageRowsSelected() ? 'indeterminate' : table.getIsAllPageRowsSelected(),
    'onUpdate:modelValue': (v: boolean | 'indeterminate') => table.toggleAllPageRowsSelected(!!v),
    'aria-label': 'Tout sélectionner'
  }),
  cell: ({ row }) => h(UCheckbox, {
    'modelValue': row.getIsSelected(), 'disabled': !row.getCanSelect(),
    'onUpdate:modelValue': (v: boolean | 'indeterminate') => row.toggleSelected(!!v),
    'aria-label': `Sélectionner ${row.original.nom}`
  })
}
function entete(label: string, tri: NonNullable<RechercheLabos['tri']>) {
  return () => h(UButton, {
    label, variant: 'ghost', color: 'neutral', size: 'xs', class: '-mx-2',
    disabled: tri === 'distance' && !aReference.value,
    trailingIcon: f.value.tri === tri ? 'i-lucide-arrow-down-wide-narrow' : 'i-lucide-arrow-up-down',
    onClick: () => { f.value = { ...f.value, tri, page: 1 } }
  })
}
const simple = (label: string) => () => h('span', { class: 'text-xs font-medium' }, label)
const colonnes = computed<TableColumn<LaboResume>[]>(() => [
  colonneSelection,
  { id: 'nom', header: entete('Laboratoire', 'nom') },
  { id: 'lieu', header: simple('Commune') },
  ...(aReference.value ? [{ id: 'distance', header: entete('Distance', 'distance') }] : []),
  { id: 'effectif', header: entete('Effectif', 'effectif') },
  { id: 'forme', header: simple('Forme') },
  { id: 'anciennete', header: entete('Ancienneté', 'date_creation') },
  { id: 'etablissements', header: simple('Établissements') },
  ...(resultat.value?.zone_active.disponible ? [{ id: 'zone', header: entete('Zone active', 'zone_active') }] : []),
  { id: 'score', header: entete('Score', 'score') },
  { id: 'statut', header: simple('Statut') }
])
const statutLibelle = (v: string) => referentiels.value?.labos.statuts.find(x => x.valeur === v)?.libelle ?? v
const tendanceLibelle = (v: string) => referentiels.value?.labos.tendances.find(x => x.valeur === v)?.libelle ?? v

// --- recrutement groupé ---------------------------------------------------------------------------------
const lotOuvert = ref(false)
const lotMotif = ref('')
const lotEnCours = ref(false)
function ouvrirLot() {
  const r = resultat.value?.reference
  lotMotif.value = r ? `Recrutement : rayon de ${r.rayon_km} km autour de ${r.libelle}` : 'Recrutement : filtres de la page Recrutement'
  lotOuvert.value = true
}
async function recruterLot() {
  lotEnCours.value = true
  const res = await appel(api.POST('/v1/labos/recruter-lot', { body: {
    motif: lotMotif.value, ref_structure: f.value.ref_structure ?? null,
    labos: selectionnes.value.map(x => ({ siren: x.siren, siret: x.siret_proche ?? null, distance_km: x.distance_km ?? null }))
  } }))
  lotEnCours.value = false
  if (!res) return
  const crees = res.filter(x => x.cree).length
  const erreurs = res.filter(x => x.erreur)
  notifier({
    title: `${crees} labo${crees > 1 ? 's' : ''} ajouté${crees > 1 ? 's' : ''} aux prospects`,
    description: [res.length - crees - erreurs.length ? `${res.length - crees - erreurs.length} déjà présent(s), non modifié(s)` : '',
      ...erreurs.map(e => `${e.siren} : ${e.erreur}`)].filter(Boolean).join(' · ') || undefined,
    color: erreurs.length ? 'warning' : 'success'
  })
  lotOuvert.value = false
  selection.value = {}
  await charger()
}
const page = computed({ get: () => f.value.page ?? 1, set: (p: number) => { f.value = { ...f.value, page: p } } })

const titreReference = computed(() => {
  const r = resultat.value
  if (!r) return ''
  const n = `${r.total} labo${r.total > 1 ? 's' : ''}`
  return r.reference ? `${n} dans un rayon de ${r.reference.rayon_km} km autour de ${r.reference.libelle}` : `${n} (aucun rayon)`
})
// R7.3 : vue liste ou carte de la concurrence (mêmes filtres, toutes pages)
const vueResultats = ref<'liste' | 'carte'>('liste')
const VUES_RESULTATS = [{ value: 'liste', label: 'Liste' }, { value: 'carte', label: 'Carte' }]
const paramsCarte = computed(() => {
  const { page: _p, taille: _t, ...q } = versParams(f.value) as Record<string, unknown>
  return q
})
// export XLSX : tous les labos filtrés, toutes pages, dans l'ordre du tri
const lienExport = computed(() => {
  const q = versParamsExport(f.value)
  return `${useApiBase()}/v1/labos/export${q ? `?${q}` : ''}`
})
const aucunImport = computed(() => etatImport.value && !etatImport.value.dernier_import)
</script>

<template>
  <Panneau id="recrutement" titre="Recrutement des labos">
    <template #actions>
      <span v-if="resultat?.source.date" class="text-xs text-muted hidden md:inline">Sirene, données du {{ dateFr(resultat.source.date) }}</span>
      <UTooltip :text="importEnCours ? (importEnCours.progression || 'En attente du worker…') : infoImport">
        <UButton
          size="xs" variant="outline" color="neutral" icon="i-lucide-refresh-cw" :loading="!!importEnCours"
          :label="importEnCours ? 'Mise à jour…' : 'Mettre à jour'" :disabled="!!importEnCours" @click="mettreAJour"
        />
      </UTooltip>
    </template>

    <UAlert
      v-if="etatImport?.dernier_echec && !importEnCours" color="error" variant="subtle" icon="i-lucide-triangle-alert" class="mb-4 shrink-0"
      title="Dernière mise à jour des labos en échec"
      :description="`Le ${dateFr(etatImport.dernier_echec.fin)} : ${etatImport.dernier_echec.erreur}. Nouvel essai automatique le ${dateFr(etatImport.prochain_import)}.`"
    />

    <UAlert
      v-if="aucunImport" color="warning" variant="subtle" icon="i-lucide-database" class="mb-4 shrink-0"
      title="Aucun labo importé" description="Cliquer sur « Mettre à jour » (import de toute la France par le worker, environ 2 min), ou : uv run prospection labos import --tout-france."
    />

    <!-- point de référence et rayon -->
    <UCard class="mb-4 shrink-0" :ui="{ body: 'p-4 sm:p-4' }">
      <div class="flex flex-wrap items-end gap-3">
        <UFormField label="Point de référence">
          <USelect v-model="typeRef" :items="TYPES_REF.concat(typeRef === 'coordonnees' ? [{ value: 'coordonnees', label: 'Coordonnées (lien)' }] : [])" class="w-60" />
        </UFormField>
        <UFormField v-if="typeRef === 'structure'" label="Identifiant de structure RPPS" help="Depuis l'historique : bouton « Labos à proximité »">
          <UInput v-model="saisieStructure" placeholder="R10000…" class="w-56" @keydown.enter="validerStructure" @blur="validerStructure" />
        </UFormField>
        <UFormField v-if="typeRef === 'code_postal'" label="Code postal">
          <UInput v-model="saisieCp" maxlength="5" placeholder="21000" class="w-28" />
        </UFormField>
        <template v-if="typeRef === 'commune'">
          <UFormField label="Code postal de la commune">
            <UInput v-model="cpCommune" maxlength="5" placeholder="21000" class="w-28" />
          </UFormField>
          <UFormField v-if="communes.length > 1" label="Commune">
            <USelect
              :model-value="f.ref_commune ?? undefined" :items="communes.map(c => ({ value: c.code_insee, label: c.nom }))" class="w-56" placeholder="Choisir…"
              @update:model-value="v => poserReference({ ref_commune: v as string })"
            />
          </UFormField>
        </template>
        <UFormField :label="typeRef === 'aucun' ? `Rayon (zone active) : ${rayon} km` : `Rayon : ${rayon} km`" class="w-64">
          <USlider v-model="rayon" :min="referentiels?.labos.rayon.min ?? 1" :max="referentiels?.labos.rayon.max ?? 100" :step="1" />
        </UFormField>
      </div>
      <p class="text-sm mt-3">
        <span class="font-medium">{{ titreReference }}</span>
        <span v-if="resultat?.reference && resultat.reference.niveau !== 'coordonnées'" class="text-muted"> (placé au centre de la {{ resultat.reference.niveau === 'commune' ? 'commune' : 'zone du code postal' }})</span>
        <span v-if="resultat?.exclus_opposition" class="text-muted"> · {{ resultat.exclus_opposition }} exclu{{ resultat.exclus_opposition > 1 ? 's' : '' }} (opposition à la diffusion commerciale, non affichés)</span>
      </p>
    </UCard>

    <div class="grid gap-6 lg:grid-cols-[17rem_1fr] shrink-0">
      <aside v-if="referentiels" class="lg:border-r lg:border-default lg:pr-4">
        <RecrutementFiltres v-model="f" :facettes="resultat?.facettes ?? {}" :referentiels="referentiels.labos" :zones="zones" :zone="resultat?.zone_active ?? null" @prereglage="prereglage" @reinitialiser="reinitialiser" />
      </aside>

      <div class="min-w-0">
        <div class="flex items-center gap-3 mb-2 min-h-8">
          <template v-if="selectionnes.length">
            <span class="text-sm">{{ selectionnes.length }} sélectionné{{ selectionnes.length > 1 ? 's' : '' }}</span>
            <UButton size="sm" icon="i-lucide-user-plus" label="Ajouter à Prospects" @click="ouvrirLot" />
            <UButton size="sm" variant="ghost" color="neutral" label="Désélectionner" @click="selection = {}" />
          </template>
          <span v-else class="text-xs text-muted">Cocher des labos jamais contactés pour les ajouter aux prospects.</span>
          <UTabs v-model="vueResultats" :items="VUES_RESULTATS" :content="false" size="xs" class="ml-auto w-40" />
          <UTooltip :text="`Tous les labos filtrés (${resultat?.total ?? 0}), toutes pages, dans l'ordre du tri`">
            <UButton
              size="sm" color="neutral" variant="outline" icon="i-lucide-sheet" label="Export Excel"
              :href="lienExport" :disabled="!resultat?.total"
            />
          </UTooltip>
        </div>
        <RecrutementCarte v-if="vueResultats === 'carte'" :params="paramsCarte" class="shrink-0" @ouvrir="p => ouvert = { siren: p.siren, nom: p.nom, commune: p.commune ?? null }" />
        <UTable
          v-else
          v-model:row-selection="selection" :get-row-id="(x: LaboResume) => x.siren" :row-selection-options="{ enableRowSelection: r => selectionnable(r.original) }"
          :data="resultat?.labos ?? []" :columns="colonnes" :loading="chargement" :ui="{ th: 'px-2 py-2', td: 'px-2 py-2 whitespace-normal align-top text-sm' }">
          <template #nom-cell="{ row }">
            <UButton variant="link" color="neutral" class="p-0 font-medium text-left whitespace-normal max-w-64" :label="row.original.nom" @click="ouvert = row.original" />
            <div class="flex flex-wrap gap-1 mt-0.5">
              <UBadge size="sm" :color="UNIVERS_COULEUR[row.original.univers]" variant="subtle">{{ UNIVERS_COURT[row.original.univers] }}</UBadge>
              <UBadge v-if="row.original.est_groupe" size="sm" color="neutral" variant="subtle">groupe</UBadge>
              <UBadge v-for="s in row.original.signaux" :key="s" size="sm" color="neutral" variant="outline">{{ referentiels?.labos.types_signal.find(t => t.valeur === s)?.libelle ?? s }}</UBadge>
            </div>
          </template>
          <template #lieu-cell="{ row }">{{ row.original.commune ?? '—' }} <span class="text-xs text-muted">{{ row.original.code_postal }}</span></template>
          <template #distance-cell="{ row }"><span class="tabular-nums">{{ row.original.distance_km === null || row.original.distance_km === undefined ? '—' : `${row.original.distance_km.toLocaleString('fr-FR')} km` }}</span></template>
          <template #effectif-cell="{ row }">
            {{ row.original.tranche_libelle ?? '—' }}
            <UTooltip v-if="TENDANCE_ICONE[row.original.tendance]" :text="tendanceLibelle(row.original.tendance)">
              <UIcon :name="TENDANCE_ICONE[row.original.tendance]!" class="align-middle" :class="row.original.tendance === 'baisse' ? 'text-error' : row.original.tendance === 'hausse' ? 'text-success' : 'text-muted'" />
            </UTooltip>
            <span v-if="row.original.annee_tranche_effectif" class="text-xs text-muted block">{{ row.original.annee_tranche_effectif }}</span>
          </template>
          <template #forme-cell="{ row }"><UTooltip :text="row.original.nature_libelle ?? ''"><span>{{ row.original.nature_courte ?? '—' }}</span></UTooltip></template>
          <template #anciennete-cell="{ row }">{{ ancienneteFr(row.original.anciennete_ans) }}</template>
          <template #etablissements-cell="{ row }"><span class="tabular-nums">{{ row.original.nb_etablissements_ouverts ?? '—' }}</span></template>
          <template #score-cell="{ row }">
            <UTooltip :text="row.original.score_detail.map(c => `+${c.points} ${c.libelle}`).join(' · ') || 'Aucun critère'">
              <UBadge color="primary" variant="soft" class="tabular-nums">{{ row.original.score }}</UBadge>
            </UTooltip>
          </template>
          <template #zone-cell="{ row }">
            <span class="tabular-nums" :class="row.original.nb_evenements_proches ? '' : 'text-muted'">{{ row.original.nb_evenements_proches ?? '—' }}</span>
          </template>
          <template #statut-cell="{ row }">
            <UBadge v-if="row.original.statut_recrutement !== 'nouveau'" size="sm" :color="STATUT_COULEUR[row.original.statut_recrutement]" variant="subtle">
              {{ statutLibelle(row.original.statut_recrutement) }}
            </UBadge>
            <span v-else class="text-xs text-muted">jamais contacté</span>
          </template>
          <template #empty>
            <div class="py-8 text-center space-y-2">
              <p class="text-muted">{{ aReference ? `Aucun labo dans un rayon de ${rayon} km avec ces filtres.` : 'Aucun labo avec ces filtres.' }}</p>
              <UButton v-if="aReference && rayon < 100" size="sm" variant="outline" :label="`Élargir à ${Math.min(rayon + 20, 100)} km`" @click="rayon = Math.min(rayon + 20, 100)" />
              <UButton v-else size="sm" variant="outline" label="Réinitialiser les filtres" @click="reinitialiser" />
            </div>
          </template>
        </UTable>
        <div v-if="vueResultats === 'liste' && resultat && resultat.total > resultat.taille" class="flex justify-center mt-4">
          <UPagination v-model:page="page" :total="resultat.total" :items-per-page="resultat.taille" />
        </div>
        <p class="text-xs text-muted mt-4">
          Source : {{ resultat?.source.libelle ?? 'Sirene (Insee)' }}<template v-if="resultat?.source.date">, données du {{ dateFr(resultat.source.date) }}</template>.
          Aucun nom de dirigeant : la personne à contacter se trouve à la main. Rien n'est envoyé depuis cette page.
        </p>
      </div>
    </div>

    <USlideover v-model:open="ficheOuverte" :title="ouvert?.nom || 'Laboratoire'" :description="ouvert ? `${ouvert.commune ? `${ouvert.commune} · ` : ''}SIREN ${ouvert.siren}` : ''" :ui="{ content: 'max-w-xl' }">
      <template #body>
        <RecrutementFiche v-if="ouvert" :siren="ouvert.siren" :reference="reference" @change="charger" />
      </template>
    </USlideover>

    <UModal v-model:open="lotOuvert" title="Ajouter à Prospects">
      <template #body>
        <div class="space-y-3 text-sm">
          <p>{{ selectionnes.length }} labo{{ selectionnes.length > 1 ? 's' : '' }} : {{ selectionnes.map(x => x.nom).join(', ') }}.</p>
          <UFormField label="Motif (gardé dans chaque prospect)">
            <UTextarea v-model="lotMotif" :rows="2" autoresize class="w-full" />
          </UFormField>
          <p class="text-xs text-muted">
            Un prospect « labo » par SIREN, sans nom de contact (il se trouve à la main), avec l'établissement le plus proche et sa distance.
            Un labo déjà présent n'est pas modifié. Rien n'est envoyé.
          </p>
        </div>
      </template>
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton color="neutral" variant="ghost" label="Annuler" @click="lotOuvert = false" />
          <UButton label="Ajouter" :loading="lotEnCours" @click="recruterLot" />
        </div>
      </template>
    </UModal>
  </Panneau>
</template>

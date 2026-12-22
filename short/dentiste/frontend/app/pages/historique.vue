<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { EtatHistorique, Evenement, Mouvement, Tache } from '~/types'
import type { ZoneLabo } from '~/components/historique/Zone.vue'

const api = useApi()
const { zones, referentiels, charger: chargerZones } = useReferentiels()
const etat = ref<EtatHistorique | null>()
// R6.5 : sources archivées en retard ou absentes (silence de l'amont, archivage arrêté…)
const sourcesEnRetard = ref<{ source: string, libelle: string, derniere?: string | null, age_jours?: number | null, alerte_jours: number, statut: string }[]>([])
async function chargerFraicheur() {
  const r = await appel(api.GET('/v1/sources/fraicheur'))
  sourcesEnRetard.value = (r ?? []).filter(x => x.statut !== 'a_jour' && x.automatique)
}
const evenements = ref<Evenement[]>([])
// deux vues : « Mouvements », lisible par un labo et identique à l'export ; « Événements RPPS », brute, pour vérifier un cas
const vue = ref<'mouvements' | 'evenements'>('mouvements')
const VUES = [{ value: 'mouvements', label: 'Mouvements' }, { value: 'evenements', label: 'Événements RPPS' }]
const mouvements = ref<Mouvement[]>([])
const total = ref(0)
// zone du labo, gardée dans le navigateur ; Argentan et 40 km à la première visite (spécification de l'export)
const CLE_ZONE = 'historique-zone'
const zone = ref<ZoneLabo>({ code_postal: '61200', code_commune: '61006', rayon_km: 40 })
try {
  zone.value = { ...zone.value, ...JSON.parse(localStorage.getItem(CLE_ZONE) ?? '{}') }
} catch { /* réglage illisible ou stockage refusé : valeurs par défaut */ }
const administratif = ref(false)
const types = ref<string[]>([])
// « événements » = catégories pour un labo (backend : categories.py) ; l'administratif est masqué par défaut.
// Les types techniques du RPPS (« changements RPPS ») restent visibles en petit et filtrables dans « Filtres avancés ».
type CodeCategorie = NonNullable<Evenement['categorie']>
const categories = ref<CodeCategorie[]>([])
const CATEGORIES = computed(() => referentiels.value?.categories_evenement ?? [])
const CATEGORIE = computed(() => Object.fromEntries(CATEGORIES.value.map(c => [c.code, c])))
const COULEUR_PRIORITE: Record<number, 'error' | 'warning' | 'info'> = { 1: 'error', 2: 'warning', 3: 'info' }
// sous-types (v4.13) : la priorité d'un événement est celle de son sous-type ; filtre proposé seulement pour les
// catégories qui en ont plusieurs (Installation, Reprise d'un cabinet, Nouveau lieu, Départ)
type CodeSousType = NonNullable<Evenement['sous_type']>
const sousTypes = ref<CodeSousType[]>([])
// calculés par mouvement : aucun événement RPPS brut ne les porte
const SOUS_TYPES_MOUVEMENT = new Set<string>(['autre_site', 'hors_zone', 'arrivee_ameli'])
const SOUS_TYPES_FILTRE = computed(() => CATEGORIES.value.filter(c => c.sous_types.length > 1)
  .flatMap(c => c.sous_types.filter(s => vue.value === 'mouvements' || !SOUS_TYPES_MOUVEMENT.has(s.code)).map(s => ({ value: s.code as CodeSousType, label: `${c.libelle} : ${s.libelle}` }))))
const plusieursSousTypes = (code?: string | null) => (CATEGORIE.value[code ?? '']?.sous_types.length ?? 0) > 1
const avances = ref(false)
const departements = ref<string[]>([])
const du = ref('')
const au = ref('')
// tri : par date (défaut, plus récents d'abord) ou par lieu (communes qui ont le plus d'événements d'abord)
const tri = ref<'date' | 'lieu' | 'depart'>('date')
// « départs d'abord » n'existe que pour les mouvements
const TRIS = computed(() => [{ value: 'date', label: 'Trier par date' }, { value: 'lieu', label: 'Trier par lieu' },
  ...(vue.value === 'mouvements' ? [{ value: 'depart', label: "Départs d'abord" }] : [])])
const LIMITE = 1000
const chargement = ref(false)

const LIBELLES: Record<string, string> = {
  apparu: 'Nouveau cabinet', rattachee: 'Rattachée', administratif: 'Changement administratif', succession: 'Succession', praticien_nouveau: 'Nouveau praticien', demenage: 'Déménagement',
  contact_modifie: 'Contact modifié', arrivee: 'Arrivée', detachee: 'Détachée', disparu: 'Disparu', reapparu: 'Réapparu'
}

const filtres = computed(() => ({
  type: types.value.length ? types.value : undefined,
  departement: departements.value.length ? departements.value : undefined,
  du: du.value || undefined, au: au.value || undefined,
  categorie: categories.value.length ? categories.value : undefined,
  sous_type: sousTypes.value.length ? sousTypes.value : undefined
}))
// zone et administratif : paramètres de la vue « Mouvements » et de l'export
const filtresLisibles = computed(() => ({
  ...filtres.value, tri: tri.value, administratif: administratif.value,
  ...(zone.value.code_commune ? { code_commune: zone.value.code_commune, rayon_km: zone.value.rayon_km } : {})
}))
let demande = 0
async function charger() {
  const n = ++demande          // seule la dernière demande s'affiche (le rayon change vite)
  chargement.value = true
  if (vue.value === 'mouvements') {
    const r = await appel(api.GET('/v1/mouvements', { params: { query: { ...filtresLisibles.value, limite: LIMITE } } }))
    if (n !== demande) return
    mouvements.value = r?.mouvements ?? []
    total.value = r?.total ?? 0
  } else {
    // la vue brute n'a pas de paramètre « administratif » : il passe par la liste des catégories
    const utiles = categories.value.length ? categories.value : CATEGORIES.value.filter(c => c.code !== 'administratif').map(c => c.code as CodeCategorie)
    const categorie = administratif.value ? [...utiles, 'administratif' as CodeCategorie] : utiles
    const r = await appel(api.GET('/v1/evenements', { params: { query: { ...filtres.value, tri: tri.value === 'depart' ? 'date' as const : tri.value, categorie, limite: LIMITE } } }))
    if (n !== demande) return
    evenements.value = r ?? []
    total.value = evenements.value.length
  }
  chargement.value = false
}
onMounted(async () => {
  await chargerZones()
  categories.value = CATEGORIES.value.filter(c => c.par_defaut).map(c => c.code as CodeCategorie)
  etat.value = await appel(api.GET('/v1/historique'))
  await chargerFraicheur()
  await charger()
})
watch(vue, (v) => {
  if (v !== 'evenements') return
  sousTypes.value = sousTypes.value.filter(s => !SOUS_TYPES_MOUVEMENT.has(s))
  if (tri.value === 'depart') tri.value = 'date'
})
watch([types, categories, sousTypes, departements, du, au, tri, vue, administratif, zone], charger, { deep: true })
watch(zone, (z) => {
  try { localStorage.setItem(CLE_ZONE, JSON.stringify(z)) } catch { /* stockage refusé : la zone ne sera pas gardée */ }
})

// « Mettre à jour » : l'API vérifie d'abord si c'est nécessaire et ne lance que la tâche utile (jamais en double) ;
// un archivage est suivi de la reconstruction que le worker enchaîne
const majEnCours = ref<Tache>()
const LIBELLE_TACHE: Record<string, string> = { archive: 'Archivage des extractions', historique: "Reconstruction de l'historique" }
async function mettreAJour() {
  let r = await appel(api.POST('/v1/historique/mise-a-jour'))
  if (!r) return
  if (r.avertissement) notifier({ title: 'Attention', description: r.avertissement, color: 'warning' })
  if (!r.tache_id) {
    notifier({ title: r.action === 'aucune' && r.raison.startsWith('À jour') ? 'Historique à jour' : 'Rien de lancé', description: r.raison, color: 'neutral' })
    return
  }
  notifier({ title: 'Mise à jour lancée', description: r.raison, color: 'info' })
  let fin: Tache | undefined
  while (r?.tache_id) {
    fin = await suivreTache(r.tache_id, x => (majEnCours.value = x))
    if (fin?.statut !== 'termine' || fin.type !== 'archive') break
    r = await appel(api.POST('/v1/historique/mise-a-jour'))   // la reconstruction enchaînée par le worker
    if (r?.action !== 'suivre') break
  }
  majEnCours.value = undefined
  etat.value = await appel(api.GET('/v1/historique'))
  await charger()
  if (fin?.statut === 'echec') {
    notifier({ title: `${LIBELLE_TACHE[fin.type] ?? 'Tâche'} en échec`, description: fin.erreur?.split('\n')[0] ?? '', color: 'error' })
  } else if (fin) {
    notifier({ title: 'Historique mis à jour', description: `Dernière extraction : ${dateFr(etat.value?.derniere)}`, color: 'success' })
  }
}

const colonnes: TableColumn<Evenement>[] = [
  { accessorKey: 'jour', header: 'Jour' },
  { accessorKey: 'categorie', header: 'Événement' },
  { id: 'structure', header: 'Structure' },
  { id: 'lieu', header: 'Lieu' },
  { accessorKey: 'detail', header: 'Détail' },
  { id: 'labos', header: '' }
]
// Un cabinet qui apparaît, déménage ou change de mains : les labos à contacter autour de lui (page Recrutement)
// tri par lieu : un filet au-dessus de la première ligne de chaque lieu
const debutLieu = (i: number) => tri.value === 'lieu' && i > 0 && evenements.value[i]?.lieu !== evenements.value[i - 1]?.lieu
const POUR_RECRUTEMENT = new Set(['installation', 'reprise', 'nouveau_lieu', 'equipe'])
// cartes de chiffres : une par événement utile au labo
const CARTES = computed(() => CATEGORIES.value.filter(c => c.par_defaut))

// Aide : une fenêtre qu'on lit puis qu'on ferme (un tooltip long débordait de l'écran)
type Aide = { titre: string, sections: { titre?: string, texte: string }[] }
const aide = ref<Aide>()
const aideOuverte = computed({ get: () => !!aide.value, set: (v) => { if (!v) aide.value = undefined } })
function aideCategorie(code?: string | null, sousType?: string | null) {
  const c = CATEGORIE.value[code ?? '']
  if (!c) return
  const s = c.sous_types.length > 1 ? c.sous_types.find(x => x.code === sousType) : undefined
  const priorite = s ? s.priorite : c.priorite
  aide.value = {
    titre: (s ? `${c.libelle} : ${s.libelle}` : c.libelle) + (priorite ? ` (priorité ${priorite})` : ''),
    sections: [
      { titre: 'Ce cas', texte: s ? `${s.definition}${s.exemple ? ` Exemple (inventé) : ${s.exemple}` : ''}` : '' },
      { titre: 'Sous-types', texte: !s && c.sous_types.length > 1 ? c.sous_types.map(x => `${x.libelle} (priorité ${x.priorite}) : ${x.definition}`).join(' ') : '' },
      { titre: 'Définition', texte: c.definition },
      { titre: 'Pour le labo', texte: c.pour_le_labo },
      { titre: 'Que faire', texte: c.que_faire },
      { titre: 'Exemple (inventé)', texte: c.exemple },
      { titre: 'Ce que montre le RPPS', texte: c.ce_que_montre_le_rpps },
      { titre: 'À vérifier', texte: c.a_verifier }
    ].filter(x => x.texte)
  }
}
function aideEtablissement(etablissement?: string | null) {
  aide.value = {
    titre: 'En établissement',
    sections: [{
      texte: `${etablissement} : site dans un établissement de santé, souvent des vacations ou un bloc opératoire plutôt qu'un cabinet. Le standard ne connaît pas toujours le praticien : appelez plutôt son cabinet principal.`
    }]
  }
}
function aideMiseAJour() {
  aide.value = {
    titre: 'Mettre à jour',
    sections: [{ texte: 'Vérifie si l\'ANS a publié une nouvelle extraction ou si une extraction archivée manque à l\'historique, et ne lance que ce qui est nécessaire. Le worker le fait aussi de lui-même, régulièrement.' }]
  }
}
</script>

<template>
  <Panneau id="historique" titre="Historique RPPS">
    <template #actions>
      <span v-if="majEnCours" class="text-xs text-muted">
        {{ LIBELLE_TACHE[majEnCours.type] ?? 'Tâche' }} : {{ majEnCours.progression || 'en attente du worker…' }}
      </span>
      <UButton
        size="xs" variant="outline" color="neutral" icon="i-lucide-refresh-cw" :loading="!!majEnCours"
        :label="majEnCours ? 'Mise à jour…' : 'Mettre à jour'" :disabled="!!majEnCours" @click="mettreAJour"
      />
      <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-circle-help" aria-label="Aide : Mettre à jour" @click="aideMiseAJour" />
    </template>
    <div v-if="etat" class="grid gap-4 sm:grid-cols-3 mb-4">
      <Stat label="Extractions acceptées" :valeur="etat.extractions.length" :detail="`du ${dateFr(etat.premiere)} au ${dateFr(etat.derniere)}`" />
      <Stat label="Structures présentes" :valeur="etat.structures_presentes.toLocaleString('fr-FR')" />
      <Stat label="Changements administratifs" :valeur="etat.par_categorie?.administratif ?? 0" detail="masqués par défaut : écritures du RPPS sans changement sur le terrain" />
    </div>
    <div v-if="etat" class="grid gap-4 grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 mb-6">
      <Stat v-for="c in CARTES" :key="c.code" :label="c.libelle" :valeur="etat.par_categorie?.[c.code] ?? 0" :detail="c.priorite ? `France, priorité ${c.priorite}` : 'France'">
        <template #action>
          <UButton size="xs" variant="ghost" color="neutral" icon="i-lucide-circle-help" :aria-label="`Aide : ${c.libelle}`" class="-mt-1 -mr-1" @click="aideCategorie(c.code)" />
        </template>
      </Stat>
    </div>
    <UAlert
      v-if="etat?.echec_publication" color="error" variant="subtle" icon="i-lucide-triangle-alert" class="mb-3"
      :title="`Mise à jour de l'historique en échec depuis le ${dateFr(etat.echec_publication.depuis)} (${etat.echec_publication.essais} essai${etat.echec_publication.essais > 1 ? 's' : ''})`"
      :description="`La page montre la version publiée le ${dateFr(etat.publiee_le)} : les extractions archivées depuis n'y sont pas. Dernière erreur, le ${dateFr(etat.echec_publication.fin)} : ${etat.echec_publication.erreur}`"
    />
    <UAlert
      v-for="x in sourcesEnRetard" :key="x.source" color="warning" variant="subtle" icon="i-lucide-clock-alert" class="mb-3"
      :title="x.statut === 'absente' ? `${x.libelle} : aucune copie archivée` : `${x.libelle} : dernière copie du ${dateFr(x.derniere ?? '')}, il y a ${x.age_jours} jours`"
      :description="`Alerte au-delà de ${x.alerte_jours} jours sans nouvelle copie : vérifier l'archivage (journal du worker) ou une interruption de la source.`"
    />
    <UAlert v-for="a in etat?.alertes ?? []" :key="a" color="warning" variant="subtle" icon="i-lucide-triangle-alert" :title="a" class="mb-3" />
    <UAlert
      v-for="(raison, jour) in etat?.bloquees ?? {}" :key="jour" color="error" variant="subtle" icon="i-lucide-shield-alert"
      :title="`Extraction du ${dateFr(String(jour))} bloquée`" :description="raison" class="mb-3"
    />

    <div class="flex flex-wrap items-end gap-x-6 gap-y-3 mb-4">
      <UTabs v-model="vue" :items="VUES" :content="false" size="sm" aria-label="Vue" />
      <HistoriqueZone v-if="vue === 'mouvements'" v-model="zone" />
      <UCheckbox v-model="administratif" label="Afficher l'administratif" class="pb-2" />
    </div>
    <HistoriquePortrait v-if="vue === 'mouvements'" :zone="zone" />
    <div class="flex flex-wrap gap-3 mb-4">
      <USelectMenu
        v-model="categories" multiple class="w-72" placeholder="Tous les événements" value-key="value" aria-label="Événements"
        :items="CATEGORIES.filter(c => c.code !== 'administratif').map(c => ({ value: c.code as CodeCategorie, label: c.libelle }))"
      />
      <USelectMenu
        v-model="sousTypes" multiple class="w-72" placeholder="Tous les sous-types" value-key="value" aria-label="Sous-types"
        :items="SOUS_TYPES_FILTRE"
      />
      <USelectMenu
        v-model="departements" multiple class="w-72" placeholder="Tous les départements" value-key="value"
        :items="(zones?.departements ?? []).map(d => ({ value: d.code, label: `${d.code} – ${d.nom}` }))"
      />
      <UInput v-model="du" type="date" />
      <UInput v-model="au" type="date" />
      <USelect v-model="tri" :items="TRIS" class="w-44" aria-label="Tri" />
      <UButton
        size="sm" variant="ghost" color="neutral" :icon="avances ? 'i-lucide-chevron-up' : 'i-lucide-sliders-horizontal'"
        :label="types.length ? `Filtres avancés (${types.length})` : 'Filtres avancés'" @click="avances = !avances"
      />
      <span class="text-sm text-muted self-center">{{ total }} {{ vue === 'mouvements' ? 'mouvement(s)' : 'événement(s)' }}</span>
      <HistoriqueExport v-if="vue === 'mouvements'" v-model:du="du" v-model:au="au" :filtres="filtresLisibles" :total="total" class="ml-auto" />
    </div>
    <div v-if="avances" class="flex flex-wrap items-center gap-3 mb-4">
      <USelectMenu
        v-model="types" multiple class="w-80" placeholder="Tous les changements RPPS" value-key="value" aria-label="Changements RPPS"
        :items="Object.entries(LIBELLES).map(([value, label]) => ({ value, label }))"
      />
      <span class="text-xs text-muted">Ce que le RPPS montre, d'où l'événement est déduit : utile pour vérifier un cas.</span>
    </div>
    <p v-if="total > LIMITE || (vue === 'evenements' && total >= LIMITE)" class="text-xs text-muted mb-2">
      Seules les {{ LIMITE }} premières lignes sont affichées ; les compteurs par lieu portent sur toutes les lignes filtrées, et l'export XLSX les contient toutes.
    </p>
    <HistoriqueMouvements
      v-if="vue === 'mouvements'" :mouvements="mouvements" :chargement="chargement" :tri="tri" :couleurs="COULEUR_PRIORITE"
      :recrutement="POUR_RECRUTEMENT" @aide-categorie="aideCategorie" @aide-etablissement="aideEtablissement"
    />
    <UTable
      v-else
      :data="evenements" :columns="colonnes" :loading="chargement" empty="Aucun événement." class="shrink-0"
      :ui="{ td: 'align-top whitespace-normal' }"
      :meta="{ class: { tr: (row: { index: number }) => debutLieu(row.index) ? 'border-t-2 border-accented' : '' } }"
    >
      <template #jour-cell="{ row }">{{ periodeFr(row.original.jour, row.original.jour_precedent) }}</template>
      <!-- le détail est long : retour à la ligne, sinon il pousse les colonnes hors de l'écran -->
      <template #detail-cell="{ row }">
        <span class="block min-w-64 max-w-xl break-words">{{ row.original.detail }}</span>
      </template>
      <template #categorie-cell="{ row }">
        <div class="flex items-center gap-0.5">
          <UBadge
            :color="row.original.priorite ? COULEUR_PRIORITE[row.original.priorite] : 'neutral'"
            :variant="row.original.priorite === 1 ? 'solid' : 'subtle'" class="whitespace-nowrap"
          >
            {{ row.original.categorie_libelle }}
          </UBadge>
          <UButton
            size="xs" variant="link" color="neutral" icon="i-lucide-circle-help" :aria-label="`Aide : ${row.original.categorie_libelle}`"
            @click="aideCategorie(row.original.categorie, row.original.sous_type)"
          />
        </div>
        <span v-if="plusieursSousTypes(row.original.categorie)" class="text-xs block mt-1">{{ row.original.sous_type_libelle }}</span>
        <span v-if="row.original.fiabilite !== 'sur'" class="text-xs text-warning block">{{ row.original.fiabilite === 'probable' ? 'probable' : 'à vérifier' }}</span>
        <span class="text-xs text-muted block mt-1">RPPS : {{ LIBELLES[row.original.type] ?? row.original.type }}</span>
      </template>
      <template #structure-cell="{ row }">
        {{ row.original.enseigne || row.original.raison_sociale || row.original.id_structure }}
        <span class="text-xs text-muted block">{{ row.original.type_structure }}{{ row.original.rpps ? ` · RPPS ${row.original.rpps}` : '' }}</span>
      </template>
      <template #lieu-cell="{ row }">
        {{ row.original.code_postal }} {{ row.original.commune }}
        <span v-if="row.original.complement_adresse" class="text-xs text-muted block">{{ row.original.complement_adresse }}</span>
        <span v-if="row.original.etablissement" class="inline-flex items-center mr-1">
          <UBadge size="sm" color="warning" variant="subtle" icon="i-lucide-hospital" class="whitespace-nowrap">En établissement</UBadge>
          <UButton
            size="xs" variant="link" color="neutral" icon="i-lucide-circle-help" aria-label="Aide : En établissement"
            @click="aideEtablissement(row.original.etablissement)"
          />
        </span>
        <UBadge v-if="tri === 'lieu' && row.original.nb_evenements_lieu" size="sm" color="neutral" variant="subtle" class="ml-1 tabular-nums">
          {{ row.original.nb_evenements_lieu }} événement{{ row.original.nb_evenements_lieu > 1 ? 's' : '' }}
        </UBadge>
      </template>
      <template #labos-cell="{ row }">
        <UButton
          v-if="POUR_RECRUTEMENT.has(row.original.categorie ?? '')" size="xs" variant="outline" icon="i-lucide-radar" label="Labos à proximité"
          :to="{ path: '/recrutement', query: { ref_structure: row.original.id_structure } }"
        />
      </template>
    </UTable>
    <UModal v-model:open="aideOuverte" :title="aide?.titre ?? ''" :ui="{ content: 'max-w-xl' }">
      <template #body>
        <div class="space-y-3 text-sm">
          <div v-for="(x, i) in aide?.sections ?? []" :key="i">
            <p v-if="x.titre" class="font-medium">{{ x.titre }}</p>
            <p class="text-muted">{{ x.texte }}</p>
          </div>
        </div>
      </template>
      <template #footer>
        <UButton label="Fermer" color="neutral" variant="outline" class="ml-auto" @click="aide = undefined" />
      </template>
    </UModal>
    <p class="text-xs text-muted mt-4">Source : RPPS – Annuaire Santé. Différentiel calculé sur les extractions archivées ; usage interne.</p>
  </Panneau>
</template>

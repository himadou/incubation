<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { EtatHistorique, Evenement, Tache } from '~/types'

const api = useApi()
const { zones, referentiels, charger: chargerZones } = useReferentiels()
const etat = ref<EtatHistorique | null>()
const evenements = ref<Evenement[]>([])
const types = ref<string[]>([])
// catégories pour un labo (backend : categories.py) ; l'administratif est masqué par défaut
type CodeCategorie = NonNullable<Evenement['categorie']>
const categories = ref<CodeCategorie[]>([])
const CATEGORIES = computed(() => referentiels.value?.categories_evenement ?? [])
const CATEGORIE = computed(() => Object.fromEntries(CATEGORIES.value.map(c => [c.code, c])))
const COULEUR_PRIORITE: Record<number, 'error' | 'warning' | 'info'> = { 1: 'error', 2: 'warning', 3: 'info' }
const departements = ref<string[]>([])
const du = ref('')
const au = ref('')
// tri : par date (défaut, plus récents d'abord) ou par lieu (communes qui ont le plus d'événements d'abord)
const tri = ref<'date' | 'lieu'>('date')
const TRIS = [{ value: 'date', label: 'Trier par date' }, { value: 'lieu', label: 'Trier par lieu' }]
const LIMITE = 1000
const chargement = ref(false)

const LIBELLES: Record<string, string> = {
  apparu: 'Nouveau cabinet', rattachee: 'Rattachée', administratif: 'Changement administratif', succession: 'Succession', praticien_nouveau: 'Nouveau praticien', demenage: 'Déménagement',
  contact_modifie: 'Contact modifié', detachee: 'Détachée', disparu: 'Disparu', reapparu: 'Réapparu'
}

async function charger() {
  chargement.value = true
  evenements.value = (await appel(api.GET('/v1/evenements', {
    params: { query: {
      type: types.value.length ? types.value : undefined,
      departement: departements.value.length ? departements.value : undefined,
      du: du.value || undefined, au: au.value || undefined, limite: LIMITE, tri: tri.value,
      categorie: categories.value.length ? categories.value : undefined
    } }
  }))) ?? []
  chargement.value = false
}
onMounted(async () => {
  await chargerZones()
  categories.value = CATEGORIES.value.filter(c => c.par_defaut).map(c => c.code as CodeCategorie)
  etat.value = await appel(api.GET('/v1/historique'))
  await charger()
})
watch([types, categories, departements, du, au, tri], charger, { deep: true })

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

// export XLSX : mêmes filtres que la liste, sans limite
const lienExport = computed(() => {
  const q = new URLSearchParams()
  categories.value.forEach(c => q.append('categorie', c))
  types.value.forEach(t => q.append('type', t))
  departements.value.forEach(d => q.append('departement', d))
  if (du.value) q.set('du', du.value)
  if (au.value) q.set('au', au.value)
  if (tri.value !== 'date') q.set('tri', tri.value)
  const s = q.toString()
  return `${useApiBase()}/v1/evenements/export${s ? `?${s}` : ''}`
})

const colonnes: TableColumn<Evenement>[] = [
  { accessorKey: 'jour', header: 'Jour' },
  { accessorKey: 'categorie', header: 'Catégorie' },
  { accessorKey: 'type', header: 'Événement' },
  { id: 'structure', header: 'Structure' },
  { id: 'lieu', header: 'Lieu' },
  { accessorKey: 'detail', header: 'Détail' },
  { id: 'labos', header: '' }
]
// Un cabinet qui apparaît, déménage ou change de mains : les labos à contacter autour de lui (page Recrutement)
// tri par lieu : un filet au-dessus de la première ligne de chaque lieu
const debutLieu = (i: number) => tri.value === 'lieu' && i > 0 && evenements.value[i]?.lieu !== evenements.value[i - 1]?.lieu
const POUR_RECRUTEMENT = new Set(['apparu', 'demenage', 'succession', 'praticien_nouveau', 'reapparu'])
</script>

<template>
  <Panneau id="historique" titre="Historique RPPS">
    <template #actions>
      <UTooltip :text="majEnCours ? `${LIBELLE_TACHE[majEnCours.type] ?? 'Tâche'} : ${majEnCours.progression || 'en attente du worker…'}` : 'Vérifie si l\'ANS a publié une nouvelle extraction ou si une extraction archivée manque à l\'historique, et ne lance que ce qui est nécessaire. Le worker le fait aussi de lui-même, régulièrement.'">
        <UButton
          size="xs" variant="outline" color="neutral" icon="i-lucide-refresh-cw" :loading="!!majEnCours"
          :label="majEnCours ? 'Mise à jour…' : 'Mettre à jour'" :disabled="!!majEnCours" @click="mettreAJour"
        />
      </UTooltip>
    </template>
    <div v-if="etat" class="grid gap-4 sm:grid-cols-4 mb-6">
      <Stat label="Extractions acceptées" :valeur="etat.extractions.length" :detail="`du ${dateFr(etat.premiere)} au ${dateFr(etat.derniere)}`" />
      <Stat label="Structures présentes" :valeur="etat.structures_presentes.toLocaleString('fr-FR')" />
      <Stat label="Nouveaux cabinets" :valeur="etat.evenements.apparu ?? 0" :detail="`${etat.evenements.praticien_nouveau ?? 0} nouveaux praticiens ; ${etat.evenements.rattachee ?? 0} rattachées et ${etat.evenements.administratif ?? 0} changements administratifs (pas nouveaux)`" />
      <Stat label="Disparus" :valeur="etat.evenements.disparu ?? 0" :detail="`après ${etat.delai_disparu} extractions d'absence ; ${etat.structures_detachees ?? 0} détachées (toujours livrées) ; ${etat.evenements.succession ?? 0} successions`" />
    </div>
    <UAlert
      v-if="etat?.echec_publication" color="error" variant="subtle" icon="i-lucide-triangle-alert" class="mb-3"
      :title="`Mise à jour de l'historique en échec depuis le ${dateFr(etat.echec_publication.depuis)} (${etat.echec_publication.essais} essai${etat.echec_publication.essais > 1 ? 's' : ''})`"
      :description="`La page montre la version publiée le ${dateFr(etat.publiee_le)} : les extractions archivées depuis n'y sont pas. Dernière erreur, le ${dateFr(etat.echec_publication.fin)} : ${etat.echec_publication.erreur}`"
    />
    <UAlert v-for="a in etat?.alertes ?? []" :key="a" color="warning" variant="subtle" icon="i-lucide-triangle-alert" :title="a" class="mb-3" />
    <UAlert
      v-for="(raison, jour) in etat?.bloquees ?? {}" :key="jour" color="error" variant="subtle" icon="i-lucide-shield-alert"
      :title="`Extraction du ${dateFr(String(jour))} bloquée`" :description="raison" class="mb-3"
    />

    <div class="flex flex-wrap gap-3 mb-4">
      <USelectMenu
        v-model="categories" multiple class="w-72" placeholder="Toutes les catégories" value-key="value" aria-label="Catégories"
        :items="CATEGORIES.map(c => ({ value: c.code as CodeCategorie, label: c.libelle }))"
      />
      <USelectMenu
        v-model="types" multiple class="w-72" placeholder="Tous les événements" value-key="value"
        :items="Object.entries(LIBELLES).map(([value, label]) => ({ value, label }))"
      />
      <USelectMenu
        v-model="departements" multiple class="w-72" placeholder="Tous les départements" value-key="value"
        :items="(zones?.departements ?? []).map(d => ({ value: d.code, label: `${d.code} – ${d.nom}` }))"
      />
      <UInput v-model="du" type="date" />
      <UInput v-model="au" type="date" />
      <USelect v-model="tri" :items="TRIS" class="w-44" aria-label="Tri" />
      <span class="text-sm text-muted self-center">{{ evenements.length }} événement(s)</span>
      <UButton :href="lienExport" color="neutral" variant="outline" icon="i-lucide-sheet" label="Export XLSX" class="ml-auto" />
    </div>
    <p v-if="tri === 'lieu' && evenements.length >= LIMITE" class="text-xs text-muted mb-2">
      Seuls les {{ LIMITE }} premiers événements sont affichés ; les compteurs par lieu portent sur tous les événements filtrés, et l'export XLSX les contient tous.
    </p>
    <UTable
      :data="evenements" :columns="colonnes" :loading="chargement" empty="Aucun événement."
      :meta="{ class: { tr: (row: { index: number }) => debutLieu(row.index) ? 'border-t-2 border-accented' : '' } }"
    >
      <template #jour-cell="{ row }">{{ periodeFr(row.original.jour, row.original.jour_precedent) }}</template>
      <template #categorie-cell="{ row }">
        <UTooltip :text="`${CATEGORIE[row.original.categorie ?? '']?.definition ?? ''} Que faire : ${row.original.que_faire}`">
          <UBadge
            :color="row.original.priorite ? COULEUR_PRIORITE[row.original.priorite] : 'neutral'"
            :variant="row.original.priorite === 1 ? 'solid' : 'subtle'"
          >
            {{ row.original.categorie_libelle }}
          </UBadge>
        </UTooltip>
      </template>
      <template #type-cell="{ row }"><UBadge variant="outline" color="neutral">{{ LIBELLES[row.original.type] ?? row.original.type }}</UBadge></template>
      <template #structure-cell="{ row }">
        {{ row.original.enseigne || row.original.raison_sociale || row.original.id_structure }}
        <span class="text-xs text-muted block">{{ row.original.type_structure }}{{ row.original.rpps ? ` · RPPS ${row.original.rpps}` : '' }}</span>
      </template>
      <template #lieu-cell="{ row }">
        {{ row.original.code_postal }} {{ row.original.commune }}
        <span v-if="row.original.complement_adresse" class="text-xs text-muted block">{{ row.original.complement_adresse }}</span>
        <UTooltip
          v-if="row.original.etablissement"
          :text="`${row.original.etablissement} : site dans un établissement de santé, souvent des vacations ou un bloc opératoire plutôt qu'un cabinet. Le standard ne connaît pas toujours le praticien : appelez plutôt son cabinet principal.`"
        >
          <UBadge size="sm" color="warning" variant="subtle" icon="i-lucide-hospital" class="mr-1">En établissement</UBadge>
        </UTooltip>
        <UBadge v-if="tri === 'lieu' && row.original.nb_evenements_lieu" size="sm" color="neutral" variant="subtle" class="ml-1 tabular-nums">
          {{ row.original.nb_evenements_lieu }} événement{{ row.original.nb_evenements_lieu > 1 ? 's' : '' }}
        </UBadge>
      </template>
      <template #labos-cell="{ row }">
        <UButton
          v-if="POUR_RECRUTEMENT.has(row.original.type)" size="xs" variant="outline" icon="i-lucide-radar" label="Labos à proximité"
          :to="{ path: '/recrutement', query: { ref_structure: row.original.id_structure } }"
        />
      </template>
    </UTable>
    <p class="text-xs text-muted mt-4">Source : RPPS – Annuaire Santé. Différentiel calculé sur les extractions archivées ; usage interne.</p>
  </Panneau>
</template>

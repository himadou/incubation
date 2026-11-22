<script setup lang="ts">
// Les 30 conversations du test de demande : fiche de notes du script (docs/script-conversations.md §4 et §7).
// La base locale est la seule source ; le tableur XLSX n'est qu'un export.
import type { TableColumn } from '@nuxt/ui'
import type { Conversation, Synthese } from '~/types'

const api = useApi()
const route = useRoute()
const { referentiels, charger: chargerRef } = useReferentiels()
const conversations = ref<Conversation[]>([])
const synthese = ref<Synthese>()

async function charger() {
  const [c, s] = await Promise.all([appel(api.GET('/v1/conversations')), appel(api.GET('/v1/synthese'))])
  conversations.value = c ?? []
  synthese.value = s
}
onMounted(async () => {
  await Promise.all([chargerRef(), charger()])
  const id = Number(route.query.id)
  const c = conversations.value.find(x => x.id === id)
  if (c) ouvrir(c)
})

const GROUPES: { titre: string, aide?: string, champs: string[] }[] = [
  { titre: 'Prospect', champs: ['date', 'segment', 'entreprise', 'interlocuteur', 'courriel', 'telephone', 'zone', 'sites_zone', 'prix_annonce', 'canal_origine'] },
  { titre: 'B. Sa situation actuelle', aide: 'Questions 1 à 5 : le cœur du test', champs: ['cinq_derniers_cabinets', 'delai_connaissance_installation', 'fichier_deja_achete', 'prix_paye', 'temps_prospection_mois', 'valeur_cabinet_an'] },
  { titre: 'C. Ses paramètres', aide: 'Questions 7 à 9', champs: ['zone_voulue', 'interets', 'frequence', 'interet_alerte_cessions', 'interet_licence'] },
  { titre: 'D. Démonstration', champs: ['utile', 'manque'] },
  { titre: 'E. Prix et prévente', aide: 'Seuls « devis signé » et « payé » comptent comme prévente', champs: ['reaction_prix', 'objection_principale', 'prevente', 'montant', 'recommandations'] },
  { titre: 'Suite', champs: ['opposition', 'prochaine_action', 'date_relance', 'relance_envoyee', 'notes'] }
]
const LIBELLES: Record<string, string> = {
  date: 'Date de la conversation', sites_zone: 'Sites dans la zone', prix_annonce: 'Prix annoncé', canal_origine: 'Canal d\'origine',
  cinq_derniers_cabinets: 'Ses 5 derniers cabinets gagnés', delai_connaissance_installation: 'Délai pour apprendre une installation',
  fichier_deja_achete: 'Fichier déjà acheté', prix_paye: 'Prix payé', temps_prospection_mois: 'Temps de prospection par mois',
  valeur_cabinet_an: 'Valeur d\'un cabinet par an', zone_voulue: 'Zone voulue', interets: 'Cabinets qui l\'intéressent',
  interet_alerte_cessions: 'Intérêt alerte reprises / cessions', interet_licence: 'Intérêt licence multi-clients',
  utile: 'Ce qui est utile', manque: 'Ce qui manque', reaction_prix: 'Réaction au prix (mot pour mot)',
  objection_principale: 'Objection principale', prevente: 'Prévente', montant: 'Montant (€ HT)',
  recommandations: 'Recommandations (noms donnés)', opposition: 'Refuse d\'être recontacté', prochaine_action: 'Prochaine action',
  date_relance: 'Date de relance', relance_envoyee: 'Relance envoyée', telephone: 'Téléphone'
}
const LONGS = new Set(['cinq_derniers_cabinets', 'utile', 'manque', 'reaction_prix', 'notes', 'recommandations', 'interets'])
const DATES = new Set(['date', 'date_relance'])
const VIDE = '__vide__'   // une option de liste ne peut pas avoir une valeur vide
const choix = computed(() => Object.fromEntries((referentiels.value?.champs_conversation ?? []).map(c => [c.nom, c.choix])))
const libelle = (c: string) => LIBELLES[c] ?? c.charAt(0).toUpperCase() + c.slice(1).replaceAll('_', ' ')

const colonnes: TableColumn<Conversation>[] = [
  { accessorKey: 'numero', header: 'N°' },
  { id: 'date', header: 'Date' },
  { id: 'segment', header: 'Segment' },
  { id: 'qui', header: 'Prospect' },
  { id: 'prevente', header: 'Prévente' },
  { id: 'suite', header: 'Prochaine action' }
]
const couleurPrevente = (p: string) => (p === 'payé' || p === 'devis signé') ? 'success' : p === 'devis envoyé' ? 'info' : 'neutral'

// --- fiche ---------------------------------------------------------------------------------------------
const ouverte = ref(false)
const courante = ref<Conversation>()
const champs = ref<Record<string, string>>({})
function ouvrir(c: Conversation) {
  courante.value = c
  champs.value = { ...c.champs }
  ouverte.value = true
}
async function nouvelle() {
  const c = await appel(api.POST('/v1/conversations', { body: { champs: {} } }))
  if (c) {
    await charger()
    ouvrir(c)
  }
}
async function enregistrer() {
  if (!courante.value) return
  const valeurs = Object.fromEntries(Object.entries(champs.value).map(([k, v]) => [k, v === VIDE ? '' : v]))
  const modifies = Object.fromEntries(Object.entries(valeurs).filter(([k, v]) => (courante.value!.champs[k] ?? '') !== (v ?? '')))
  const c = await appel(api.PATCH('/v1/conversations/{id_}', { params: { path: { id_: courante.value.id } }, body: { champs: modifies } }), 'Fiche enregistrée')
  if (c) {
    ouverte.value = false
    await charger()
  }
}
</script>

<template>
  <Panneau id="conversations" titre="Conversations">
    <template #actions>
      <UButton :href="`${useApiBase()}/v1/conversations/export`" color="neutral" variant="outline" icon="i-lucide-sheet" label="Export XLSX" />
      <UButton icon="i-lucide-plus" label="Nouvelle conversation" @click="nouvelle" />
    </template>

    <div v-if="synthese" class="grid gap-4 sm:grid-cols-4 mb-6">
      <Stat label="Décision" :valeur="synthese.decision" :detail="`GO dès ${synthese.seuil_go} préventes`" />
      <Stat label="Préventes" :valeur="`${synthese.preventes} / ${synthese.seuil_go}`" :detail="euros(synthese.montant_prevendu_ht)" />
      <Stat label="Conversations tenues" :valeur="`${synthese.conversations_tenues} / ${synthese.objectif}`" detail="une date renseignée = tenue" />
      <Stat label="Suivis" :valeur="synthese.prospects_suivis" :detail="`${synthese.devis_envoyes_sans_reponse} devis sans réponse`" />
    </div>

    <UTable :data="conversations" :columns="colonnes" empty="Aucune conversation : créez-en une depuis un prospect." @select="(_e: Event, row: any) => ouvrir(row.original)">
      <template #date-cell="{ row }">{{ dateFr(row.original.champs.date) }}</template>
      <template #segment-cell="{ row }">{{ row.original.champs.segment || '—' }}</template>
      <template #qui-cell="{ row }">
        <span class="font-medium">{{ row.original.champs.entreprise || '—' }}</span>
        <span class="text-muted ml-1">{{ row.original.champs.interlocuteur }}</span>
        <UBadge v-if="row.original.champs.opposition === 'oui'" color="error" variant="subtle" class="ml-1">opposition</UBadge>
      </template>
      <template #prevente-cell="{ row }">
        <UBadge v-if="row.original.champs.prevente" :color="couleurPrevente(row.original.champs.prevente)" variant="subtle">
          {{ row.original.champs.prevente }}{{ row.original.champs.montant ? ` · ${row.original.champs.montant} €` : '' }}
        </UBadge>
      </template>
      <template #suite-cell="{ row }">
        {{ row.original.champs.prochaine_action }}
        <span v-if="row.original.champs.date_relance" class="text-muted">· {{ dateFr(row.original.champs.date_relance) }}</span>
      </template>
    </UTable>

    <USlideover v-model:open="ouverte" :title="`Conversation n° ${courante?.numero ?? ''}`" :ui="{ content: 'max-w-2xl' }">
      <template #body>
        <div class="space-y-6">
          <section v-for="g in GROUPES" :key="g.titre">
            <p class="font-medium">{{ g.titre }}</p>
            <p v-if="g.aide" class="text-xs text-muted mb-2">{{ g.aide }}</p>
            <div class="grid gap-3 sm:grid-cols-2 mt-2">
              <UFormField v-for="c in g.champs" :key="c" :label="libelle(c)" :class="LONGS.has(c) ? 'sm:col-span-2' : ''">
                <USelect v-if="choix[c]" v-model="champs[c]" :items="[{ label: '—', value: VIDE }, ...choix[c]!.map(v => ({ label: v, value: v }))]" placeholder="—" class="w-full" />
                <UTextarea v-else-if="LONGS.has(c)" v-model="champs[c]" :rows="2" autoresize class="w-full" />
                <UInput v-else v-model="champs[c]" :type="DATES.has(c) ? 'date' : 'text'" class="w-full" />
              </UFormField>
            </div>
          </section>
        </div>
      </template>
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton color="neutral" variant="ghost" label="Fermer" @click="ouverte = false" />
          <UButton label="Enregistrer" @click="enregistrer" />
        </div>
      </template>
    </USlideover>
  </Panneau>
</template>

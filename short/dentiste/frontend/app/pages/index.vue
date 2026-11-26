<script setup lang="ts">
import type { Etat, Synthese, EtatHistorique, Evenement } from '~/types'

const api = useApi()
const etat = ref<Etat>()
const synthese = ref<Synthese>()
const historique = ref<EtatHistorique | null>()
const evenements = ref<Evenement[]>([])
const nbOppositions = ref(0)

const LIBELLES: Record<string, string> = {
  apparu: 'Nouveau cabinet', rattachee: 'Rattachée', administratif: 'Changement administratif', succession: 'Succession', praticien_nouveau: 'Nouveau praticien', demenage: 'Déménagement',
  contact_modifie: 'Contact modifié', detachee: 'Détachée', disparu: 'Disparu', reapparu: 'Réapparu'
}

async function charger() {
  const [e, s, h, ev, o] = await Promise.all([
    appel(api.GET('/v1/etat')),
    appel(api.GET('/v1/synthese')),
    appel(api.GET('/v1/historique')),
    appel(api.GET('/v1/evenements', { params: { query: { type: ['apparu', 'praticien_nouveau'], limite: 12 } } })),
    appel(api.GET('/v1/oppositions'))
  ])
  etat.value = e
  synthese.value = s
  historique.value = h
  evenements.value = ev ?? []
  nbOppositions.value = o?.length ?? 0
}
onMounted(charger)

const couleurDecision = computed(() => ({
  GO: 'success', AJUSTER: 'warning', STOP: 'error', 'en cours': 'neutral'
} as const)[synthese.value?.decision ?? 'en cours'])
</script>

<template>
  <Panneau id="tableau" titre="Tableau de bord">
    <template #actions>
      <UButton icon="i-lucide-refresh-cw" color="neutral" variant="ghost" label="Actualiser" @click="charger" />
    </template>

    <div v-if="synthese" class="space-y-6">
      <UCard>
        <div class="flex flex-wrap items-center gap-6">
          <div>
            <p class="text-sm text-muted">Décision du test de demande</p>
            <UBadge :color="couleurDecision" size="xl" variant="subtle" class="mt-1 text-lg font-semibold">
              {{ synthese.decision }}
            </UBadge>
          </div>
          <div class="flex-1 min-w-64 space-y-3">
            <div>
              <div class="flex justify-between text-sm">
                <span>Préventes (devis signé ou payé)</span>
                <span class="font-medium">{{ synthese.preventes }} / {{ synthese.seuil_go }}</span>
              </div>
              <UProgress :model-value="Math.min(synthese.preventes, synthese.seuil_go)" :max="synthese.seuil_go" color="success" />
            </div>
            <div>
              <div class="flex justify-between text-sm">
                <span>Conversations tenues</span>
                <span class="font-medium">{{ synthese.conversations_tenues }} / {{ synthese.objectif }}</span>
              </div>
              <UProgress :model-value="Math.min(synthese.conversations_tenues, synthese.objectif)" :max="synthese.objectif" />
            </div>
          </div>
          <p class="text-xs text-muted max-w-72">
            GO si au moins {{ synthese.seuil_go }} préventes ; AJUSTER si 1 ou 2 ; STOP si aucune après {{ synthese.objectif }} conversations.
            Seules les ventes réelles décident : l'application ne fait que compter.
          </p>
        </div>
      </UCard>

      <div class="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Montant prévendu" :valeur="euros(synthese.montant_prevendu_ht)" icon="i-lucide-euro" />
        <Stat label="Prospects suivis" :valeur="synthese.prospects_suivis" :detail="`${etat?.base.prospects ?? 0} prospects dans la base`" icon="i-lucide-users" />
        <Stat label="Devis sans réponse" :valeur="synthese.devis_envoyes_sans_reponse" icon="i-lucide-file-clock" />
        <Stat label="Oppositions" :valeur="nbOppositions" :detail="`${synthese.oppositions} dans les conversations`" icon="i-lucide-ban" />
      </div>

      <div class="grid gap-4 xl:grid-cols-2">
        <UCard>
          <template #header>
            <p class="font-medium">Par segment</p>
          </template>
          <table class="w-full text-sm">
            <thead class="text-muted text-left">
              <tr><th class="py-1">Segment</th><th>Objectif</th><th>Suivis</th><th>Tenues</th><th>Préventes</th></tr>
            </thead>
            <tbody>
              <tr v-for="s in synthese.par_segment" :key="s.segment" class="border-t border-default">
                <td class="py-1.5">{{ s.segment }}</td><td>{{ s.objectif }}</td><td>{{ s.suivis }}</td>
                <td>{{ s.tenues }}</td><td class="font-medium">{{ s.preventes }}</td>
              </tr>
            </tbody>
          </table>
          <div class="mt-4 flex flex-wrap gap-2">
            <UBadge v-for="(n, o) in synthese.objections" :key="o" color="neutral" variant="outline">
              {{ o }} : {{ n }}
            </UBadge>
          </div>
          <p class="text-xs text-muted mt-2">
            Objections principales · intérêt alerte cessions : {{ synthese.interet_alerte_cessions }} · intérêt licence : {{ synthese.interet_licence }}
          </p>
        </UCard>

        <UCard>
          <template #header>
            <div class="flex items-center justify-between">
              <p class="font-medium">Données</p>
              <UBadge :color="etat?.worker.actif ? 'success' : 'error'" variant="subtle">
                worker {{ etat?.worker.actif ? 'actif' : 'arrêté' }}
              </UBadge>
            </div>
          </template>
          <dl v-if="etat" class="grid grid-cols-2 gap-y-2 text-sm">
            <dt class="text-muted">Dernière extraction RPPS</dt><dd>{{ dateFr(etat.rpps.derniere) }}</dd>
            <dt class="text-muted">Archive depuis le</dt><dd>{{ dateFr(etat.rpps.premiere) }} ({{ etat.rpps.extractions }} extractions)</dd>
            <dt class="text-muted">Couverture</dt>
            <dd v-if="etat.couverture">
              {{ etat.couverture.archivees }}/{{ etat.couverture.publiees }} publications archivées
              <span v-if="etat.couverture.manquees.length" class="text-muted block text-xs">
                manquées (perdues, l'historique continue) : {{ etat.couverture.manquees.map(dateFr).join(', ') }}
              </span>
            </dd>
            <dd v-else class="text-muted">pas encore mesurée</dd>
            <dt class="text-muted">Structures présentes</dt><dd>{{ historique?.structures_presentes?.toLocaleString('fr-FR') ?? '—' }}</dd>
            <dt class="text-muted">Tâches</dt>
            <dd>
              <span v-for="(n, s) in etat.taches" :key="s" class="mr-2">{{ s }} : {{ n }}</span>
            </dd>
          </dl>
          <UAlert
            v-for="a in etat?.alertes ?? []" :key="a" class="mt-3" color="warning" variant="subtle"
            icon="i-lucide-triangle-alert" :title="a"
          />
        </UCard>
      </div>

      <UCard>
        <template #header>
          <div class="flex items-center justify-between">
            <p class="font-medium">Apparitions récentes</p>
            <UButton to="/historique" variant="link" label="Tout l'historique" trailing-icon="i-lucide-arrow-right" />
          </div>
        </template>
        <p v-if="!evenements.length" class="text-sm text-muted">Aucune apparition depuis le début de l'archive.</p>
        <ul class="divide-y divide-default text-sm">
          <li v-for="e in evenements" :key="`${e.jour}-${e.type}-${e.id_structure}-${e.rpps}`" class="py-2 flex flex-wrap gap-x-3">
            <span class="text-muted">{{ periodeFr(e.jour, e.jour_precedent) }}</span>
            <UBadge :color="e.type === 'apparu' ? 'primary' : 'info'" variant="subtle">{{ LIBELLES[e.type] ?? e.type }}</UBadge>
            <span class="font-medium">{{ e.enseigne || e.raison_sociale || e.id_structure }}</span>
            <span class="text-muted">{{ e.code_postal }} {{ e.commune }}</span>
          </li>
        </ul>
      </UCard>
    </div>
  </Panneau>
</template>

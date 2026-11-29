<script setup lang="ts">
// Fiche d'un labo (panneau coulissant) : données Sirene avec source et date, établissements (distance au point
// de référence), détail du score, signaux saisis, historique des imports. Aucun nom de dirigeant (l'API n'en a pas).
import type { FicheLabo, RechercheLabos } from '~/types'

const props = defineProps<{ siren: string, reference: Pick<RechercheLabos, 'ref_structure' | 'ref_code_postal' | 'ref_commune' | 'ref_lat' | 'ref_lon' | 'rayon_km'> }>()
const api = useApi()
const { referentiels } = useReferentiels()
const fiche = ref<FicheLabo>()
const chargement = ref(false)

async function charger() {
  chargement.value = true
  fiche.value = await appel(api.GET('/v1/labos/{siren}', {
    params: { path: { siren: props.siren }, query: versParams(props.reference as RechercheLabos) as never }
  }))
  chargement.value = false
}
watch(() => [props.siren, props.reference], charger, { immediate: true, deep: true })

const typeSignal = (t: string) => referentiels.value?.labos.types_signal.find(x => x.valeur === t)?.libelle ?? t
const montant = (v: number | null | undefined) => (v === null || v === undefined ? '—' : `${v.toLocaleString('fr-FR')} €`)
const CHANGEMENTS: Record<string, string> = {
  nouveau: 'Apparu dans l\'import', absent: 'Absent de l\'import', tranche: 'Tranche d\'effectif', forme: 'Forme juridique',
  etablissements: 'Établissements ouverts', opposition: 'Opposition à la diffusion'
}
// Vérification à la main sur l'annuaire officiel de l'État (lien, pas de moissonnage)
const lienAnnuaire = computed(() => `https://annuaire-entreprises.data.gouv.fr/entreprise/${props.siren}`)
</script>

<template>
  <div v-if="chargement && !fiche" class="text-sm text-muted">Chargement…</div>
  <div v-else-if="fiche" class="space-y-6 text-sm">
    <div class="flex flex-wrap items-center gap-2">
      <UBadge :color="UNIVERS_COULEUR[fiche.univers]" variant="subtle">Labo {{ UNIVERS_COURT[fiche.univers] }}</UBadge>
      <UBadge v-if="fiche.est_groupe" color="neutral" variant="subtle">groupe industriel</UBadge>
      <UBadge color="primary" variant="soft">score {{ fiche.score }}</UBadge>
      <span v-if="fiche.distance_km !== null && fiche.distance_km !== undefined" class="text-muted">
        à {{ fiche.distance_km.toLocaleString('fr-FR') }} km de {{ fiche.reference?.libelle }}
      </span>
    </div>

    <section>
      <h3 class="font-semibold mb-2">Entreprise</h3>
      <dl class="grid grid-cols-[11rem_1fr] gap-x-3 gap-y-1">
        <dt class="text-muted">SIREN</dt><dd>{{ fiche.siren }} <ULink :href="lienAnnuaire" target="_blank" class="text-primary text-xs ml-1">Annuaire des entreprises</ULink></dd>
        <dt v-if="fiche.nom_commercial" class="text-muted">Nom commercial</dt><dd v-if="fiche.nom_commercial">{{ fiche.nom_commercial }}</dd>
        <dt class="text-muted">Forme juridique</dt><dd>{{ fiche.nature_libelle ?? fiche.nature_juridique ?? '—' }}</dd>
        <dt class="text-muted">Effectif salarié</dt><dd>{{ fiche.tranche_libelle ?? '—' }}<span v-if="fiche.annee_tranche_effectif" class="text-muted"> ({{ fiche.annee_tranche_effectif }})</span></dd>
        <dt class="text-muted">Catégorie</dt><dd>{{ fiche.categorie_entreprise ?? '—' }}<span v-if="fiche.annee_categorie_entreprise" class="text-muted"> ({{ fiche.annee_categorie_entreprise }})</span></dd>
        <dt class="text-muted">Création</dt><dd>{{ dateFr(fiche.date_creation) }} · {{ ancienneteFr(fiche.anciennete_ans) }}</dd>
        <dt class="text-muted">Activité (NAF)</dt><dd>{{ fiche.naf ?? '—' }}<span v-if="fiche.naf25" class="text-muted"> · NAF 2025 {{ fiche.naf25 }}</span></dd>
        <dt class="text-muted">Convention collective</dt><dd>{{ fiche.idcc.length ? fiche.idcc.join(', ') : 'aucune déclarée' }}</dd>
        <dt class="text-muted">Établissements ouverts</dt>
        <dd>{{ fiche.nb_etablissements_ouverts ?? '—' }} sur {{ fiche.nb_etablissements ?? '—' }}<span v-if="!fiche.etablissements_complets" class="text-warning"> (liste incomplète)</span></dd>
        <dt class="text-muted">Holding</dt><dd>{{ fiche.a_holding ? `oui${fiche.siren_holding ? ` (SIREN ${fiche.siren_holding})` : ''}` : 'non' }}</dd>
        <dt class="text-muted">Derniers comptes</dt>
        <dd v-if="fiche.ca_annee">{{ fiche.ca_annee }} : CA {{ montant(fiche.ca_dernier) }}, résultat {{ montant(fiche.resultat_net_dernier) }}</dd>
        <dd v-else>non publiés</dd>
        <dt class="text-muted">Autres</dt>
        <dd>{{ [fiche.est_entrepreneur_individuel && 'entrepreneur individuel', fiche.est_ess && 'ESS', fiche.est_organisme_formation && 'organisme de formation', fiche.est_qualiopi && 'Qualiopi'].filter(Boolean).join(', ') || '—' }}</dd>
        <dt class="text-muted">Trouvé par</dt><dd>{{ fiche.trouve_par.map(t => t === 'idcc' ? 'IDCC 0993' : 'NAF 32.50A').join(' et ') }}</dd>
      </dl>
    </section>

    <section>
      <h3 class="font-semibold mb-2">Pourquoi ce score ({{ fiche.score }})</h3>
      <ul class="space-y-1">
        <li v-for="c in fiche.score_detail" :key="c.critere" class="flex justify-between gap-3">
          <span>{{ c.libelle }}</span><span class="tabular-nums text-muted">+{{ c.points }}</span>
        </li>
        <li v-if="!fiche.score_detail.length" class="text-muted">Aucun critère rempli.</li>
      </ul>
      <p class="text-xs text-dimmed mt-1">Poids : hypothèses à ajuster après les premiers entretiens.</p>
    </section>

    <section>
      <h3 class="font-semibold mb-2">Établissements ouverts ({{ fiche.etablissements.length }})</h3>
      <ul class="space-y-2">
        <li v-for="e in fiche.etablissements" :key="e.siret" class="rounded-md bg-elevated p-2">
          <div class="flex justify-between gap-2">
            <span>{{ e.adresse ?? `${e.code_postal} ${e.commune}` }}</span>
            <span v-if="e.distance_km !== null && e.distance_km !== undefined" class="tabular-nums text-muted shrink-0">{{ e.distance_km.toLocaleString('fr-FR') }} km</span>
          </div>
          <p class="text-xs text-muted">
            SIRET {{ e.siret }}<template v-if="e.est_siege"> · siège</template>
            <template v-if="e.tranche_effectif"> · effectif {{ referentiels?.labos.tranches.find(t => t.valeur === e.tranche_effectif)?.libelle ?? e.tranche_effectif }}</template>
            <template v-if="e.date_debut_activite"> · activité depuis le {{ dateFr(e.date_debut_activite) }}</template>
            <template v-if="e.geocode_niveau && e.geocode_niveau !== 'sirene'"> · placé au centre de la {{ e.geocode_niveau === 'commune' ? 'commune' : 'zone du code postal' }}</template>
          </p>
        </li>
      </ul>
    </section>

    <section>
      <h3 class="font-semibold mb-2">Signaux saisis à la main</h3>
      <ul v-if="fiche.signaux_saisis.length" class="space-y-1">
        <li v-for="s in fiche.signaux_saisis" :key="s.id">
          <UBadge variant="subtle" color="neutral">{{ typeSignal(s.type) }}</UBadge>
          {{ s.valeur }} <span class="text-xs text-muted">· {{ dateFr(s.date) }}</span>
          <ULink v-if="s.url_source" :href="s.url_source" target="_blank" class="text-primary text-xs ml-1">source</ULink>
        </li>
      </ul>
      <p v-else class="text-muted">Aucun signal saisi.</p>
    </section>

    <section v-if="fiche.changements.length">
      <h3 class="font-semibold mb-2">Changements entre imports</h3>
      <ul class="space-y-1">
        <li v-for="(c, i) in fiche.changements" :key="i">
          {{ dateFr(c.date) }} · {{ CHANGEMENTS[c.type] ?? c.type }}<template v-if="c.type !== 'nouveau' && (c.avant || c.apres)"> : {{ c.avant ?? '—' }} → {{ c.apres ?? '—' }}</template>
        </li>
      </ul>
    </section>

    <slot name="actions" :fiche="fiche" />

    <p class="text-xs text-muted">Source : {{ fiche.source.libelle }}, données du {{ dateFr(fiche.source.date) }}. La personne à contacter se trouve à la main.</p>
  </div>
</template>

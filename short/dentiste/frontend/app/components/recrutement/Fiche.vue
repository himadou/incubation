<script setup lang="ts">
// Fiche d'un labo (panneau coulissant) : données Sirene avec source et date, établissements (distance au point
// de référence), détail du score, signaux saisis, historique des imports. Aucun nom de dirigeant (l'API n'en a pas).
import type { FicheLabo, RechercheLabos } from '~/types'

const props = defineProps<{ siren: string, reference: Pick<RechercheLabos, 'ref_structure' | 'ref_code_postal' | 'ref_commune' | 'ref_lat' | 'ref_lon' | 'rayon_km' | 'periode_jours'> }>()
// « change » : la liste doit se recharger (statut, score qui dépend des signaux)
const emit = defineEmits<{ change: [] }>()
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
// --- recrutement --------------------------------------------------------------------------------------
const motif = ref('')
const recrutement = ref(false)
watch(fiche, (x) => {
  if (!x) return
  const ou = x.reference ? `à ${x.distance_km?.toLocaleString('fr-FR')} km de ${x.reference.libelle}` : `${x.commune ?? ''}`
  motif.value = `Recrutement : ${ou} ; score ${x.score}`
})
async function recruter() {
  if (!fiche.value) return
  recrutement.value = true
  const r = await appel(api.POST('/v1/labos/{siren}/recruter', {
    params: { path: { siren: props.siren } },
    body: { motif: motif.value, siret: fiche.value.siret_proche, distance_km: fiche.value.distance_km, ref_structure: props.reference.ref_structure }
  }))
  recrutement.value = false
  if (!r) return
  notifier({ title: r.cree ? 'Ajouté aux prospects' : 'Déjà dans les prospects (rien de modifié)', color: r.cree ? 'success' : 'info' })
  await charger()
  emit('change')
}

// --- signaux saisis à la main -----------------------------------------------------------------------------
const saisieSignal = ref(false)
const ouvrirSaisie = () => { saisieSignal.value = true }
const fermerSaisie = () => { saisieSignal.value = false }
async function signalEnregistre() {
  saisieSignal.value = false
  await charger()
  emit('change')
}
async function supprimerSignal(id: number) {
  if (!confirm('Supprimer ce signal (saisie erronée) ?')) return
  await appel(api.DELETE('/v1/labos/signaux/{id_}', { params: { path: { id_: id } } }), 'Signal supprimé')
  await charger()
  emit('change')
}
const statutLibelle = (v: string) => referentiels.value?.labos.statuts.find(x => x.valeur === v)?.libelle ?? v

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
      <UBadge :color="STATUT_COULEUR[fiche.statut_recrutement]" variant="subtle">{{ statutLibelle(fiche.statut_recrutement) }}</UBadge>
      <span v-if="fiche.distance_km !== null && fiche.distance_km !== undefined" class="text-muted">
        à {{ fiche.distance_km.toLocaleString('fr-FR') }} km de {{ fiche.reference?.libelle }}
      </span>
    </div>

    <section class="rounded-md border border-default p-3 space-y-2">
      <template v-if="fiche.statut_recrutement === 'nouveau'">
        <UFormField label="Motif (gardé dans le prospect)">
          <UTextarea v-model="motif" :rows="2" autoresize class="w-full" />
        </UFormField>
        <UButton icon="i-lucide-user-plus" label="Recruter (ajouter aux prospects)" :loading="recrutement" @click="recruter" />
        <p class="text-xs text-muted">Crée un prospect « labo » sans nom de contact : la personne se trouve à la main. Rien n'est envoyé.</p>
      </template>
      <template v-else>
        <p>{{ statutLibelle(fiche.statut_recrutement) }}.</p>
        <UButton size="sm" variant="outline" icon="i-lucide-users" label="Voir dans Prospects" :to="{ path: '/prospects', query: { id: fiche.prospect_id ?? undefined } }" />
      </template>
    </section>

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
      <div class="flex items-center justify-between mb-2">
        <h3 class="font-semibold">Signaux saisis à la main</h3>
        <UButton v-if="!saisieSignal" size="xs" variant="outline" icon="i-lucide-plus" label="Ajouter" @click="ouvrirSaisie" />
      </div>
      <RecrutementSignal v-if="saisieSignal" :siren="siren" class="mb-3" @enregistre="signalEnregistre" @annuler="fermerSaisie" />
      <ul v-if="fiche.signaux_saisis.length" class="space-y-1">
        <li v-for="s in fiche.signaux_saisis" :key="s.id" class="flex items-start justify-between gap-2">
          <span>
            <UBadge variant="subtle" color="neutral">{{ typeSignal(s.type) }}</UBadge>
            {{ s.valeur }} <span class="text-xs text-muted">· {{ dateFr(s.date) }} ·</span>
            <ULink v-if="s.url_source.startsWith('http')" :href="s.url_source" target="_blank" class="text-primary text-xs">source</ULink>
            <span v-else class="text-xs text-muted">{{ s.url_source }}</span>
            <span v-if="s.note" class="text-xs text-muted block">{{ s.note }}</span>
          </span>
          <UButton size="xs" color="neutral" variant="ghost" icon="i-lucide-trash-2" aria-label="Supprimer le signal" @click="supprimerSignal(s.id)" />
        </li>
      </ul>
      <p v-else-if="!saisieSignal" class="text-muted">Aucun signal saisi.</p>
    </section>

    <section>
      <h3 class="font-semibold mb-2">Zone active</h3>
      <template v-if="fiche.zone_active.disponible">
        <p>
          <span class="font-medium tabular-nums">{{ fiche.nb_evenements_proches }}</span>
          cabinet{{ fiche.nb_evenements_proches === 1 ? '' : 's' }} nouveau{{ fiche.nb_evenements_proches === 1 ? '' : 'x' }}, déménagé{{ fiche.nb_evenements_proches === 1 ? '' : 's' }} ou repris
          à moins de {{ fiche.zone_active.rayon_km }} km d'un établissement,
          du {{ dateFr(fiche.zone_active.couvert_du && fiche.zone_active.du && fiche.zone_active.couvert_du > fiche.zone_active.du ? fiche.zone_active.couvert_du : fiche.zone_active.du) }}
          au {{ dateFr(fiche.zone_active.couvert_au ?? fiche.zone_active.au) }}.
        </p>
        <div v-if="fiche.nb_evenements_proches" class="flex flex-wrap gap-1.5 mt-2">
          <UBadge v-for="t in fiche.zone_active.par_type.filter(x => x.nombre)" :key="t.valeur" variant="subtle" color="neutral">{{ t.libelle }} : {{ t.nombre }}</UBadge>
        </div>
        <p v-if="fiche.zone_active.communes.length" class="text-xs text-muted mt-2">
          {{ fiche.zone_active.communes.slice(0, 12).map(c => `${c.commune} (${c.nombre})`).join(', ') }}<template v-if="fiche.zone_active.communes.length > 12">…</template>
        </p>
        <p class="text-xs text-dimmed mt-1">Source : historique des extractions RPPS ; cabinets placés au centre de leur commune.</p>
      </template>
      <p v-else class="text-muted">Aucun historique RPPS publié.</p>
    </section>

    <section v-if="fiche.annonces_bodacc?.length">
      <h3 class="font-semibold mb-2">Annonces BODACC</h3>
      <ul class="space-y-1">
        <li v-for="a in fiche.annonces_bodacc.slice(0, 20)" :key="a.id">
          Annonce BODACC publiée le {{ dateFr(a.date) }}<span v-if="a.famille" class="text-muted"> · {{ a.famille }}</span>
          <ULink v-if="a.lien" :href="a.lien" target="_blank" class="text-primary text-xs ml-1">voir l'annonce</ULink>
        </li>
      </ul>
      <p class="text-xs text-dimmed mt-1">Source : BODACC (DILA), annonces des 24 derniers mois, jamais le texte de l'annonce.</p>
    </section>

    <section v-if="fiche.changements.length">
      <h3 class="font-semibold mb-2">Changements entre imports</h3>
      <ul class="space-y-1">
        <li v-for="(c, i) in fiche.changements" :key="i">
          {{ dateFr(c.date) }} · {{ CHANGEMENTS[c.type] ?? c.type }}<template v-if="c.type !== 'nouveau' && (c.avant || c.apres)"> : {{ c.avant ?? '—' }} → {{ c.apres ?? '—' }}</template>
        </li>
      </ul>
    </section>

    <p class="text-xs text-muted">Source : {{ fiche.source.libelle }}, données du {{ dateFr(fiche.source.date) }}. La personne à contacter se trouve à la main.</p>
  </div>
</template>

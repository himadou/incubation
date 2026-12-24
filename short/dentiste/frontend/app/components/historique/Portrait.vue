<script setup lang="ts">
// Portrait chiffré de la zone d'un labo (GET /v1/portrait, v5.3 R2) : structures, signaux de l'année par mois,
// couverture téléphonique en sites distincts, couverture du registre ; comptes seulement, aucune case de 1 ou 2.
// Mêmes chiffres que le premier courriel et les textes LinkedIn, copiables ici.
import type { ZoneLabo } from '~/components/historique/Zone.vue'
import type { components } from '~/types/api'

const props = defineProps<{ zone: ZoneLabo }>()
const api = useApi()
const r = ref<components['schemas']['PortraitLabo']>()
// message de test (GET /v1/message-test) : 5 changements à juger, à envoyer après un « oui » avec le classeur Terrain
const test = ref<components['schemas']['MessageTest']>()
const lienExcel = computed(() => `${useApiBase()}/v1/signaux/export?${new URLSearchParams({ profil: 'Terrain', commune: props.zone.code_commune, rayon_km: String(props.zone.rayon_km) })}`)
const chargement = ref(false)
const texteVisible = ref(false)
const p = computed(() => r.value?.portrait)
const degradees = computed(() => p.value?.couverture.regions_zone.filter(x => x.degradee).map(x => x.nom) ?? [])
// textes à copier, dans l'ordre d'envoi : résumé de la zone, puis message de test
const etapes = computed(() => [
  { titre: '1. Résumé de la zone (premier message)', textes: textesResume.value },
  { titre: '2. Message de test (après un « oui »), avec le fichier Excel joint', textes: textesTest.value }
])
const textesTest = computed(() => {
  const t = test.value
  if (!t?.courriel) return []
  return [
    { titre: 'Objet du test', texte: t.courriel.objet },
    { titre: 'Courriel de test', texte: t.courriel.corps },
    { titre: 'LinkedIn : message de test', texte: t.linkedin ?? '' }
  ]
})
const textesResume = computed(() => {
  const v = r.value
  if (!v?.courriel) return []
  return [
    { titre: 'Objet du courriel', texte: v.courriel.objet },
    { titre: 'Courriel', texte: v.courriel.corps },
    ...(v.linkedin
      ? [
          { titre: `LinkedIn : note d'invitation (${v.linkedin.invitation.length} caractères)`, texte: v.linkedin.invitation },
          { titre: 'LinkedIn : message après acceptation', texte: v.linkedin.message },
          { titre: 'LinkedIn : relance unique', texte: v.linkedin.relance }
        ]
      : [])
  ]
})

// rapport de zone mensuel (R5) en aperçu : tâche du worker, puis liens vers le PDF et le classeur
type Tache = components['schemas']['Tache']
const rapport = ref<Tache>()
const fichiersRapport = computed(() => {
  const x = rapport.value?.statut === 'termine' ? rapport.value.resultat as { pdf?: string, xlsx?: string, mois?: string } | null : null
  return x?.pdf ? x : undefined
})
async function produireRapport() {
  const { code_commune, rayon_km } = props.zone
  if (!code_commune) return
  const t = await appel(api.POST('/v1/rapport-zone', { body: { commune: code_commune, rayon_km } }))
  if (!t) return
  rapport.value = t
  const fin = await suivreTache(t.id, x => (rapport.value = x))
  if (fin?.statut === 'termine') notifier({ title: 'Rapport de zone prêt', color: 'success' })
  else if (fin?.statut === 'echec') notifier({ title: 'Rapport de zone : échec', description: fin.erreur ?? '', color: 'error' })
}

let minuteur: ReturnType<typeof setTimeout> | undefined
async function charger() {
  const { code_commune, rayon_km, code_postal } = props.zone
  test.value = undefined
  if (!code_commune) {
    r.value = undefined
    return
  }
  chargement.value = true
  try {
    const query = { code_commune, rayon_km, code_postal: code_postal || undefined }
    r.value = await appel(api.GET('/v1/portrait', { params: { query } }))
    const t = await appel(api.GET('/v1/message-test', { params: { query } }))
    // la zone a pu changer pendant le calcul : ne jamais montrer les cabinets d'une autre zone
    if (props.zone.code_commune === code_commune && props.zone.rayon_km === rayon_km) test.value = t
  } finally {
    chargement.value = false
  }
}
// le curseur du rayon change vite : une seule requête quand il s'arrête
watch(() => [props.zone.code_commune, props.zone.rayon_km, props.zone.code_postal], () => {
  rapport.value = undefined
  clearTimeout(minuteur)
  minuteur = setTimeout(charger, 300)
})
onMounted(charger)
onBeforeUnmount(() => clearTimeout(minuteur))
</script>

<template>
  <UCard v-if="zone.code_commune" class="shrink-0 mb-4" :ui="{ body: 'p-4 sm:p-4' }">
    <div v-if="r && p" class="space-y-3">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p class="text-sm text-muted">Portrait de la zone, du {{ dateFr(p.du) }} au {{ dateFr(p.au) }}</p>
          <p class="text-lg font-semibold">{{ p.total_structures.libelle }} structures · {{ p.zone }}</p>
        </div>
        <div class="flex flex-wrap gap-2">
          <UButton
            size="xs" variant="outline" icon="i-lucide-file-text" label="Rapport du mois"
            :loading="rapport?.statut === 'en_attente' || rapport?.statut === 'en_cours'"
            @click="produireRapport"
          />
          <template v-if="fichiersRapport">
            <UButton size="xs" variant="link" icon="i-lucide-download" :href="lienSortie(fichiersRapport.pdf!)" target="_blank" :label="`PDF ${fichiersRapport.mois}`" />
            <UButton v-if="fichiersRapport.xlsx" size="xs" variant="link" icon="i-lucide-download" :href="lienSortie(fichiersRapport.xlsx)" target="_blank" label="Classeur" />
          </template>
        </div>
        <div v-if="r.courriel" class="flex flex-wrap gap-2">
          <UButton
            size="xs" variant="ghost" color="neutral" :icon="texteVisible ? 'i-lucide-eye-off' : 'i-lucide-eye'"
            :label="texteVisible ? 'Masquer les messages' : 'Voir les messages'" @click="texteVisible = !texteVisible"
          />
          <UButton size="xs" variant="outline" icon="i-lucide-copy" label="Copier l'objet" @click="copier(r.courriel.objet, 'Objet')" />
          <UButton size="xs" icon="i-lucide-copy" label="Copier le courriel" @click="copier(r.courriel.corps, 'Courriel')" />
          <UButton
            v-if="r.linkedin" size="xs" variant="outline" icon="i-lucide-copy" label="Copier l'invitation LinkedIn"
            @click="copier(r.linkedin.invitation, 'Invitation LinkedIn')"
          />
        </div>
      </div>
      <ul class="flex flex-wrap gap-2">
        <li v-for="s in p.structures" :key="s.code">
          <UBadge color="neutral" variant="subtle" size="lg">{{ s.nom }} : {{ s.libelle }}</UBadge>
        </li>
        <li><UBadge color="neutral" variant="outline" size="lg">Avec un orthodontiste : {{ p.odf.libelle }}</UBadge></li>
      </ul>
      <div v-if="p.signaux.mois.length" class="overflow-x-auto">
        <table class="text-sm min-w-full">
          <thead>
            <tr class="text-muted">
              <th class="text-left font-normal pr-4">Signaux</th>
              <th v-for="c in p.signaux.categories" :key="c.code" class="text-right font-normal px-2">{{ c.nom }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="m in p.signaux.mois" :key="m.mois">
              <td class="pr-4">{{ m.nom }}</td>
              <td v-for="(x, k) in m.cases" :key="k" class="text-right px-2">{{ x.libelle }}</td>
            </tr>
            <tr class="font-semibold">
              <td class="pr-4">Total</td>
              <td v-for="c in p.signaux.categories" :key="c.code" class="text-right px-2">{{ c.libelle }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="text-sm text-muted">Aucun signal positif sur la période.</p>
      <p v-if="p.telephone" class="text-sm">
        <span class="text-muted">Joignables par téléphone :</span>
        {{ p.telephone.avec_telephone.libelle }} lieux d'exercice sur {{ p.telephone.sites.libelle }}
        <template v-if="p.telephone.pct !== null && p.telephone.pct !== undefined">({{ Math.round(p.telephone.pct) }} %)</template>,
        numéros fixes seulement
      </p>
      <p v-if="r.communes.length" class="text-sm">
        <span class="text-muted">Là où ça bouge le plus :</span>
        {{ r.communes.map(c => `${c.nom} (${c.nombre})`).join(', ') }}
      </p>
      <UAlert
        v-if="degradees.length" color="warning" variant="subtle" icon="i-lucide-triangle-alert"
        :title="`Couverture à surveiller : ${degradees.join(', ')}`"
        description="Peu de changements dans le registre par rapport au reste de la France, probablement un retard de saisie."
      />
      <UAlert
        v-if="r.faible" color="warning" variant="subtle" icon="i-lucide-triangle-alert"
        :title="`Accroche faible : moins de ${r.seuil_faible} changements`"
        description="Élargissez le rayon ou choisissez un autre labo avant d'écrire."
      />
      <p class="text-xs text-muted">
        Comptes seulement : une case de 1 ou 2 s'écrit « moins de {{ p.seuil }} », un total qui permettrait de la retrouver
        n'est pas publié. PDF : <code>uv run prospection portrait --commune {{ zone.code_commune }} --rayon {{ zone.rayon_km }}</code>.
        « Rapport du mois » : aperçu du rapport mensuel en comptes seulement (le worker doit tourner ; jusqu'à une minute).
      </p>
      <p v-if="texteVisible" class="text-xs text-muted">
        Prêts à envoyer à tout labo de la zone : il ne manque que le destinataire. Les distances partent du centre de la commune choisie.
      </p>
      <template v-if="texteVisible">
        <section v-for="(e, i) in etapes" :key="e.titre" class="space-y-2">
          <div class="flex flex-wrap items-center gap-2">
            <p class="font-medium text-sm">{{ e.titre }}</p>
            <UButton v-if="i === 1 && test?.courriel" size="xs" variant="outline" icon="i-lucide-download" :href="lienExcel" :label="`Fichier Excel Terrain (${test.nb_signaux} signaux)`" />
          </div>
          <template v-if="i === 1">
            <p v-if="!test" class="text-sm text-muted">Préparation du message de test…</p>
            <UAlert
              v-else-if="!test.courriel" color="warning" variant="subtle" icon="i-lucide-triangle-alert"
              :title="`Moins de ${test.min_lignes} changements à juger dans cette zone`" description="Élargissez le rayon ou choisissez une autre zone."
            />
            <p v-else class="text-xs text-muted">
              À vérifier avant l'envoi (pour vous seul, la fiabilité n'est pas dans le message) :
              {{ test.lignes.map(l => `${l.lettre} ${l.fiabilite}`).join(' · ') }}
            </p>
          </template>
          <div class="grid gap-3 lg:grid-cols-2">
            <div v-for="t in e.textes" :key="t.titre" class="bg-elevated rounded p-3">
              <div class="flex items-center justify-between gap-2 mb-1">
                <p class="text-xs font-medium">{{ t.titre }}</p>
                <UButton size="xs" variant="ghost" icon="i-lucide-copy" :aria-label="`Copier : ${t.titre}`" @click="copier(t.texte, t.titre)" />
              </div>
              <pre class="text-xs whitespace-pre-wrap font-sans">{{ t.texte }}</pre>
            </div>
          </div>
        </section>
      </template>
    </div>
    <p v-else class="text-sm text-muted">{{ chargement ? 'Calcul du portrait de la zone (la première fois : jusqu\'à une minute)…' : 'Portrait indisponible.' }}</p>
  </UCard>
</template>

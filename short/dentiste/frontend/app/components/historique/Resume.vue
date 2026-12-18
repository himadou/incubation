<script setup lang="ts">
// Synthèse de la zone d'un labo (GET /v1/mouvements/resume) : ce qui bouge et où, sur toute la période suivie, pour
// éveiller la curiosité. Ni fiabilité ni téléphone ; mêmes chiffres que le premier courriel et les textes LinkedIn,
// copiables ici.
import type { ZoneLabo } from '~/components/historique/Zone.vue'
import type { components } from '~/types/api'

const props = defineProps<{ zone: ZoneLabo }>()
const api = useApi()
const resume = ref<components['schemas']['ResumeZone']>()
const chargement = ref(false)
const texteVisible = ref(false)
// textes à copier : le courriel, puis LinkedIn (invitation, message après acceptation, relance)
const textes = computed(() => {
  const r = resume.value
  if (!r?.courriel) return []
  return [
    { titre: 'Objet du courriel', texte: r.courriel.objet },
    { titre: 'Courriel', texte: r.courriel.corps },
    ...(r.linkedin
      ? [
          { titre: `LinkedIn : note d'invitation (${r.linkedin.invitation.length} caractères)`, texte: r.linkedin.invitation },
          { titre: 'LinkedIn : message après acceptation', texte: r.linkedin.message },
          { titre: 'LinkedIn : relance unique', texte: r.linkedin.relance }
        ]
      : [])
  ]
})

let minuteur: ReturnType<typeof setTimeout> | undefined
async function charger() {
  const { code_commune, rayon_km, code_postal } = props.zone
  if (!code_commune) {
    resume.value = undefined
    return
  }
  chargement.value = true
  try {
    resume.value = await appel(api.GET('/v1/mouvements/resume', { params: { query: { code_commune, rayon_km, code_postal: code_postal || undefined } } }))
  } finally {
    chargement.value = false
  }
}
// le curseur du rayon change vite : une seule requête quand il s'arrête
watch(() => [props.zone.code_commune, props.zone.rayon_km, props.zone.code_postal], () => {
  clearTimeout(minuteur)
  minuteur = setTimeout(charger, 300)
})
onMounted(charger)
onBeforeUnmount(() => clearTimeout(minuteur))
</script>

<template>
  <UCard v-if="zone.code_commune" class="shrink-0 mb-4" :ui="{ body: 'p-4 sm:p-4' }">
    <div v-if="resume" class="space-y-3">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p class="text-sm text-muted">Résumé de la zone, du {{ dateFr(resume.du) }} au {{ dateFr(resume.au) }}</p>
          <p class="text-lg font-semibold">
            {{ resume.total.toLocaleString('fr-FR') }} changement{{ resume.total > 1 ? 's' : '' }} {{ resume.zone }}
          </p>
        </div>
        <div v-if="resume.courriel" class="flex flex-wrap gap-2">
          <UButton
            size="xs" variant="ghost" color="neutral" :icon="texteVisible ? 'i-lucide-eye-off' : 'i-lucide-eye'"
            :label="texteVisible ? 'Masquer les messages' : 'Voir les messages'" @click="texteVisible = !texteVisible"
          />
          <UButton
            size="xs" variant="outline" icon="i-lucide-copy" label="Copier l'objet"
            @click="copier(resume.courriel.objet, 'Objet')"
          />
          <UButton size="xs" icon="i-lucide-copy" label="Copier le courriel" @click="copier(resume.courriel.corps, 'Courriel')" />
          <UButton
            v-if="resume.linkedin" size="xs" variant="outline" icon="i-lucide-copy" label="Copier l'invitation LinkedIn"
            @click="copier(resume.linkedin.invitation, 'Invitation LinkedIn')"
          />
        </div>
      </div>
      <ul v-if="resume.par_categorie.length" class="flex flex-wrap gap-2">
        <li v-for="c in resume.par_categorie" :key="c.categorie">
          <UBadge color="neutral" variant="subtle" size="lg">{{ c.nombre }} {{ c.libelle }}</UBadge>
        </li>
      </ul>
      <p v-if="resume.communes.length" class="text-sm">
        <span class="text-muted">Là où ça bouge le plus :</span>
        {{ resume.communes.map(c => `${c.nom} (${c.nombre})`).join(', ') }}
      </p>
      <UAlert
        v-if="resume.faible" color="warning" variant="subtle" icon="i-lucide-triangle-alert"
        :title="`Accroche faible : moins de ${resume.seuil_faible} changements`"
        description="Élargissez le rayon ou choisissez un autre labo avant d'écrire."
      />
      <p v-if="texteVisible" class="text-xs text-muted">
        Avant d'envoyer, remplacez les repères entre accolades. Les distances sont mesurées entre centres de communes, pas
        depuis l'adresse du labo : vérifiez « à moins de … km » dans une grande ville.
      </p>
      <div v-if="texteVisible" class="grid gap-3 lg:grid-cols-2">
        <div v-for="t in textes" :key="t.titre" class="bg-elevated rounded p-3">
          <div class="flex items-center justify-between gap-2 mb-1">
            <p class="text-xs font-medium">{{ t.titre }}</p>
            <UButton size="xs" variant="ghost" icon="i-lucide-copy" :aria-label="`Copier : ${t.titre}`" @click="copier(t.texte, t.titre)" />
          </div>
          <pre class="text-xs whitespace-pre-wrap font-sans">{{ t.texte }}</pre>
        </div>
      </div>
    </div>
    <p v-else class="text-sm text-muted">{{ chargement ? 'Calcul du résumé de la zone…' : 'Résumé indisponible.' }}</p>
  </UCard>
</template>

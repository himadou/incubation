<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { MessagesProspect, Prospect, ProspectEntree, Tache } from '~/types'

const api = useApi()
const router = useRouter()
const route = useRoute()
const prospects = ref<Prospect[]>([])
const chargement = ref(true)
const recherche = ref('')
const segment = ref<string>('tous')

async function charger() {
  chargement.value = true
  prospects.value = (await appel(api.GET('/v1/prospects'))) ?? []
  chargement.value = false
  // ?id= (lien depuis Recrutement) : la liste est filtrée sur ce prospect
  const cible = prospects.value.find(p => String(p.id) === route.query.id)
  if (cible && !recherche.value) recherche.value = cible.entreprise || cible.nom
}
onMounted(charger)

const SEGMENTS = ['labo', 'agent', 'freelance', 'prestataire RDV', 'agence'] as const
const filtres = computed(() => {
  const q = recherche.value.toLowerCase()
  return prospects.value.filter(p => (segment.value === 'tous' || p.segment === segment.value)
    && (!q || `${p.prenom} ${p.nom} ${p.entreprise} ${p.commune} ${p.code_postal} ${p.zone}`.toLowerCase().includes(q)))
})

const colonnes: TableColumn<Prospect>[] = [
  { accessorKey: 'segment', header: 'Segment' },
  { id: 'nom', header: 'Contact' },
  { accessorKey: 'entreprise', header: 'Entreprise' },
  { id: 'zone', header: 'Zone' },
  { accessorKey: 'source', header: 'Source' },
  { id: 'actions', header: '' }
]

const zoneProspect = (p: Prospect) => p.zone || (p.code_postal ? `${p.code_postal} (${p.rayon_km ?? 40} km)` : '—')

// --- ajout / modification ---------------------------------------------------------------------------
const VIDE: ProspectEntree = {
  segment: 'labo', prenom: '', nom: '', entreprise: '', code_postal: '', commune: '', zone: '', rayon_km: null,
  profil_linkedin: '', courriel: '', telephone: '', siret: '', source: 'liste tenue à la main', opposition: false, notes: ''
}
const edition = ref(false)
const editionId = ref<number | null>(null)
const form = ref<ProspectEntree>({ ...VIDE })
function nouveau() {
  editionId.value = null
  form.value = { ...VIDE }
  edition.value = true
}
function modifier(p: Prospect) {
  editionId.value = p.id
  form.value = { ...VIDE, ...p, opposition: !!p.opposition, segment: p.segment as ProspectEntree['segment'] }
  edition.value = true
}
async function enregistrer() {
  const body = { ...form.value, rayon_km: form.value.rayon_km || null }
  const r = editionId.value === null
    ? await appel(api.POST('/v1/prospects', { body }), 'Prospect ajouté')
    : await appel(api.PATCH('/v1/prospects/{id_}', { params: { path: { id_: editionId.value } }, body }), 'Prospect mis à jour')
  if (r) {
    edition.value = false
    await charger()
  }
}

// --- messages LinkedIn ----------------------------------------------------------------------------------
const messages = ref<MessagesProspect>()
const messagesPour = ref<Prospect>()
const messagesOuvert = ref(false)
const messagesChargement = ref(false)
async function voirMessages(p: Prospect) {
  messagesPour.value = p
  messages.value = undefined
  messagesOuvert.value = true
  messagesChargement.value = true
  messages.value = await appel(api.POST('/v1/prospects/{id_}/messages', { params: { path: { id_: p.id } } }))
  messagesChargement.value = false
}

// --- extrait sur demande ------------------------------------------------------------------------------
const extraitPour = ref<Prospect>()
const extraitOuvert = ref(false)
const confirme = ref(false)
// aperçu : vérifier l'extrait avant tout message ou réponse ; produit à part, marqué « NE PAS ENVOYER »
const apercu = ref(false)
const tache = ref<Tache>()
function demanderExtrait(p: Prospect, modeApercu = false) {
  extraitPour.value = p
  apercu.value = modeApercu
  confirme.value = false
  tache.value = undefined
  extraitOuvert.value = true
}
async function lancerExtrait() {
  const t = await appel(api.POST('/v1/prospects/{id_}/extrait', {
    params: { path: { id_: extraitPour.value!.id }, query: { apercu: apercu.value } }
  }))
  if (!t) return
  tache.value = t
  await suivreTache(t.id, x => (tache.value = x))
}
const fichiersExtrait = computed(() => ((tache.value?.resultat as { fichiers?: string[] } | undefined)?.fichiers ?? []))

async function conversation(p: Prospect) {
  const c = await appel(api.POST('/v1/conversations', { body: { prospect_id: p.id, champs: {} } }), 'Conversation créée')
  if (c) router.push({ path: '/conversations', query: { id: c.id } })
}

async function opposition(p: Prospect) {
  if (!confirm(`${p.prenom} ${p.nom} (${p.entreprise}) refuse d'être recontacté ? Le refus vaut pour tous les canaux.`)) return
  await appel(api.PATCH('/v1/prospects/{id_}', { params: { path: { id_: p.id } }, body: { opposition: true } }), 'Opposition enregistrée')
  await charger()
}

// Ses conversations et sa fiche client restent, détachées. Un prospect qui a refusé d'être recontacté est gardé
// (l'API refuse) : le refus doit rester connu, sinon une réimportation de la liste le rendrait contactable.
async function supprimer(p: Prospect) {
  const qui = [`${p.prenom} ${p.nom}`.trim(), p.entreprise].filter(Boolean).join(' – ')
  if (!confirm(`Supprimer le prospect ${qui} ? Ses conversations restent dans le suivi, sans lien vers lui.`)) return
  await appel(api.DELETE('/v1/prospects/{id_}', { params: { path: { id_: p.id } } }), 'Prospect supprimé')
  await charger()
}

// Recherche à la main sur LinkedIn (pas de moissonnage) : ouvre la recherche de personnes sur le nom de l'entreprise,
// ou le profil s'il est déjà connu.
function lienLinkedin(p: Prospect) {
  if (p.profil_linkedin) return p.profil_linkedin.startsWith('http') ? p.profil_linkedin : `https://${p.profil_linkedin}`
  const mots = p.entreprise || `${p.prenom} ${p.nom}`.trim()
  return `https://www.linkedin.com/search/results/people/?keywords=${encodeURIComponent(mots)}`
}

function actions(p: Prospect) {
  return [[
    {
      label: p.profil_linkedin ? 'Ouvrir le profil LinkedIn' : 'Chercher sur LinkedIn', icon: 'i-lucide-search',
      disabled: !!p.opposition || !(p.profil_linkedin || p.entreprise || p.nom),
      onSelect: () => window.open(lienLinkedin(p), '_blank', 'noopener')
    },
    { label: 'Messages LinkedIn', icon: 'i-lucide-linkedin', disabled: !!p.opposition, onSelect: () => voirMessages(p) },
    { label: 'Aperçu de l\'extrait (vérification, ne pas envoyer)', icon: 'i-lucide-eye', disabled: !!p.opposition, onSelect: () => demanderExtrait(p, true) },
    { label: 'Envoyer l\'extrait (a répondu « extrait »)', icon: 'i-lucide-file-down', disabled: !!p.opposition, onSelect: () => demanderExtrait(p) },
    { label: 'Nouvelle conversation', icon: 'i-lucide-message-square-plus', onSelect: () => conversation(p) },
    ...(p.siren ? [{ label: 'Fiche du labo (Recrutement)', icon: 'i-lucide-radar', onSelect: () => router.push({ path: '/recrutement', query: { labo: p.siren } }) }] : [])
  ], [
    { label: 'Modifier', icon: 'i-lucide-pencil', onSelect: () => modifier(p) },
    { label: 'Refuse d\'être recontacté', icon: 'i-lucide-ban', color: 'error' as const, disabled: !!p.opposition, onSelect: () => opposition(p) },
    {
      label: p.opposition ? 'Supprimer (gardé : a refusé d\'être recontacté)' : 'Supprimer', icon: 'i-lucide-trash-2',
      color: 'error' as const, disabled: !!p.opposition, onSelect: () => supprimer(p)
    }
  ]]
}
</script>

<template>
  <Panneau id="prospects" titre="Prospects">
    <template #actions>
      <UButton icon="i-lucide-plus" label="Ajouter" @click="nouveau" />
    </template>
    <div class="flex flex-wrap gap-2 mb-4">
      <UInput v-model="recherche" icon="i-lucide-search" placeholder="Rechercher…" class="w-72" />
      <USelect v-model="segment" :items="['tous', ...SEGMENTS]" class="w-48" />
      <span class="text-sm text-muted self-center">{{ filtres.length }} prospect(s)</span>
    </div>
    <UTable :data="filtres" :columns="colonnes" :loading="chargement">
      <template #segment-cell="{ row }">
        <UBadge variant="subtle" color="neutral">{{ row.original.segment }}</UBadge>
      </template>
      <template #nom-cell="{ row }">
        <span :class="row.original.prenom ? '' : 'text-warning'">{{ row.original.prenom || '[Prénom à trouver]' }}</span> {{ row.original.nom }}
        <UBadge v-if="row.original.opposition" color="error" variant="subtle" class="ml-1">opposition</UBadge>
      </template>
      <template #zone-cell="{ row }">{{ zoneProspect(row.original) }}</template>
      <template #source-cell="{ row }">
        <span class="text-xs text-muted">{{ row.original.source }}</span>
        <span v-if="row.original.motif_recrutement" class="text-xs block">{{ row.original.motif_recrutement }}</span>
        <span v-if="row.original.recrute_le" class="text-xs text-muted block">
          recruté le {{ dateFr(row.original.recrute_le) }}<template v-if="row.original.distance_km !== null && row.original.distance_km !== undefined"> · {{ row.original.distance_km.toLocaleString('fr-FR') }} km</template>
        </span>
      </template>
      <template #actions-cell="{ row }">
        <UDropdownMenu :items="actions(row.original)">
          <UButton icon="i-lucide-ellipsis-vertical" color="neutral" variant="ghost" />
        </UDropdownMenu>
      </template>
    </UTable>

    <USlideover v-model:open="edition" :title="editionId === null ? 'Nouveau prospect' : 'Modifier le prospect'">
      <template #body>
        <div class="space-y-3">
          <UFormField label="Segment">
            <USelect v-model="form.segment" :items="[...SEGMENTS]" class="w-full" />
          </UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Prénom"><UInput v-model="form.prenom" /></UFormField>
            <UFormField label="Nom"><UInput v-model="form.nom" /></UFormField>
          </div>
          <UFormField label="Entreprise"><UInput v-model="form.entreprise" class="w-full" /></UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Code postal"><UInput v-model="form.code_postal" maxlength="5" /></UFormField>
            <UFormField label="Commune"><UInput v-model="form.commune" /></UFormField>
          </div>
          <UFormField label="Zone" help="Départements « 21,71,89 » ou rayon « 21000:40 » ; vide : rayon autour du code postal">
            <UInput v-model="form.zone" class="w-full" />
          </UFormField>
          <UFormField label="Rayon (km), si la zone est vide"><UInputNumber v-model="form.rayon_km" :min="1" :max="200" placeholder="40" /></UFormField>
          <UFormField label="Profil LinkedIn"><UInput v-model="form.profil_linkedin" class="w-full" /></UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Courriel"><UInput v-model="form.courriel" type="email" /></UFormField>
            <UFormField label="Téléphone"><UInput v-model="form.telephone" /></UFormField>
          </div>
          <UFormField label="Source"><UInput v-model="form.source" class="w-full" /></UFormField>
          <UFormField label="Notes"><UTextarea v-model="form.notes" class="w-full" /></UFormField>
          <UCheckbox v-model="form.opposition" label="Refuse d'être recontacté" />
        </div>
      </template>
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton color="neutral" variant="ghost" label="Annuler" @click="edition = false" />
          <UButton label="Enregistrer" @click="enregistrer" />
        </div>
      </template>
    </USlideover>

    <UModal v-model:open="messagesOuvert" :title="`Messages LinkedIn – ${messagesPour?.entreprise || messagesPour?.prenom || ''}`" :ui="{ content: 'max-w-3xl' }">
      <template #body>
        <div v-if="messagesChargement" class="text-sm text-muted">Calcul des chiffres de la zone…</div>
        <div v-else-if="messages" class="space-y-4">
          <UAlert v-if="messages.remarque" color="warning" variant="subtle" :title="messages.remarque" />
          <p class="text-sm text-muted">
            {{ messages.zone }} · {{ messages.sites }} sites · {{ messages.apparus_depuis_archive }} apparus depuis le début de l'archive ·
            téléphone sur {{ messages.pct_sites_telephone }} des sites (préparation, ne pas annoncer en premier) · extraction du {{ dateFr(messages.extraction) }}
          </p>
          <div v-for="m in [
            { titre: `Invitation (${messages.nb_caracteres_invitation} caractères sur 300)`, texte: messages.invitation },
            { titre: 'Après acceptation', texte: messages.message },
            { titre: 'Relance (J+7, une seule)', texte: messages.relance }]" :key="m.titre"
          >
            <div class="flex items-center justify-between mb-1">
              <p class="font-medium text-sm">{{ m.titre }}</p>
              <UButton size="xs" variant="outline" icon="i-lucide-copy" label="Copier" @click="copier(m.texte ?? '', m.titre)" />
            </div>
            <pre class="whitespace-pre-wrap text-sm rounded-md bg-elevated p-3 font-sans">{{ m.texte }}</pre>
          </div>
          <p class="text-xs text-muted">À copier à la main dans LinkedIn : rien n'est envoyé automatiquement.</p>
        </div>
      </template>
    </UModal>

    <UModal v-model:open="extraitOuvert" :title="apercu ? 'Aperçu de l\'extrait (ne pas envoyer)' : 'Extrait de 20 lignes'">
      <template #body>
        <div class="space-y-3">
          <p class="text-sm">
            {{ extraitPour?.entreprise || extraitPour?.prenom }} – zone {{ extraitPour ? zoneProspect(extraitPour) : '' }}
          </p>
          <UAlert
            v-if="apercu" color="warning" variant="subtle" icon="i-lucide-eye"
            title="Pour vérifier le contenu seulement : ne pas envoyer."
            description="Fichiers à part (apercu-extrait), préfixés APERCU- et marqués « NE PAS ENVOYER ». Après sa réponse « extrait », utiliser « Envoyer l'extrait » : même contenu, sans cette mention."
          />
          <UCheckbox v-else v-model="confirme" label="Le prospect a répondu « extrait » : il a demandé l'extrait (jamais d'envoi à froid)." />
          <UButton
            icon="i-lucide-play" :label="apercu ? 'Préparer l\'aperçu' : 'Préparer l\'extrait'"
            :disabled="(!apercu && !confirme) || !!tache" @click="lancerExtrait"
          />
          <div v-if="tache" class="rounded-md bg-elevated p-3 text-sm">
            <p>{{ tache.statut }} · <span class="text-muted">{{ tache.progression }}</span></p>
            <p v-if="tache.erreur" class="text-error">{{ tache.erreur }}</p>
            <ULink v-for="f in fichiersExtrait" :key="f" :href="lienSortie(f)" target="_blank" class="block text-primary">{{ f.split('/').pop() }}</ULink>
          </div>
          <p class="text-xs text-muted">
            Quelques minutes la première fois (recherche des SIRET).<template v-if="!apercu"> Après l'envoi, noter « envoyer extrait » dans la conversation.</template>
          </p>
        </div>
      </template>
    </UModal>
  </Panneau>
</template>

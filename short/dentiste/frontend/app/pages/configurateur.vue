<script setup lang="ts">
// Configurateur de commande (remplace le formulaire Tally) : spécification de segment (v3 : profil du fichier client,
// plans/plan-export-terrain.md, lot 1 bis), aperçu et prix en direct, puis création de la commande pour un client.
import type { Apercu, Client, ProfilFichier } from '~/types'

const api = useApi()
const router = useRouter()
const { referentiels, zones, charger } = useReferentiels()

type TypeZone = 'departements' | 'region' | 'rayon' | 'national'
const typeZone = ref<TypeZone>('departements')
const departements = ref<string[]>(['21'])
const region = ref('27')
const codePostal = ref('21000')
const km = ref(40)
const avecPeriode = ref(false)
const du = ref('')
const au = ref('')
const typesStructure = ref<string[]>([])
const statuts = ref<string[]>([])
const tailleMin = ref<number | null>(null)
const avecTelephone = ref(false)
const avecEmail = ref(false)
const avecSiret = ref(false)
// v4.13 (D1) : le fichier reste le périmètre complet ; option : seulement les cabinets avec un changement
const seulementChangements = ref(false)
// la spécification garde la liste résolue du profil : une commande reste reproductible si le profil change ensuite
const profil = ref<ProfilFichier>()
const format = ref<'xlsx' | 'csv'>('xlsx')
const mode = ref<'ponctuel' | 'abonnement' | 'alerte'>('ponctuel')
const frequence = ref<'quotidienne' | 'hebdomadaire' | 'mensuelle'>('mensuelle')

const spec = computed(() => {
  const zone = typeZone.value === 'departements'
    ? { type: 'departements', codes: departements.value }
    : typeZone.value === 'region'
      ? { type: 'region', code: region.value }
      : typeZone.value === 'rayon'
        ? { type: 'rayon', code_postal: codePostal.value, km: km.value }
        : { type: 'national' }
  const filtres: Record<string, unknown> = {}
  if (typesStructure.value.length) filtres.types_structure = typesStructure.value
  if (statuts.value.length) filtres.statuts = statuts.value
  if (tailleMin.value) filtres.taille_min = tailleMin.value
  if (avecTelephone.value) filtres.avec_telephone = true
  if (avecEmail.value) filtres.avec_email = true
  if (avecSiret.value) filtres.avec_siret = true
  if (seulementChangements.value) filtres.seulement_changements = true
  return {
    version: 5,
    zone,
    ...(avecPeriode.value && du.value && au.value ? { periode: { type: 'apparus_entre', du: du.value, au: au.value } } : {}),
    filtres,
    ...(profil.value
      ? {
          profil: profil.value.nom,
          colonnes: profil.value.cabinets.map(c => c.code),
          libelles: Object.fromEntries(profil.value.cabinets.filter(c => c.libelle).map(c => [c.code, c.libelle])),
          commune_repli: profil.value.commune_repli,
          id_masque: profil.value.id_masque,
          telephone_lisible: profil.value.telephone_lisible,
          tri_priorite: profil.value.tri_priorite
        }
      : { colonnes: 'standard' }),
    format: format.value,
    mode: mode.value === 'ponctuel' ? { type: 'ponctuel' } : { type: mode.value, frequence: frequence.value }
  }
})

const apercu = ref<Apercu>()
const erreur = ref('')
const calcul = ref(false)
let numero = 0
async function rafraichir() {
  const n = ++numero
  calcul.value = true
  erreur.value = ''
  try {
    const { data, error } = await api.POST('/v1/apercu', { body: spec.value as never })
    if (n !== numero) return
    if (error) {
      erreur.value = messageErreur(error)
      apercu.value = undefined
    } else apercu.value = data
  } catch (exc) {
    if (n === numero) erreur.value = `API injoignable : ${exc}`
  } finally {
    if (n === numero) calcul.value = false
  }
}
let minuterie: ReturnType<typeof setTimeout> | undefined
watch(spec, () => {
  clearTimeout(minuterie)
  minuterie = setTimeout(rafraichir, 500)
}, { deep: true })

const clients = ref<Client[]>([])
onMounted(async () => {
  await charger()
  clients.value = (await appel(api.GET('/v1/clients'))) ?? []
  rafraichir()
})

const departementsItems = computed(() => (zones.value?.departements ?? []).map(d => ({ label: `${d.code} – ${d.nom}`, value: d.code })))
const regionsItems = computed(() => (zones.value?.regions ?? []).map(r => ({ label: r.nom, value: r.code })))
const typesItems = computed(() => (referentiels.value?.types_structure ?? []).map(t => ({ label: t.libelle, value: t.valeur })))
const statutsItems = computed(() => (referentiels.value?.statuts ?? []).map(t => ({ label: t.libelle, value: t.valeur })))

// --- commande --------------------------------------------------------------------------------------
const ENGAGEMENTS = [
  'J\'utiliserai le fichier pour présenter à des chirurgiens-dentistes une offre en rapport avec leur profession, pour mon propre compte. Je ne le revendrai pas et ne le diffuserai pas.',
  'J\'informerai chaque cabinet contacté de l\'origine de ses coordonnées et de son droit d\'opposition, et je respecterai immédiatement toute demande de ne plus être contacté.',
  'Je n\'offrirai aucun cadeau ni avantage aux dentistes au-delà des seuils du dispositif anti-cadeaux (arrêté du 07/08/2020).',
  'J\'ai lu la mention d\'information.'
]
const ouvert = ref(false)
const clientId = ref<number>()
const finalite = ref('Prospection de cabinets dentaires pour une offre en rapport avec la profession')
const prixImpose = ref<number | null>(null)
const coches = ref<string[]>([])
const manque = computed(() => [
  ...(clientId.value ? [] : ['choisir un client']),
  ...(coches.value.length === ENGAGEMENTS.length ? [] : ['cocher les 4 engagements']),
  ...(apercu.value ? [] : ['attendre l\'aperçu']),
  ...(apercu.value?.licence_requise && !prixImpose.value ? ['saisir le prix de la licence'] : [])
])
const peutCommander = computed(() => manque.value.length === 0)
async function commander() {
  const c = await appel(api.POST('/v1/commandes', {
    body: { client_id: clientId.value!, spec: spec.value, finalite: finalite.value, prix_ht: prixImpose.value ?? null }
  }), 'Commande créée')
  if (c) {
    ouvert.value = false
    router.push(`/commandes/${c.id}`)
  }
}
</script>

<template>
  <Panneau id="configurateur" titre="Configurateur de commande">
    <div class="grid gap-6 xl:grid-cols-[1fr_24rem]">
      <div class="space-y-6">
        <UCard>
          <template #header>
            <p class="font-medium">1. Zone</p>
          </template>
          <URadioGroup
            v-model="typeZone" orientation="horizontal" class="mb-4"
            :items="[{ label: 'Départements', value: 'departements' }, { label: 'Région', value: 'region' },
                     { label: 'Rayon autour d\'un code postal', value: 'rayon' }, { label: 'France entière (licence)', value: 'national' }]"
          />
          <UFormField v-if="typeZone === 'departements'" label="Départements">
            <USelectMenu v-model="departements" :items="departementsItems" value-key="value" multiple class="w-full" placeholder="Choisir…" />
          </UFormField>
          <UFormField v-else-if="typeZone === 'region'" label="Région">
            <USelect v-model="region" :items="regionsItems" class="w-72" />
          </UFormField>
          <div v-else-if="typeZone === 'rayon'" class="flex gap-4">
            <UFormField label="Code postal">
              <UInput v-model="codePostal" maxlength="5" class="w-28" />
            </UFormField>
            <UFormField label="Rayon (km)">
              <UInputNumber v-model="km" :min="1" :max="200" class="w-32" />
            </UFormField>
          </div>
          <p v-else class="text-sm text-muted">La France entière est vendue sous licence, sur devis : le prix est à saisir à la commande.</p>
        </UCard>

        <UCard>
          <template #header>
            <p class="font-medium">2. Période et filtres</p>
          </template>
          <div class="space-y-4">
            <div class="flex flex-wrap items-end gap-4">
              <UCheckbox v-model="avecPeriode" label="Seulement les cabinets apparus dans nos données entre deux dates" />
              <UCheckbox v-model="seulementChangements" label="Seulement les cabinets avec un changement (installation, reprise, nouveau lieu, équipe)" />
              <template v-if="avecPeriode">
                <UFormField label="Du"><UInput v-model="du" type="date" /></UFormField>
                <UFormField label="Au"><UInput v-model="au" type="date" /></UFormField>
              </template>
            </div>
            <p v-if="avecPeriode && apercu" class="text-xs text-muted">
              Archive disponible depuis le {{ dateFr(apercu.archive_depuis) }} : un cabinet présent dès la première extraction compte comme « stock », pas comme apparu.
            </p>
            <div class="grid gap-4 md:grid-cols-2">
              <UFormField label="Types de structure" help="Aucun coché : tous">
                <UCheckboxGroup v-model="typesStructure" :items="typesItems" />
              </UFormField>
              <UFormField label="Statut" help="Aucun coché : tous">
                <UCheckboxGroup v-model="statuts" :items="statutsItems" />
              </UFormField>
              <UFormField label="Taille minimale (praticiens)">
                <UInputNumber v-model="tailleMin" :min="1" placeholder="aucune" class="w-32" />
              </UFormField>
              <UFormField label="Seulement les cabinets avec">
                <div class="space-y-1">
                  <UCheckbox v-model="avecTelephone" label="téléphone" />
                  <UCheckbox v-model="avecEmail" label="e-mail" />
                  <UCheckbox v-model="avecSiret" label="SIRET" />
                </div>
              </UFormField>
            </div>
          </div>
        </UCard>

        <UCard>
          <template #header>
            <p class="font-medium">3. Colonnes, format et mode</p>
          </template>
          <div class="space-y-4">
            <ConfigurateurProfil v-model="profil" :avec-zone="typeZone === 'rayon'" />
            <div class="flex flex-wrap gap-8">
              <UFormField label="Format">
                <URadioGroup v-model="format" orientation="horizontal" :items="[{ label: 'Excel (XLSX)', value: 'xlsx' }, { label: 'CSV', value: 'csv' }]" />
              </UFormField>
              <UFormField label="Mode">
                <URadioGroup
                  v-model="mode" orientation="horizontal"
                  :items="[{ label: 'Achat ponctuel', value: 'ponctuel' }, { label: 'Abonnement', value: 'abonnement' }, { label: 'Alerte', value: 'alerte' }]"
                />
              </UFormField>
              <UFormField v-if="mode !== 'ponctuel'" label="Fréquence">
                <USelect v-model="frequence" :items="['quotidienne', 'hebdomadaire', 'mensuelle']" class="w-40" />
              </UFormField>
            </div>
            <p v-if="mode !== 'ponctuel'" class="text-xs text-muted">
              Abonnements et alertes ne sont pas encore planifiés (plan v5, L5) : les envois se font à la main.
            </p>
          </div>
        </UCard>
      </div>

      <div class="space-y-4 xl:sticky xl:top-0 self-start">
        <UCard>
          <template #header>
            <div class="flex items-center justify-between">
              <p class="font-medium">Aperçu</p>
              <UIcon v-if="calcul" name="i-lucide-loader-circle" class="animate-spin text-muted" />
            </div>
          </template>
          <UAlert v-if="erreur" color="error" variant="subtle" :title="erreur" />
          <div v-else-if="apercu" class="space-y-4">
            <div>
              <p class="text-sm text-muted">{{ apercu.zone }}</p>
              <p class="text-3xl font-semibold">{{ apercu.sites.toLocaleString('fr-FR') }} <span class="text-base font-normal">sites distincts</span></p>
              <p class="text-xs text-muted">{{ apercu.structures }} structures · {{ apercu.nouveaux }} nouveaux · extraction du {{ dateFr(apercu.extraction) }}</p>
              <p v-if="apercu.en_indice" class="text-xs text-muted">{{ apercu.en_indice }} cabinets individuels ou de groupe sans société : comptés seulement dans « Indices par commune ».</p>
            </div>
            <div class="rounded-md bg-elevated p-3">
              <template v-if="apercu.licence_requise">
                <p class="font-medium">Licence sur devis</p>
              </template>
              <template v-else>
                <p class="text-2xl font-semibold">{{ euros(apercu.prix.fichier_ht) }}</p>
                <p v-if="apercu.prix.mensuel_ht" class="text-sm">+ {{ euros(apercu.prix.mensuel_ht) }} par mois ({{ mode }} {{ frequence }})</p>
                <p class="text-xs text-muted mt-1">Palier {{ apercu.prix.palier }} · {{ apercu.prix.regle }}</p>
              </template>
            </div>
            <div>
              <p class="text-sm font-medium mb-1">Contacts (en sites distincts)</p>
              <div v-for="(c, champ) in apercu.contacts" :key="champ" class="mb-2">
                <div class="flex justify-between text-sm">
                  <span>{{ champ }}</span><span>{{ c.pct_sites.toLocaleString('fr-FR') }} % ({{ c.sites }})</span>
                </div>
                <UProgress :model-value="c.pct_sites" :max="100" size="sm" />
                <p class="text-xs text-muted">
                  <span v-for="s in c.par_source" :key="s.source" class="mr-2">{{ s.source }} {{ s.pct_sites.toLocaleString('fr-FR') }} %</span>
                </p>
              </div>
            </div>
            <p class="text-xs text-muted">
              Retirés : {{ apercu.retirees_opposition }} par opposition, {{ apercu.retirees_filtres }} par les filtres ·
              {{ apercu.colonnes.length }} colonnes · spécification v{{ apercu.version_spec }}
            </p>
            <UButton block icon="i-lucide-shopping-cart" label="Créer la commande" :disabled="!apercu.sites" @click="ouvert = true" />
          </div>
        </UCard>
        <UCard>
          <details>
            <summary class="text-sm text-muted cursor-pointer">Spécification (JSON)</summary>
            <pre class="text-xs mt-2 overflow-auto">{{ JSON.stringify(spec, null, 2) }}</pre>
          </details>
        </UCard>
      </div>
    </div>

    <UModal v-model:open="ouvert" title="Créer la commande" :ui="{ content: 'max-w-2xl' }">
      <template #body>
        <div class="space-y-4">
          <UFormField label="Client" required>
            <div class="flex gap-2">
              <USelect v-model="clientId" :items="clients.map(c => ({ label: c.nom, value: c.id }))" placeholder="Choisir un client" class="flex-1" />
              <UButton to="/clients" variant="ghost" icon="i-lucide-plus" label="Nouveau client" />
            </div>
          </UFormField>
          <UFormField label="Finalité déclarée par le client">
            <UInput v-model="finalite" class="w-full" />
          </UFormField>
          <UFormField v-if="apercu?.licence_requise" label="Prix de la licence (€ HT)" required>
            <UInputNumber v-model="prixImpose" :min="0" class="w-40" />
          </UFormField>
          <div class="space-y-2">
            <p class="text-sm font-medium">Engagements du client (tous obligatoires)</p>
            <UCheckboxGroup v-model="coches" :items="ENGAGEMENTS.map((e, i) => ({ label: e, value: String(i) }))" />
          </div>
          <p class="text-xs text-muted">
            Aucune garantie de résultat : nous fournissons des données et des modèles, nous n'appelons et n'écrivons à personne au nom du client.
            Les contacts sont fournis quand ils existent dans les sources officielles, avec leur source. Textes à faire valider par un avocat.
          </p>
        </div>
      </template>
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton color="neutral" variant="ghost" label="Annuler" @click="ouvert = false" />
          <span v-if="manque.length" class="text-xs text-muted self-center mr-auto">Reste à faire : {{ manque.join(', ') }}</span>
          <UButton label="Créer la commande" :disabled="!peutCommander" @click="commander" />
        </div>
      </template>
    </UModal>
  </Panneau>
</template>

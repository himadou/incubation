<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { Opposition, OppositionEntree } from '~/types'

const api = useApi()
const oppositions = ref<Opposition[]>([])
async function charger() {
  oppositions.value = (await appel(api.GET('/v1/oppositions'))) ?? []
}
onMounted(charger)

const TYPES = [
  { label: 'N° RPPS (praticien : toutes ses structures)', value: 'rpps' },
  { label: 'Identifiant de structure', value: 'id_structure' },
  { label: 'SIRET', value: 'siret' },
  { label: 'Téléphone (ce numéro seul est retiré)', value: 'telephone' }
]
const form = ref<OppositionEntree>({ type: 'rpps', valeur: '', source: '', notes: '' })
async function ajouter() {
  const o = await appel(api.POST('/v1/oppositions', { body: form.value }), 'Opposition enregistrée')
  if (o) {
    form.value = { type: form.value.type, valeur: '', source: '', notes: '' }
    await charger()
  }
}
// art. 19 (v5.3, R4.7) : clients qui ont reçu une ligne visée, d'après le journal des livraisons
type Destinataire = { destinataire: string, courriel?: string | null, livraisons: { fichier: string, livre_le: string, commande: string, export: string }[], lignes: string[] }
const propagation = ref<{ opposition: Opposition, destinataires: Destinataire[] } | null>(null)
async function voirPropagation(o: Opposition) {
  const r = await appel(api.GET('/v1/oppositions/{id_}/propagation', { params: { path: { id_: o.id } } }))
  if (r) propagation.value = { opposition: o, destinataires: r as Destinataire[] }
}
async function brouillons() {
  if (!propagation.value) return
  const r = await appel(api.POST('/v1/oppositions/{id_}/brouillons', { params: { path: { id_: propagation.value.opposition.id } } }),
    'Brouillons écrits : à relire et envoyer à la main')
  if (r) propagation.value = null
}

async function supprimer(o: Opposition) {
  if (!confirm(`Supprimer « ${o.valeur} » ? Seulement pour corriger une erreur de saisie : une opposition réelle ne se retire pas.`)) return
  await appel(api.DELETE('/v1/oppositions/{id_}', { params: { path: { id_: o.id } } }), 'Supprimée')
  await charger()
}

const colonnes: TableColumn<Opposition>[] = [
  { accessorKey: 'type', header: 'Type' },
  { accessorKey: 'valeur', header: 'Valeur (RPPS : pseudonyme)' },
  { accessorKey: 'source', header: 'Reçue par' },
  { accessorKey: 'recu_le', header: 'Le' },
  { accessorKey: 'notes', header: 'Notes' },
  { id: 'actions', header: '' }
]
</script>

<template>
  <Panneau id="oppositions" titre="Oppositions">
    <UCard class="mb-6">
      <p class="text-sm text-muted mb-3">
        Une opposition est retirée de tous les aperçus et de tous les fichiers produits ensuite, pour tous les clients.
        Un numéro RPPS est gardé sous son pseudonyme, jamais en clair : la colonne « Valeur » ne le montre plus.
      </p>
      <div class="flex flex-wrap items-end gap-3">
        <UFormField label="Type"><USelect v-model="form.type" :items="TYPES" class="w-80" /></UFormField>
        <UFormField label="Valeur" required><UInput v-model="form.valeur" /></UFormField>
        <UFormField label="Reçue par"><UInput v-model="form.source" placeholder="courriel, téléphone, client…" /></UFormField>
        <UFormField label="Notes"><UInput v-model="form.notes" /></UFormField>
        <UButton icon="i-lucide-plus" label="Enregistrer" :disabled="!form.valeur" @click="ajouter" />
      </div>
    </UCard>
    <UTable :data="oppositions" :columns="colonnes" empty="Aucune opposition saisie.">
      <template #valeur-cell="{ row }">
        <span :title="row.original.valeur">{{ row.original.type === 'rpps' ? `${row.original.valeur.slice(0, 12)}…` : row.original.valeur }}</span>
      </template>
      <template #recu_le-cell="{ row }">{{ dateFr(row.original.recu_le) }}</template>
      <template #actions-cell="{ row }">
        <div class="flex gap-1 justify-end">
          <UButton icon="i-lucide-send" size="sm" color="neutral" variant="ghost" label="Clients concernés" @click="voirPropagation(row.original)" />
          <UButton icon="i-lucide-trash-2" color="neutral" variant="ghost" aria-label="Supprimer" @click="supprimer(row.original)" />
        </div>
      </template>
    </UTable>
    <UModal
      :open="!!propagation" title="Clients qui ont reçu cette ligne"
      description="D'après le journal des livraisons. Un brouillon de courriel par client, jamais envoyé par l'outil."
      @update:open="v => { if (!v) propagation = null }"
    >
      <template #body>
        <p v-if="!propagation?.destinataires.length" class="text-sm text-muted">Aucune livraison ne contient cette ligne.</p>
        <ul v-else class="space-y-3 text-sm">
          <li v-for="d in propagation.destinataires" :key="d.destinataire">
            <p class="font-medium">{{ d.destinataire }} <span class="text-muted font-normal">{{ d.courriel || 'courriel inconnu' }}</span></p>
            <p class="text-muted">{{ d.livraisons.map(l => `${l.fichier.split('/').pop()} (${dateFr(l.livre_le)})`).join(', ') }}</p>
            <p class="text-xs text-muted">Lignes à retirer : {{ d.lignes.join(', ') }}</p>
          </li>
        </ul>
      </template>
      <template #footer>
        <UButton
          icon="i-lucide-mail" label="Écrire les brouillons" :disabled="!propagation?.destinataires.length"
          @click="brouillons"
        />
      </template>
    </UModal>
  </Panneau>
</template>

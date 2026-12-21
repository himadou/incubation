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
        <UButton icon="i-lucide-trash-2" color="neutral" variant="ghost" @click="supprimer(row.original)" />
      </template>
    </UTable>
  </Panneau>
</template>

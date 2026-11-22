<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { Client, ClientEntree } from '~/types'

const api = useApi()
const clients = ref<Client[]>([])
async function charger() {
  clients.value = (await appel(api.GET('/v1/clients'))) ?? []
}
onMounted(charger)

const colonnes: TableColumn<Client>[] = [
  { accessorKey: 'nom', header: 'Nom' },
  { id: 'lieu', header: 'Commune' },
  { accessorKey: 'siret', header: 'SIRET' },
  { accessorKey: 'courriel', header: 'Courriel' },
  { accessorKey: 'signataire', header: 'Signataire' },
  { id: 'actions', header: '' }
]

const VIDE: ClientEntree = { nom: '', adresse: '', code_postal: '', commune: '', commune_insee: '', siret: '', courriel: '', telephone: '', signataire: '', prospect_id: null }
const ouvert = ref(false)
const editionId = ref<number | null>(null)
const form = ref<ClientEntree>({ ...VIDE })
function nouveau() {
  editionId.value = null
  form.value = { ...VIDE }
  ouvert.value = true
}
function modifier(c: Client) {
  editionId.value = c.id
  form.value = { ...VIDE, ...c }
  ouvert.value = true
}
async function enregistrer() {
  const { prospect_id, ...maj } = form.value
  const r = editionId.value === null
    ? await appel(api.POST('/v1/clients', { body: form.value }), 'Client ajouté')
    : await appel(api.PATCH('/v1/clients/{id_}', { params: { path: { id_: editionId.value } }, body: maj }), 'Client mis à jour')
  void prospect_id
  if (r) {
    ouvert.value = false
    await charger()
  }
}
</script>

<template>
  <Panneau id="clients" titre="Clients">
    <template #actions>
      <UButton icon="i-lucide-plus" label="Ajouter" @click="nouveau" />
    </template>
    <UTable :data="clients" :columns="colonnes" empty="Aucun client.">
      <template #lieu-cell="{ row }">{{ row.original.code_postal }} {{ row.original.commune }}</template>
      <template #actions-cell="{ row }">
        <UButton icon="i-lucide-pencil" color="neutral" variant="ghost" @click="modifier(row.original)" />
      </template>
    </UTable>
    <USlideover v-model:open="ouvert" :title="editionId === null ? 'Nouveau client' : 'Modifier le client'">
      <template #body>
        <div class="space-y-3">
          <UFormField label="Nom (raison sociale)" required><UInput v-model="form.nom" class="w-full" /></UFormField>
          <UFormField label="Adresse"><UInput v-model="form.adresse" class="w-full" /></UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Code postal"><UInput v-model="form.code_postal" maxlength="5" /></UFormField>
            <UFormField label="Commune"><UInput v-model="form.commune" /></UFormField>
          </div>
          <UFormField label="SIRET"><UInput v-model="form.siret" class="w-full" /></UFormField>
          <div class="grid grid-cols-2 gap-3">
            <UFormField label="Courriel"><UInput v-model="form.courriel" type="email" /></UFormField>
            <UFormField label="Téléphone"><UInput v-model="form.telephone" /></UFormField>
          </div>
          <UFormField label="Signataire"><UInput v-model="form.signataire" class="w-full" /></UFormField>
        </div>
      </template>
      <template #footer>
        <div class="flex justify-end gap-2 w-full">
          <UButton color="neutral" variant="ghost" label="Annuler" @click="ouvert = false" />
          <UButton label="Enregistrer" :disabled="!form.nom" @click="enregistrer" />
        </div>
      </template>
    </USlideover>
  </Panneau>
</template>

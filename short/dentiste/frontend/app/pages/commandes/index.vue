<script setup lang="ts">
import type { TableColumn } from '@nuxt/ui'
import type { Commande } from '~/types'

const api = useApi()
const commandes = ref<Commande[]>([])
const chargement = ref(true)
async function charger() {
  chargement.value = true
  commandes.value = (await appel(api.GET('/v1/commandes'))) ?? []
  chargement.value = false
}
onMounted(charger)

const colonnes: TableColumn<Commande>[] = [
  { accessorKey: 'numero', header: 'N°' },
  { accessorKey: 'client_nom', header: 'Client' },
  { id: 'segment', header: 'Segment' },
  { accessorKey: 'prix_ht', header: 'Prix' },
  { accessorKey: 'statut', header: 'Statut' },
  { id: 'livraisons', header: 'Livraisons' },
  { accessorKey: 'cree_le', header: 'Créée le' }
]
</script>

<template>
  <Panneau id="commandes" titre="Commandes">
    <template #actions>
      <UButton to="/configurateur" icon="i-lucide-plus" label="Nouvelle commande" />
    </template>
    <UTable :data="commandes" :columns="colonnes" :loading="chargement" empty="Aucune commande : passez par le configurateur.">
      <template #numero-cell="{ row }">
        <NuxtLink :to="`/commandes/${row.original.id}`" class="text-primary font-medium">{{ row.original.numero }}</NuxtLink>
      </template>
      <template #segment-cell="{ row }">{{ resumeSpec(row.original.spec) }}</template>
      <template #prix_ht-cell="{ row }">{{ euros(row.original.prix_ht) }}</template>
      <template #statut-cell="{ row }">
        <UBadge :color="statutCommande(row.original.statut).color" variant="subtle">{{ statutCommande(row.original.statut).label }}</UBadge>
      </template>
      <template #livraisons-cell="{ row }">{{ row.original.livraisons?.length ?? 0 }}</template>
      <template #cree_le-cell="{ row }">{{ dateFr(row.original.cree_le) }}</template>
    </UTable>
  </Panneau>
</template>

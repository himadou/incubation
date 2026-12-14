<script setup lang="ts">
// Vue lisible de l'historique (backend : mouvements.py) : mêmes lignes et mêmes textes que l'export XLSX.
import type { TableColumn } from '@nuxt/ui'
import type { Mouvement } from '~/types'

const props = defineProps<{
  mouvements: Mouvement[], chargement: boolean, tri: 'date' | 'lieu' | 'depart', couleurs: Record<number, 'error' | 'warning' | 'info'>
  recrutement: Set<string>
}>()
const emit = defineEmits<{ aideCategorie: [categorie: string, sousType: string], aideEtablissement: [etablissement: string] }>()

const colonnes: TableColumn<Mouvement>[] = [
  { accessorKey: 'jour', header: 'Jour' },
  { accessorKey: 'categorie', header: 'Événement' },
  { id: 'cabinet', header: 'Praticien et cabinet' },
  { id: 'lieu', header: 'Lieu' },
  { id: 'telephone', header: 'Téléphone' },
  { accessorKey: 'detail', header: 'Détail et action' },
  { id: 'labos', header: '' }
]
const debutLieu = (i: number) => props.tri === 'lieu' && i > 0 && props.mouvements[i]?.lieu !== props.mouvements[i - 1]?.lieu
</script>

<template>
  <UTable
    :data="mouvements" :columns="colonnes" :loading="chargement" empty="Aucun mouvement dans cette zone et cette période." class="shrink-0"
    :ui="{ td: 'align-top whitespace-normal' }"
    :meta="{ class: { tr: (row: { index: number }) => debutLieu(row.index) ? 'border-t-2 border-accented' : '' } }"
  >
    <template #jour-cell="{ row }">
      {{ periodeFr(row.original.jour, row.original.jour_precedent) }}
      <span v-if="row.original.complete_le" class="text-xs text-muted block">complété le {{ dateFr(row.original.complete_le) }}</span>
    </template>
    <template #categorie-cell="{ row }">
      <div class="flex items-center gap-0.5">
        <UBadge
          :color="row.original.priorite ? couleurs[row.original.priorite] : 'neutral'"
          :variant="row.original.priorite === 1 ? 'solid' : 'subtle'" class="whitespace-nowrap"
        >
          {{ row.original.categorie_libelle }}
        </UBadge>
        <UButton
          size="xs" variant="link" color="neutral" icon="i-lucide-circle-help" :aria-label="`Aide : ${row.original.categorie_libelle}`"
          @click="emit('aideCategorie', row.original.categorie, row.original.sous_type)"
        />
      </div>
      <span v-if="row.original.sous_type_libelle !== row.original.categorie_libelle" class="text-xs block mt-1">{{ row.original.sous_type_libelle }}</span>
      <span class="text-xs block" :class="row.original.fiabilite === 'a_verifier' ? 'text-warning' : 'text-muted'">Fiabilité : {{ row.original.fiabilite_libelle }}</span>
      <UBadge v-if="row.original.entrant" size="sm" color="primary" variant="subtle" class="mt-1">Arrive dans la zone</UBadge>
    </template>
    <template #cabinet-cell="{ row }">
      <UBadge v-if="row.original.opposition" color="error" variant="solid" size="sm" icon="i-lucide-ban" class="mb-1">Opposition : ne pas contacter</UBadge>
      <span v-if="row.original.praticien" class="font-medium block">{{ row.original.praticien }}</span>
      <span>{{ row.original.raison_sociale || row.original.enseigne }}</span>
      <span class="text-xs text-muted block">{{ row.original.type_structure }}</span>
    </template>
    <template #lieu-cell="{ row }">
      {{ row.original.adresse }}
      <span class="block">{{ row.original.code_postal }} {{ row.original.commune ?? '(commune non précisée)' }}</span>
      <span v-if="row.original.complement_adresse" class="text-xs text-muted block">{{ row.original.complement_adresse }}</span>
      <span v-if="row.original.distance_source" class="text-xs block" :class="row.original.dans_zone ? 'text-muted' : 'text-warning'">
        <template v-if="row.original.distance_km == null">distance inconnue</template>
        <template v-else>{{ row.original.distance_source === 'code postal' ? '≈ ' : '' }}{{ row.original.distance_km }} km{{ row.original.dans_zone ? '' : ', hors zone : l\'ancienne adresse y était' }}</template>
      </span>
      <UButton
        v-if="row.original.etablissement" size="xs" color="warning" variant="subtle" icon="i-lucide-hospital" label="En établissement"
        class="mt-1" @click="emit('aideEtablissement', row.original.etablissement)"
      />
      <UBadge v-if="tri === 'lieu'" size="sm" color="neutral" variant="subtle" class="mt-1 tabular-nums">
        {{ row.original.nb_evenements_lieu }} mouvement{{ row.original.nb_evenements_lieu > 1 ? 's' : '' }}
      </UBadge>
    </template>
    <template #telephone-cell="{ row }">
      <span v-if="row.original.telephone" class="whitespace-nowrap">{{ row.original.telephone }}</span>
      <span v-else class="text-xs text-muted">{{ row.original.telephone_info }}</span>
      <span v-if="row.original.telephone_ancien_cabinet" class="text-xs block mt-1">ancien cabinet : <span class="whitespace-nowrap">{{ row.original.telephone_ancien_cabinet }}</span></span>
    </template>
    <template #detail-cell="{ row }">
      <span class="block min-w-64 max-w-xl break-words">{{ row.original.detail }}</span>
      <span class="block min-w-64 max-w-xl break-words mt-1 font-medium">{{ row.original.action }}</span>
      <span v-if="row.original.ancien_cabinet && !['demenage', 'hors_zone'].includes(row.original.sous_type)" class="text-xs text-muted block mt-1">Cabinet d'origine : {{ row.original.ancien_cabinet }}</span>
    </template>
    <template #labos-cell="{ row }">
      <UButton
        v-if="recrutement.has(row.original.categorie)" size="xs" variant="outline" icon="i-lucide-radar" label="Labos à proximité"
        :to="{ path: '/recrutement', query: { ref_structure: row.original.id_structure } }"
      />
    </template>
  </UTable>
</template>

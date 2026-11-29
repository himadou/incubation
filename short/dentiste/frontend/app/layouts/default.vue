<script setup lang="ts">
import type { NavigationMenuItem } from '@nuxt/ui'

const liens: NavigationMenuItem[][] = [[
  { label: 'Tableau de bord', icon: 'i-lucide-layout-dashboard', to: '/' },
  { label: 'Configurateur', icon: 'i-lucide-sliders-horizontal', to: '/configurateur' },
  { label: 'Commandes', icon: 'i-lucide-file-spreadsheet', to: '/commandes' },
  { label: 'Clients', icon: 'i-lucide-building-2', to: '/clients' }
], [
  { label: 'Recrutement', icon: 'i-lucide-radar', to: '/recrutement' },
  { label: 'Prospects', icon: 'i-lucide-users', to: '/prospects' },
  { label: 'Conversations', icon: 'i-lucide-messages-square', to: '/conversations' }
], [
  { label: 'Historique', icon: 'i-lucide-history', to: '/historique' },
  { label: 'Oppositions', icon: 'i-lucide-ban', to: '/oppositions' }
]]
</script>

<template>
  <UDashboardGroup unit="rem">
    <UDashboardSidebar collapsible resizable :ui="{ footer: 'border-t border-default' }">
      <template #header="{ collapsed }">
        <div class="flex items-center gap-2 font-semibold">
          <UIcon name="i-lucide-smile" class="size-5 text-primary" />
          <span v-if="!collapsed">Fichier des cabinets</span>
        </div>
      </template>
      <template #default="{ collapsed }">
        <UNavigationMenu v-for="(groupe, i) in liens" :key="i" :collapsed="collapsed" :items="groupe" orientation="vertical" />
      </template>
      <template #footer="{ collapsed }">
        <p v-if="!collapsed" class="text-xs text-muted">
          Usage local avant le GO : aucun envoi automatique, Stripe non branché.
        </p>
      </template>
    </UDashboardSidebar>
    <slot />
  </UDashboardGroup>
</template>

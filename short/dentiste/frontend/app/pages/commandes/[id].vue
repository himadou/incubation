<script setup lang="ts">
import type { Apercu, Commande, Tache } from '~/types'

const route = useRoute()
const api = useApi()
const id = Number(route.params.id)
const commande = ref<Commande>()
const apercu = ref<Apercu>()
const tache = ref<Tache>()
const enCours = ref(false)

async function charger() {
  commande.value = await appel(api.GET('/v1/commandes/{id_}', { params: { path: { id_: id } } }))
  if (commande.value) {
    apercu.value = await appel(api.POST('/v1/apercu', { body: commande.value.spec as never }))
  }
}
onMounted(charger)

async function changerStatut(statut: Commande['statut']) {
  const c = await appel(api.PATCH('/v1/commandes/{id_}', { params: { path: { id_: id } }, body: { statut } }), 'Statut mis à jour')
  if (c) commande.value = c
}

async function devis() {
  enCours.value = true
  const f = await appel(api.POST('/v1/commandes/{id_}/devis', { params: { path: { id_: id } } }), 'Devis produit')
  enCours.value = false
  if (f) {
    window.open(lienSortie(f.fichier), '_blank')
    await charger()
  }
}

async function produire(essai: boolean) {
  const t = await appel(api.POST('/v1/commandes/{id_}/produire', { params: { path: { id_: id }, query: { essai } } }))
  if (!t) return
  tache.value = t
  const fin = await suivreTache(t.id, x => (tache.value = x))
  if (fin?.statut === 'termine') {
    notifier({ title: essai ? 'Fichier de contrôle prêt' : 'Fichier livré et inscrit au journal', color: 'success' })
    await charger()
  }
}

const resultat = computed(() => tache.value?.resultat as { fichier?: string, fichiers?: string[], sites?: number, retirees_opposition?: number } | undefined)
</script>

<template>
  <Panneau id="commande" :titre="commande ? `Commande ${commande.numero}` : 'Commande'">
    <template #actions>
      <UButton to="/commandes" color="neutral" variant="ghost" icon="i-lucide-arrow-left" label="Commandes" />
    </template>
    <div v-if="commande" class="grid gap-6 xl:grid-cols-2">
      <UCard>
        <template #header>
          <div class="flex items-center justify-between">
            <p class="font-medium">{{ commande.client_nom }}</p>
            <UBadge :color="statutCommande(commande.statut).color" variant="subtle">{{ statutCommande(commande.statut).label }}</UBadge>
          </div>
        </template>
        <dl class="grid grid-cols-[10rem_1fr] gap-y-2 text-sm">
          <dt class="text-muted">Segment</dt><dd>{{ resumeSpec(commande.spec) }}</dd>
          <dt class="text-muted">Prix</dt><dd>{{ euros(commande.prix_ht) }}</dd>
          <dt class="text-muted">Finalité</dt><dd>{{ commande.finalite || '—' }}</dd>
          <dt class="text-muted">Créée le</dt><dd>{{ dateFr(commande.cree_le) }}</dd>
          <dt class="text-muted">Sites aujourd'hui</dt>
          <dd>{{ apercu ? `${apercu.sites} (extraction du ${dateFr(apercu.extraction)})` : '…' }}</dd>
        </dl>
        <USeparator class="my-4" />
        <div class="flex flex-wrap gap-2">
          <UButton icon="i-lucide-file-text" label="Produire le devis" :loading="enCours" @click="devis" />
          <UButton v-if="commande.devis" :href="lienSortie(commande.devis)" target="_blank" variant="outline" icon="i-lucide-download" label="Devis PDF" />
          <UDropdownMenu
            :items="STATUTS_COMMANDE.map(s => ({ label: s.label, onSelect: () => changerStatut(s.value) }))"
          >
            <UButton color="neutral" variant="outline" trailing-icon="i-lucide-chevron-down" label="Changer le statut" />
          </UDropdownMenu>
        </div>
        <p class="text-xs text-muted mt-3">
          Paiement : lien Stripe prêt (docs/liens-paiement-stripe.md), puis statut « Payée » à la main. Stripe n'est pas branché avant le GO.
        </p>
      </UCard>

      <UCard>
        <template #header>
          <p class="font-medium">Production et livraisons</p>
        </template>
        <div class="flex flex-wrap gap-2">
          <UButton
            icon="i-lucide-play" label="Produire et livrer"
            :disabled="!commande || !['payee', 'livree'].includes(commande.statut) || !commande.client_id"
            @click="produire(false)"
          />
          <UButton color="neutral" variant="outline" icon="i-lucide-flask-conical" label="Fichier de contrôle" @click="produire(true)" />
        </div>
        <p class="text-xs text-muted mt-2">
          Commande payée seulement. Le fichier livré porte le nom du client et chacune de ses lignes est inscrite au
          journal des livraisons (pour retirer une opposition chez chaque client qui l'a reçue). Le fichier de contrôle,
          préfixé APERCU-, n'est ni inscrit au journal ni à envoyer.
        </p>
        <div v-if="tache" class="mt-4 rounded-md bg-elevated p-3 text-sm">
          <p>
            Tâche {{ tache.id }} : <UBadge variant="subtle" :color="tache.statut === 'echec' ? 'error' : tache.statut === 'termine' ? 'success' : 'info'">{{ tache.statut }}</UBadge>
            <span class="text-muted ml-2">{{ tache.progression }}</span>
          </p>
          <p v-if="tache.erreur" class="text-error mt-1">{{ tache.erreur }}</p>
          <div v-if="resultat?.fichiers" class="mt-2 space-y-1">
            <p class="text-muted">{{ resultat.sites }} sites · {{ resultat.retirees_opposition }} retirés par opposition</p>
            <ULink v-for="f in resultat.fichiers" :key="f" :href="lienSortie(f)" target="_blank" class="block text-primary">{{ f.split('/').pop() }}</ULink>
          </div>
        </div>
        <USeparator class="my-4" />
        <p class="text-sm font-medium mb-2">Journal des livraisons</p>
        <p v-if="!commande.livraisons?.length" class="text-sm text-muted">Aucune livraison.</p>
        <ul class="text-sm divide-y divide-default">
          <li v-for="l in commande.livraisons" :key="l.id" class="py-2">
            <ULink :href="lienSortie(l.fichier)" target="_blank" class="text-primary">{{ l.fichier.split('/').pop() }}</ULink>
            <p class="text-xs text-muted">
              {{ dateFr(l.livre_le) }} · extraction du {{ dateFr(l.extraction) }} · {{ l.nb_lignes }} lignes · sha256 {{ l.sha256.slice(0, 12) }}…
            </p>
          </li>
        </ul>
      </UCard>
    </div>
  </Panneau>
</template>

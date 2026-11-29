<script setup lang="ts">
// Colonne de filtres de la page Recrutement (brief §6) : préréglages, puis filtres groupés. Les compteurs
// viennent des facettes de l'API ; aucune règle ici (listes : /v1/referentiels → labos).
import type { Facette, ReferentielsLabos, RechercheLabos, ZoneActiveInfo, Zones } from '~/types'

const props = defineProps<{ facettes: Record<string, Facette[]>, referentiels: ReferentielsLabos, zones: Zones | null, zone: ZoneActiveInfo | null }>()
const f = defineModel<RechercheLabos>({ required: true })
const emit = defineEmits<{ prereglage: [filtres: Record<string, unknown>], reinitialiser: [] }>()

type Cle = keyof RechercheLabos
function maj<K extends Cle>(k: K, v: RechercheLabos[K]) {
  f.value = { ...f.value, [k]: v, page: 1 }
}

// Oui / non / indifférent (Reka Select : pas de valeur vide, d'où « tous »)
const TRI_ETAT = [{ label: 'Indifférent', value: 'tous' }, { label: 'Oui', value: 'oui' }, { label: 'Non', value: 'non' }]
const versTri = (v: boolean | null | undefined) => (v === true ? 'oui' : v === false ? 'non' : 'tous')
const depuisTri = (v: string) => (v === 'oui' ? true : v === 'non' ? false : null)
const OUI_NON: { cle: Cle, label: string }[] = [
  { cle: 'entrepreneur_individuel', label: 'Entrepreneur individuel' },
  { cle: 'cooperative_gie', label: 'Coopérative ou GIE' },
  { cle: 'ess', label: 'Économie sociale et solidaire' },
  { cle: 'holding', label: 'Appartient à une holding' },
  { cle: 'comptes_publies', label: 'Comptes publiés' },
  { cle: 'organisme_formation', label: 'Organisme de formation' },
  { cle: 'qualiopi', label: 'Qualiopi' }
]

const libellesUnivers = computed(() => Object.fromEntries(props.referentiels.univers.map(c => [c.valeur, c.libelle])))
const libellesTranche = computed(() => Object.fromEntries(props.referentiels.tranches.map(c => [c.valeur, c.libelle])))
const libellesSignal = computed(() => Object.fromEntries(props.referentiels.types_signal.map(c => [c.valeur, c.libelle])))

const RESEAU_TOUS = 'tous'
const reseauItems = computed(() => [{ label: 'Indifférent', value: RESEAU_TOUS },
  ...props.referentiels.reseau.map(r => ({ label: `${r.libelle} (${props.facettes.reseau?.find(x => x.valeur === r.valeur)?.nombre ?? 0})`, value: r.valeur }))])

function taille(tranches: string[]) {
  const actives = new Set(f.value.tranche ?? [])
  const toutes = tranches.every(t => actives.has(t))
  maj('tranche', toutes ? [...actives].filter(t => !tranches.includes(t)) : [...new Set([...actives, ...tranches])])
}
const tailleActive = (tranches: string[]) => tranches.every(t => (f.value.tranche ?? []).includes(t))
</script>

<template>
  <div class="space-y-5 text-sm">
    <div>
      <p class="text-xs font-medium text-muted uppercase tracking-wide mb-1.5">Préréglages</p>
      <div class="flex flex-wrap gap-1.5">
        <UTooltip v-for="p in referentiels.prereglages" :key="p.id" :text="p.description">
          <UButton size="xs" variant="outline" color="neutral" :label="p.libelle" @click="emit('prereglage', p.filtres)" />
        </UTooltip>
      </div>
      <UButton size="xs" variant="link" color="neutral" icon="i-lucide-rotate-ccw" label="Réinitialiser les filtres" class="px-0 mt-1" @click="emit('reinitialiser')" />
    </div>

    <RecrutementFacette
      :model-value="f.univers ?? []" titre="Univers" :options="facettes.univers ?? []" :libelles="libellesUnivers" :min="1"
      @update:model-value="v => maj('univers', v as RechercheLabos['univers'])"
    />
    <UCheckbox
      :model-value="!!f.inclure_groupes" size="sm" label="Inclure les groupes industriels (orthopédie…)"
      @update:model-value="v => maj('inclure_groupes', v === true)"
    />

    <div>
      <RecrutementFacette
        :model-value="f.tranche ?? []" titre="Effectif salarié" :options="facettes.tranche ?? []" :libelles="libellesTranche" :max="16"
        @update:model-value="v => maj('tranche', v)"
      />
      <div class="flex flex-wrap gap-1 mt-1.5">
        <UButton
          v-for="t in referentiels.tailles" :key="t.id" size="xs" :variant="tailleActive(t.tranches) ? 'solid' : 'soft'" color="neutral"
          :label="t.libelle" @click="taille(t.tranches)"
        />
      </div>
    </div>

    <div class="space-y-2">
      <p class="text-xs font-medium text-muted uppercase tracking-wide">Ancienneté</p>
      <UFormField label="Créé il y a moins de (ans)" size="sm">
        <UInputNumber :model-value="f.cree_depuis_ans ?? null" :min="0" :max="200" size="sm" placeholder="—" @update:model-value="v => maj('cree_depuis_ans', v ?? null)" />
      </UFormField>
      <UFormField label="Créé avant le" size="sm">
        <UInput :model-value="f.cree_avant ?? ''" type="date" size="sm" @update:model-value="v => maj('cree_avant', (v as string) || null)" />
      </UFormField>
      <UFormField label="Un établissement a débuté depuis le" size="sm" help="Reprise ou réouverture possible (hypothèse)">
        <UInput :model-value="f.debut_activite_depuis ?? ''" type="date" size="sm" @update:model-value="v => maj('debut_activite_depuis', (v as string) || null)" />
      </UFormField>
    </div>

    <UFormField label="Réseau" size="sm">
      <USelect
        :model-value="f.reseau ?? RESEAU_TOUS" :items="reseauItems" size="sm" class="w-full"
        @update:model-value="v => maj('reseau', v === RESEAU_TOUS ? null : v as RechercheLabos['reseau'])"
      />
    </UFormField>

    <RecrutementFacette
      :model-value="f.nature_juridique ?? []" titre="Forme juridique" :options="facettes.nature_juridique ?? []" :max="6"
      @update:model-value="v => maj('nature_juridique', v)"
    />

    <div class="space-y-2">
      <p class="text-xs font-medium text-muted uppercase tracking-wide">Caractéristiques</p>
      <div v-for="o in OUI_NON" :key="o.cle" class="flex items-center justify-between gap-2">
        <span class="text-sm">{{ o.label }}</span>
        <USelect
          :model-value="versTri(f[o.cle] as boolean | null | undefined)" :items="TRI_ETAT" size="xs" class="w-28"
          @update:model-value="v => maj(o.cle, depuisTri(v as string) as never)"
        />
      </div>
    </div>

    <div class="space-y-2">
      <p class="text-xs font-medium text-muted uppercase tracking-wide">Finances (derniers comptes publiés)</p>
      <div class="grid grid-cols-2 gap-2">
        <UFormField label="CA min (€)" size="sm"><UInputNumber :model-value="f.ca_min ?? null" size="sm" :step="10000" placeholder="—" @update:model-value="v => maj('ca_min', v ?? null)" /></UFormField>
        <UFormField label="CA max (€)" size="sm"><UInputNumber :model-value="f.ca_max ?? null" size="sm" :step="10000" placeholder="—" @update:model-value="v => maj('ca_max', v ?? null)" /></UFormField>
        <UFormField label="Résultat min (€)" size="sm"><UInputNumber :model-value="f.resultat_min ?? null" size="sm" :step="1000" placeholder="—" @update:model-value="v => maj('resultat_min', v ?? null)" /></UFormField>
        <UFormField label="Résultat max (€)" size="sm"><UInputNumber :model-value="f.resultat_max ?? null" size="sm" :step="1000" placeholder="—" @update:model-value="v => maj('resultat_max', v ?? null)" /></UFormField>
      </div>
    </div>

    <div class="space-y-2">
      <RecrutementFacette
        :model-value="f.departement ?? []" titre="Département (un établissement)" :options="facettes.departement ?? []" :max="6"
        @update:model-value="v => maj('departement', v)"
      />
      <UFormField label="Région" size="sm">
        <USelectMenu
          :model-value="f.region ?? []" multiple value-key="value" size="sm" class="w-full" placeholder="Toutes"
          :items="(zones?.regions ?? []).map(r => ({ value: r.code, label: r.nom }))"
          @update:model-value="v => maj('region', v as string[])"
        />
      </UFormField>
    </div>

    <div class="space-y-2">
      <p class="text-xs font-medium text-muted uppercase tracking-wide">Zone active</p>
      <p class="text-xs text-muted">
        Cabinets nouveaux, déménagés ou repris (historique RPPS) à moins de {{ f.rayon_km ?? referentiels.rayon.defaut }} km d'un établissement du labo.
      </p>
      <template v-if="zone?.disponible">
        <UFormField label="Période" size="sm">
          <USelect
            :model-value="f.periode_jours ?? referentiels.periode.defaut" :items="PERIODES" size="sm" class="w-full"
            @update:model-value="v => maj('periode_jours', v as number)"
          />
        </UFormField>
        <UFormField label="Au moins N événements" size="sm">
          <UInputNumber :model-value="f.zone_active_min ?? null" :min="1" size="sm" placeholder="—" @update:model-value="v => maj('zone_active_min', v ?? null)" />
        </UFormField>
        <p v-if="zone.couvert_du && zone.du && zone.couvert_du > zone.du" class="text-xs text-warning">
          L'historique ne commence que le {{ dateFr(zone.couvert_du) }} : la période réelle est plus courte.
        </p>
      </template>
      <p v-else class="text-xs text-dimmed">Aucun historique RPPS publié : zone active non calculée.</p>
    </div>

    <RecrutementFacette
      :model-value="f.tendance ?? []" titre="Tendance de l'effectif (deux derniers imports)" :options="facettes.tendance ?? []"
      @update:model-value="v => maj('tendance', v as RechercheLabos['tendance'])"
    />

    <RecrutementFacette
      :model-value="f.statut ?? []" titre="Statut du recrutement" :options="facettes.statut ?? []"
      @update:model-value="v => maj('statut', v as RechercheLabos['statut'])"
    />

    <RecrutementFacette
      :model-value="f.signal ?? []" titre="Signaux saisis à la main" :options="facettes.signal ?? []" :libelles="libellesSignal"
      @update:model-value="v => maj('signal', v)"
    />
    <p class="text-xs text-dimmed">
      Entreprises opposées à la diffusion commerciale : toujours exclues.
    </p>
  </div>
</template>

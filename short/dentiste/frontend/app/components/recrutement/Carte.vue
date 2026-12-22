<script setup lang="ts">
// Carte de la concurrence (R7.3) : labos retenus par les filtres (toutes pages), placés à leur établissement le plus
// proche du point de référence, colorés selon leurs alertes concurrents encore valables ; labos fermés montrés pour
// leur alerte. Fonds de carte OpenStreetMap chargés par le navigateur. Aucune règle métier ici : tout vient de
// GET /v1/labos/carte.
import 'leaflet/dist/leaflet.css'
import type { Map as CarteLeaflet, LayerGroup } from 'leaflet'
import type { components } from '~/types/api'

type Carte = components['schemas']['CarteLabos']
type Point = components['schemas']['PointCarte']

const props = defineProps<{ params: Record<string, unknown> }>()
const emit = defineEmits<{ ouvrir: [point: Point] }>()

const api = useApi()
const conteneur = ref<HTMLElement>()
const donnees = ref<Carte>()
const chargement = ref(false)
let carte: CarteLeaflet | undefined
let calque: LayerGroup | undefined
let L: typeof import('leaflet') | undefined

const COULEURS = { ferme: '#dc2626', etablissement: '#ea580c', bodacc: '#ca8a04', aucun: '#2563eb' }
function couleur(p: Point): string {
  if (p.ferme || p.alertes.some(a => a.type === 'Labo fermé')) return COULEURS.ferme
  if (p.alertes.some(a => a.type === 'Établissement de labo fermé')) return COULEURS.etablissement
  if (p.alertes.length) return COULEURS.bodacc
  return COULEURS.aucun
}
const LEGENDE = [
  { couleur: COULEURS.ferme, libelle: 'Labo fermé' },
  { couleur: COULEURS.etablissement, libelle: 'Établissement fermé' },
  { couleur: COULEURS.bodacc, libelle: 'Annonce BODACC' },
  { couleur: COULEURS.aucun, libelle: 'Sans alerte' }
]

function echapper(t: string | null | undefined): string {
  return (t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;' })[c]!)
}

function dessiner() {
  if (!carte || !L || !donnees.value) return
  calque?.clearLayers()
  calque = calque ?? L.layerGroup().addTo(carte)
  const limites: [number, number][] = []
  const ref = donnees.value.reference
  if (ref) {
    L.circle([ref.lat, ref.lon], { radius: ref.rayon_km * 1000, color: '#64748b', weight: 1, fillOpacity: 0.04 }).addTo(calque)
    L.circleMarker([ref.lat, ref.lon], { radius: 5, color: '#0f172a', fillColor: '#0f172a', fillOpacity: 1 })
      .bindTooltip(`Point de référence : ${echapper(ref.libelle)}`).addTo(calque)
    limites.push([ref.lat - ref.rayon_km / 111, ref.lon], [ref.lat + ref.rayon_km / 111, ref.lon])
  }
  // les labos avec alerte par-dessus les autres
  const points = [...donnees.value.points].sort((a, b) => Number(!!a.alertes.length || a.ferme) - Number(!!b.alertes.length || b.ferme))
  for (const p of points) {
    const alerte = p.ferme || p.alertes.length > 0
    const m = L.circleMarker([p.lat, p.lon], {
      radius: alerte ? 7 : 5, color: couleur(p), fillColor: couleur(p), fillOpacity: alerte ? 0.9 : 0.6, weight: 1
    })
    const lignes = p.alertes.map(a => `<li>${a.lien ? `<a href="${echapper(a.lien)}" target="_blank" rel="noopener">${echapper(a.alerte)}</a>` : echapper(a.alerte)}</li>`).join('')
    m.bindPopup(`<strong>${echapper(p.nom)}</strong>${p.commune ? `<br>${echapper(p.commune)}` : ''}`
      + `${p.distance_km !== null && p.distance_km !== undefined ? ` · ${p.distance_km.toLocaleString('fr-FR')} km` : ''}`
      + `${p.ferme ? '<br><em>absent du dernier import</em>' : ''}${lignes ? `<ul style="margin:4px 0 0 16px">${lignes}</ul>` : ''}`)
    m.on('dblclick', () => emit('ouvrir', p))
    m.addTo(calque)
    if (!ref) limites.push([p.lat, p.lon])
  }
  if (limites.length) carte.fitBounds(L.latLngBounds(limites), { padding: [20, 20], maxZoom: 13 })
}

let demande = 0
async function charger() {
  const n = ++demande
  chargement.value = true
  const r = await appel(api.GET('/v1/labos/carte', { params: { query: props.params as never } }))
  if (n !== demande) return
  chargement.value = false
  if (r) {
    donnees.value = r
    dessiner()
  }
}

onMounted(async () => {
  L = await import('leaflet')
  carte = L.map(conteneur.value!, { zoomControl: true, doubleClickZoom: false }).setView([46.6, 2.4], 6)
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 18, attribution: '&copy; contributeurs OpenStreetMap'
  }).addTo(carte)
  await charger()
})
onBeforeUnmount(() => carte?.remove())
let minuterie: ReturnType<typeof setTimeout> | undefined
watch(() => JSON.stringify(props.params), () => {
  clearTimeout(minuterie)
  minuterie = setTimeout(charger, 250)
})
</script>

<template>
  <div>
    <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs mb-2">
      <span v-for="l in LEGENDE" :key="l.libelle" class="inline-flex items-center gap-1">
        <span class="inline-block size-2.5 rounded-full" :style="{ background: l.couleur }" />{{ l.libelle }}
      </span>
      <span v-if="donnees" class="text-muted ml-auto">
        {{ donnees.points.length }} labo{{ donnees.points.length > 1 ? 's' : '' }}, {{ donnees.alertes }} alerte{{ donnees.alertes > 1 ? 's' : '' }}
        <template v-if="donnees.sans_coordonnees"> · {{ donnees.sans_coordonnees }} sans coordonnées</template>
        <template v-if="donnees.tronque"> · {{ donnees.tronque }} non affichés (maximum atteint)</template>
        · double-clic : fiche du labo
      </span>
    </div>
    <div ref="conteneur" class="h-[32rem] rounded-md border border-default z-0" :class="{ 'opacity-60': chargement }" data-testid="carte-labos" />
    <p class="text-xs text-dimmed mt-1">Alertes : Sirene et BODACC, encore valables ; une annonce BODACC n'est jamais qualifiée, lisez-la par son lien. Fonds de carte © OpenStreetMap.</p>
  </div>
</template>

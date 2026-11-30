// Filtres de la page Recrutement <-> URL (liens partageables, bouton retour). Les noms sont ceux des
// paramètres de GET /v1/labos ; seules les valeurs différentes des valeurs par défaut vont dans l'URL.
import type { LocationQuery, LocationQueryRaw } from 'vue-router'
import type { RechercheLabos } from '~/types'

const LISTES = ['univers', 'tranche', 'nature_juridique', 'signal', 'statut', 'tendance', 'departement', 'region', 'code_postal', 'commune'] as const
const NOMBRES = ['cree_depuis_ans', 'ca_min', 'ca_max', 'resultat_min', 'resultat_max', 'ref_lat', 'ref_lon', 'rayon_km', 'periode_jours', 'zone_active_min', 'page'] as const
const BOOLEENS = ['inclure_groupes', 'holding', 'entrepreneur_individuel', 'cooperative_gie', 'ess', 'comptes_publies',
  'organisme_formation', 'qualiopi'] as const
const TEXTES = ['cree_avant', 'debut_activite_depuis', 'reseau', 'ref_structure', 'ref_code_postal', 'ref_commune', 'tri'] as const

/** Champs du point de référence et de l'affichage, gardés quand on change de profil ou de préréglage. */
export const CHAMPS_REFERENCE = ['ref_structure', 'ref_code_postal', 'ref_commune', 'ref_lat', 'ref_lon', 'rayon_km', 'periode_jours', 'tri', 'taille'] as const

export function filtresParDefaut(): RechercheLabos {
  return { univers: ['certain', 'probable'], rayon_km: 40, periode_jours: 365, tri: 'score', page: 1, taille: 50 }
}

const enListe = (v: unknown): string[] => (Array.isArray(v) ? v : v === undefined || v === null ? [] : [v]).map(String).filter(Boolean)

export function depuisQuery(q: LocationQuery): RechercheLabos {
  const f: Record<string, unknown> = filtresParDefaut()
  for (const k of LISTES) if (q[k] !== undefined) f[k] = enListe(q[k])
  for (const k of NOMBRES) if (q[k] !== undefined && q[k] !== '' && !isNaN(Number(q[k]))) f[k] = Number(q[k])
  for (const k of BOOLEENS) if (q[k] === 'true' || q[k] === 'false') f[k] = q[k] === 'true'
  for (const k of TEXTES) if (typeof q[k] === 'string' && q[k]) f[k] = q[k]
  // Alias du brief (§5) : « ?evenement=<id>&rayon=40 ». Un événement n'a pas d'identifiant propre : son point est sa
  // structure RPPS (id_structure), d'où evenement = structure = ref_structure. Les noms de l'API l'emportent.
  for (const alias of ['evenement', 'structure'] as const) {
    const v = q[alias]
    if (typeof v === 'string' && v && !f.ref_structure) f.ref_structure = v
  }
  if (q.rayon_km === undefined && typeof q.rayon === 'string' && q.rayon !== '' && !isNaN(Number(q.rayon))) f.rayon_km = Number(q.rayon)
  return f as RechercheLabos
}

export function versQuery(f: RechercheLabos): LocationQueryRaw {
  const d = filtresParDefaut() as Record<string, unknown>
  const out: LocationQueryRaw = {}
  for (const [k, v] of Object.entries(f)) {
    if (v === undefined || v === null || v === '' || k === 'taille') continue
    if (Array.isArray(v)) {
      if (JSON.stringify(v) !== JSON.stringify(d[k] ?? [])) out[k] = v.length ? v.map(String) : ''
    } else if (v !== d[k]) {
      out[k] = String(v)
    }
  }
  return out
}

/** Paramètres envoyés à l'API, sans les valeurs vides (la colonne de filtres garde au moins un univers). */
export function versParams(f: RechercheLabos): RechercheLabos {
  const out: Record<string, unknown> = {}
  for (const [k, v] of Object.entries(f)) {
    if (v === undefined || v === null || v === '') continue
    if (Array.isArray(v) && !v.length) continue
    out[k] = v
  }
  return out as RechercheLabos
}

/** Paramètres de GET /v1/labos/export : les filtres de la liste sans la pagination (l'export prend toutes les pages). */
export function versParamsExport(f: RechercheLabos): string {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(versParams(f))) {
    if (k === 'page' || k === 'taille') continue
    for (const x of Array.isArray(v) ? v : [v]) q.append(k, String(x))
  }
  return q.toString()
}

/** Libellé court d'une ancienneté en années. */
export const ancienneteFr = (ans: number | null | undefined) =>
  ans === null || ans === undefined ? '—' : ans < 1 ? 'moins d\'un an' : `${Math.floor(ans)} an${Math.floor(ans) > 1 ? 's' : ''}`

export const UNIVERS_COULEUR: Record<string, 'success' | 'info' | 'warning'> = { certain: 'success', probable: 'info', a_revoir: 'warning' }
export const UNIVERS_COURT: Record<string, string> = { certain: 'certain', probable: 'probable', a_revoir: 'à revoir' }
export const STATUT_COULEUR: Record<string, 'neutral' | 'info' | 'success' | 'error'> = {
  nouveau: 'neutral', prospect: 'info', conversation: 'success', refus: 'error'
}
export const TENDANCE_ICONE: Record<string, string> = { hausse: 'i-lucide-trending-up', baisse: 'i-lucide-trending-down', stable: 'i-lucide-minus' }
/** Périodes proposées pour la zone active (jours). */
export const PERIODES = [{ value: 30, label: '30 jours' }, { value: 90, label: '3 mois' }, { value: 180, label: '6 mois' },
  { value: 365, label: '1 an' }, { value: 730, label: '2 ans' }]

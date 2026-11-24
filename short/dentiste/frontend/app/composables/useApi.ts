// Client typé de l'API /v1 (openapi-fetch + types générés depuis api/openapi.json).
import createClient from 'openapi-fetch'
import type { paths } from '~/types/api'
import type { Tache } from '~/types'

let client: ReturnType<typeof createClient<paths>> | null = null
let toast: ReturnType<typeof useToast> | null = null
let apiBase = 'http://127.0.0.1:8000'

/** Appelé une fois par le plugin `contexte` (voir plugins/contexte.ts). */
export function definirContexte(t: ReturnType<typeof useToast>, base: string) {
  toast = t
  apiBase = base
  client = createClient<paths>({ baseUrl: base })
}

export function useApi() {
  return client ?? (client = createClient<paths>({ baseUrl: apiBase }))
}

export function useApiBase(): string {
  return apiBase
}

export function notifier(n: Parameters<ReturnType<typeof useToast>['add']>[0]) {
  toast?.add(n)
}

/** Lien de téléchargement d'un fichier produit (chemin relatif à data/, sous out/). */
export function lienSortie(chemin: string): string {
  return `${useApiBase()}/v1/sorties/${chemin.split('/').map(encodeURIComponent).join('/')}`
}

/** Message lisible d'une erreur application/problem+json. */
export function messageErreur(error: unknown): string {
  const e = error as { title?: string, detail?: unknown } | undefined
  if (!e) return 'Erreur inconnue'
  if (Array.isArray(e.detail)) {
    return e.detail.map((d: { champ?: string, message?: string }) => `${d.champ ? d.champ + ' : ' : ''}${d.message}`).join(' ; ')
  }
  if (typeof e.detail === 'string') return e.detail
  return e.title || String(error)
}

/** Exécute un appel ; en cas d'erreur, affiche une notification et renvoie undefined. */
export async function appel<T>(p: Promise<{ data?: T, error?: unknown }>, succes?: string): Promise<T | undefined> {
  try {
    const { data, error } = await p
    if (error !== undefined) {
      notifier({ title: 'Erreur', description: messageErreur(error), color: 'error' })
      return undefined
    }
    if (succes) notifier({ title: succes, color: 'success' })
    return data as T
  } catch (exc) {
    notifier({ title: 'API injoignable', description: `${useApiBase()} : ${exc}`, color: 'error' })
    return undefined
  }
}

/** Suit une tâche du worker jusqu'à la fin (toutes les 2 s). */
export async function suivreTache(id: number, onProgres?: (t: Tache) => void): Promise<Tache | undefined> {
  const api = useApi()
  for (;;) {
    const t = await appel(api.GET('/v1/taches/{id_}', { params: { path: { id_: id } } }))
    if (!t) return undefined
    onProgres?.(t)
    if (t.statut === 'termine' || t.statut === 'echec') return t
    await new Promise(r => setTimeout(r, 2000))
  }
}

export async function copier(texte: string, quoi = 'Texte') {
  await navigator.clipboard.writeText(texte)
  notifier({ title: `${quoi} copié`, color: 'success', duration: 1500 })
}

export const euros = (v: number | null | undefined) =>
  v === null || v === undefined ? '—' : `${v.toLocaleString('fr-FR', { maximumFractionDigits: 2 })} € HT`

export const dateFr = (v: string | null | undefined) => {
  if (!v) return '—'
  const d = new Date(v.length === 10 ? v + 'T12:00:00' : v)
  return isNaN(d.getTime()) ? v : d.toLocaleDateString('fr-FR')
}

/** Date d'un événement : « entre le X et le Y » quand l'extraction précédente date de plus d'un jour
 *  (l'ANS n'a pas publié, ou la machine était éteinte : l'événement a eu lieu dans l'intervalle). */
export const periodeFr = (jour: string, precedent: string | null | undefined) => {
  if (!precedent) return dateFr(jour)
  const ecart = (Date.parse(jour) - Date.parse(precedent)) / 86_400_000
  return ecart > 1 ? `entre le ${dateFr(precedent)} et le ${dateFr(jour)}` : dateFr(jour)
}

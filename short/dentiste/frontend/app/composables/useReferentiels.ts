import type { Referentiels, Zones } from '~/types'

/** Listes de valeurs du backend (champs, choix, prix) et zones, chargées une fois. */
export function useReferentiels() {
  const ref_ = useState<Referentiels | null>('referentiels', () => null)
  const zones = useState<Zones | null>('zones', () => null)
  const api = useApi()
  async function charger() {
    if (!ref_.value) ref_.value = (await appel(api.GET('/v1/referentiels'))) ?? null
    if (!zones.value) zones.value = (await appel(api.GET('/v1/zones'))) ?? null
  }
  return { referentiels: ref_, zones, charger }
}

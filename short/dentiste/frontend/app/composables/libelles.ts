export const STATUTS_COMMANDE = [
  { value: 'brouillon', label: 'Brouillon', color: 'neutral' },
  { value: 'devis_envoye', label: 'Devis envoyé', color: 'info' },
  { value: 'payee', label: 'Payée', color: 'success' },
  { value: 'livree', label: 'Livrée', color: 'primary' },
  { value: 'annulee', label: 'Annulée', color: 'error' }
] as const

export function statutCommande(v: string) {
  return STATUTS_COMMANDE.find(s => s.value === v) ?? STATUTS_COMMANDE[0]
}

/** Libellé court d'une spécification de segment (zone + mode). */
export function resumeSpec(spec: Record<string, any>): string {
  const z = spec.zone ?? {}
  const zone = z.type === 'departements' ? `dépt ${(z.codes ?? []).join(', ')}`
    : z.type === 'region' ? `région ${z.code}`
      : z.type === 'rayon' ? `${z.km} km autour de ${z.code_postal}` : 'France entière'
  const m = spec.mode?.type && spec.mode.type !== 'ponctuel' ? ` · ${spec.mode.type} ${spec.mode.frequence}` : ''
  return zone + m
}

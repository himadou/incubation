#!/usr/bin/env bash
# Crée les produits, prix et liens de paiement Stripe de la Phase A (docs/liens-paiement-stripe.md).
# Usage : STRIPE_SECRET_KEY=sk_test_… scripts/stripe-liens.sh [--live]
# Mode test par défaut. Pas idempotent : chaque exécution crée de nouveaux objets.
set -euo pipefail

mode=test
[[ "${1:-}" == "--live" ]] && mode=live
key="${STRIPE_SECRET_KEY:?Définir STRIPE_SECRET_KEY (clé secrète Stripe)}"
case "$mode:$key" in
  test:sk_test_*|live:sk_live_*) ;;
  test:*) echo "Refus : clé non-test sans --live" >&2; exit 1 ;;
  live:*) echo "Refus : --live demande une clé sk_live_" >&2; exit 1 ;;
esac

root="$(cd "$(dirname "$0")/.." && pwd)"
data="${PROSPECTION_DATA_DIR:-$root/data}"
out="$data/stripe-liens-$mode.tsv"
mkdir -p "$data"

api() {  # api <chemin> [--data-urlencode k=v ...] -> affiche l'id de l'objet créé
  local path="$1"; shift
  local resp
  resp="$(curl -sS -u "$key:" "https://api.stripe.com/v1/$path" "$@")"
  python3 -I -c 'import json,sys; d=json.load(sys.stdin)
if "error" in d: sys.exit("Stripe : " + d["error"].get("message", "erreur"))
print(d["id"] + "\t" + d.get("url", ""))' <<<"$resp"
}

message="Merci. Votre fichier vous est envoyé sous 1 jour ouvré à l'adresse de ce paiement. Référence : celle de votre devis."

# clé | nom du produit | montant en centimes | récurrence (vide = paiement unique)
liens=(
  "fichier-petit|Fichier des cabinets dentaires – palier petit (moins de 300 sites)|3900|"
  "fichier-moyen|Fichier des cabinets dentaires – palier moyen (300 à 800 sites)|5900|"
  "fichier-grand|Fichier des cabinets dentaires – palier grand (plus de 800 sites)|7900|"
  "rayon-petit|Fichier des cabinets dentaires – rayon, palier petit|5900|"
  "rayon-moyen|Fichier des cabinets dentaires – rayon, palier moyen|7400|"
  "rayon-grand|Fichier des cabinets dentaires – rayon, palier grand|8900|"
  "abonnement|Abonnement ou alerte mensuelle – une zone|1900|month"
  "alerte-rapide|Alerte quotidienne ou hebdomadaire – une zone|2900|month"
)

printf 'cle\tmontant_eur\trecurrence\turl\n' > "$out"
for l in "${liens[@]}"; do
  IFS='|' read -r cle nom montant recurrence <<<"$l"
  product="$(api products --data-urlencode "name=$nom" --data-urlencode "metadata[cle]=$cle" | cut -f1)"
  price_args=(--data-urlencode "product=$product" --data-urlencode "currency=eur"
              --data-urlencode "unit_amount=$montant" --data-urlencode "tax_behavior=unspecified")
  [[ -n "$recurrence" ]] && price_args+=(--data-urlencode "recurring[interval]=$recurrence")
  price="$(api prices "${price_args[@]}" | cut -f1)"
  link_args=(
    --data-urlencode "line_items[0][price]=$price" --data-urlencode "line_items[0][quantity]=1"
    --data-urlencode "billing_address_collection=required"
    --data-urlencode "allow_promotion_codes=true"
    --data-urlencode "custom_fields[0][key]=commande"
    --data-urlencode "custom_fields[0][label][type]=custom"
    --data-urlencode "custom_fields[0][label][custom]=Référence de commande (voir votre devis)"
    --data-urlencode "custom_fields[0][type]=text"
    --data-urlencode "custom_fields[0][optional]=false"
    --data-urlencode "after_completion[type]=hosted_confirmation"
    --data-urlencode "after_completion[hosted_confirmation][custom_message]=$message"
    --data-urlencode "metadata[cle]=$cle"
  )
  # Facture Stripe pour les paiements uniques (les abonnements ont déjà leurs factures) ; voir la doc.
  [[ -z "$recurrence" ]] && link_args+=(--data-urlencode "invoice_creation[enabled]=true")
  url="$(api payment_links "${link_args[@]}" | cut -f2)"
  printf '%s\t%s\t%s\t%s\n' "$cle" "$(python3 -c "print(f'{$montant/100:.2f}')")" "${recurrence:-unique}" "$url" >> "$out"
  echo "$cle : $url"
done
echo "Liens écrits dans $out"

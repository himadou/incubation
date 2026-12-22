"""Obligations du client, écrites dans le Lisez-moi de chaque classeur livré (v5.3, plan R4.8).

Contenu tiré du dossier (section 3.14, décision D11) : information au premier contact selon un modèle fourni ici,
remontée des oppositions sous 72 heures, appels humains seulement et plages d'appel, durée et limites de la licence,
lien vers la page « Réglementation et bon usage des données ».

La page est publique **avant le premier signal livré** (D11 ; sans relecture d'avocat depuis D17, 22/12/2026, avec
les mentions légales et les CGV). Son adresse se règle dans ``data/vendeur.toml`` (``[bon_usage] url``) ; tant qu'elle est
vide, une livraison à un client est refusée (``exiger_page``) et les aperçus le disent.
"""

from __future__ import annotations

PLAGES_APPEL = "8 h à 20 h du lundi au vendredi, 9 h à 20 h le samedi ; jamais le dimanche ni les jours fériés"
DELAI_OPPOSITION_HEURES = 72
SANS_PAGE = "page « Réglementation et bon usage des données » pas encore publiée : aucune livraison avant sa publication"


def url_page() -> str:
    """Adresse de la page de bon usage (``[bon_usage] url`` de ``data/vendeur.toml``), vide tant qu'elle n'existe pas."""
    from .vente import vendeur

    return str((vendeur().get("bon_usage") or {}).get("url") or "").strip()


def exiger_page() -> str:
    """L'adresse de la page, ou ``LivraisonRefusee`` si elle n'est pas publiée (D11 : avant le premier signal livré)."""
    from .conformite import LivraisonRefusee

    url = url_page()
    if not url:
        raise LivraisonRefusee(f"Livraison refusée : {SANS_PAGE} (renseigner [bon_usage] url dans data/vendeur.toml)")
    return url


def mention_premier_contact(url: str | None = None) -> str:
    """Le modèle de mention que le labo lit ou écrit au premier contact (art. 14, par le labo lui-même)."""
    url = url if url is not None else url_page()
    return ("« Nous avons trouvé les coordonnées de votre structure dans des sources publiques (registre RPPS, "
            "annuaire santé Ameli, répertoire Sirene), par un service de veille. Nous vous contactons pour présenter "
            "notre laboratoire de prothèse dentaire. Si vous ne souhaitez plus être contacté, dites-le nous : nous "
            "le ferons retirer de nos fichiers. Plus d'informations : "
            + (url or "[adresse de la page de bon usage]") + ". »")


def lignes(url: str | None = None) -> list[tuple[str, str]]:
    """Lignes (titre, texte) du Lisez-moi : obligations du client et lien vers la page."""
    url = url if url is not None else url_page()
    return [
        ("Au premier contact", "Dites d'où viennent les coordonnées et que la structure peut refuser d'être "
                               "recontactée. Modèle à lire ou à écrire tel quel :"),
        ("Modèle de mention", mention_premier_contact(url)),
        ("Opposition", "Si une structure refuse d'être recontactée, choisissez « opposition » dans « Résultat » et "
                       f"transmettez-nous la ligne sous {DELAI_OPPOSITION_HEURES} heures : elle sera retirée de tous "
                       "les fichiers suivants, chez tous nos clients. Ne la recontactez plus."),
        ("Appels", f"Appels passés par une personne seulement (pas d'automate ni de message enregistré), de "
                   f"{PLAGES_APPEL}. Aucun numéro mobile n'est livré."),
        ("Licence", "Fichier réservé à votre usage interne pendant la durée de votre abonnement ou de la licence "
                    "indiquée sur votre commande ; ni revente, ni cession, ni publication, ni croisement avec d'autres "
                    "fichiers pour retrouver des personnes. Ne plus utiliser un signal après sa date « Valable "
                    "jusqu'au »."),
        ("Bon usage des données", url or SANS_PAGE),
    ]

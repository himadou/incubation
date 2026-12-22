"""Obligations du client, écrites dans le Lisez-moi de chaque classeur livré (v5.3, plan R4.8).

Contenu tiré du dossier (section 3.14, décision D11) : information au premier contact selon un modèle fourni ici,
remontée des oppositions sous 72 heures, appels humains seulement et plages d'appel, durée et limites de la licence,
lien vers la page « Réglementation et bon usage des données ».

Phase de test (D17, 22/12/2026) : la page n'est plus un préalable. Son adresse se règle dans ``data/vendeur.toml``
(``[bon_usage] url``) ; tant qu'elle est vide, la livraison part quand même et le contact d'opposition est le courriel
du vendeur (``[vendeur] email``) : ``contact()``. Avant D17, une livraison sans page était refusée (D11).

Décision D18 (22/12/2026, dossier v5.6) : les cabinets individuels et de groupe sont livrés avec leurs données
élémentaires (nom d'exercice des praticiens, adresse et téléphone fixe du cabinet), sur la base de l'intérêt légitime
décrite par la CNIL pour les annuaires construits à partir de données ouvertes. Condition : l'information publique
(page publiée, ``page_information``) existe ; ``individuels_livres()`` est vrai quand ``[bon_usage] url`` est
renseignée. Usage local (décision de l'auteur, même jour) : ``[bon_usage] cabinets_individuels = true`` l'active sans
page publiée ; le contact d'opposition des livrables est alors le courriel du vendeur. Sinon, les livrables restent
ceux de la v5.3 (cabinets individuels en indices par commune).
"""

from __future__ import annotations

import logging

log = logging.getLogger(__name__)

PLAGES_APPEL = "8 h à 20 h du lundi au vendredi, 9 h à 20 h le samedi ; jamais le dimanche ni les jours fériés"
DELAI_OPPOSITION_HEURES = 72
SANS_PAGE = "page « Réglementation et bon usage des données » pas encore publiée"


def url_page() -> str:
    """Adresse de la page de bon usage (``[bon_usage] url`` de ``data/vendeur.toml``), vide tant qu'elle n'existe pas."""
    from .vente import vendeur

    return str((vendeur().get("bon_usage") or {}).get("url") or "").strip()


def individuels_livres() -> bool:
    """D18 : cabinets individuels et de groupe livrés avec leurs données élémentaires, une fois la page d'information
    publiée (son adresse renseignée) ou, en usage local, avec ``[bon_usage] cabinets_individuels = true``."""
    from .vente import vendeur

    return bool(url_page()) or bool((vendeur().get("bon_usage") or {}).get("cabinets_individuels"))


def courriel_vendeur() -> str:
    from .vente import vendeur

    return str((vendeur().get("vendeur") or {}).get("email") or "").strip()


def contact(url: str | None = None) -> str:
    """Où s'informer et s'opposer : la page si elle existe, sinon le courriel du vendeur."""
    url = url if url is not None else url_page()
    if url:
        return url
    mail = courriel_vendeur()
    return f"écrire à {mail}" if mail else "[adresse de la page de bon usage]"


def exiger_page() -> str:
    """L'adresse de la page, ou "" (avertissement) : depuis D17 la page n'est plus un préalable à une livraison."""
    url = url_page()
    if not url:
        log.warning("%s : contact d'opposition = courriel du vendeur", SANS_PAGE)
    return url


def mention_premier_contact(url: str | None = None) -> str:
    """Le modèle de mention que le labo lit ou écrit au premier contact (art. 14, par le labo lui-même)."""
    url = url if url is not None else url_page()
    return ("« Nous avons trouvé les coordonnées de votre structure dans des sources publiques (registre RPPS, "
            "annuaire santé Ameli, répertoire Sirene), par un service de veille. Nous vous contactons pour présenter "
            "notre laboratoire de prothèse dentaire. Si vous ne souhaitez plus être contacté, dites-le nous : nous "
            "le ferons retirer de nos fichiers. Plus d'informations : " + contact(url) + ". »")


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
        ("Bon usage des données", url or f"Questions et oppositions : {contact(url)}"),
    ]

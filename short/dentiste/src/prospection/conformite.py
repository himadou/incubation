"""Règles de livraison de la v5.3 (``plans/plan-conformite-rgpd-v5.md``, R0.2 et R1.1).

R0.2 (21/12/2026) : aucun nom de praticien ne sort plus de l'outil vers un labo. Les sorties nominatives de l'auteur
(extrait gratuit de 20 lignes, exemple de fichier joint au dossier de présentation, courriels d'évaluation) sont
arrêtées ; ce qui reste servi à l'auteur seul (aperçu marqué « NE PAS ENVOYER », page Historique, version interne de
l'export) n'est pas une sortie.

R1.1 : **une seule règle** pour tout ce qui part chez un client.

- ``COLONNES_INTERDITES`` : colonnes jamais livrées (noms, numéro RPPS, e-mails, spécialités individuelles, ancien
  cabinet hors veille clients, dernière présence, statut « détachée », contexte d'exercice, textes libres de parcours),
  sous leur nom technique, dans le fichier client (``fichier.COLUMNS``) comme dans l'export des mouvements.
- ``VOCABULAIRE_BANNI`` : mots qu'aucun livrable n'emploie (« n'exerce plus », « sûr »…).
- ``est_mobile`` : un numéro mobile n'est jamais livré (R1.4 l'applique aux téléphones).
- ``SORTIES`` : registre de toutes les sorties destinées à un client, avec leur état. ``tests/test_conformite.py``
  vérifie chacune : une sortie « contrôlée » passe les règles, une sortie « suspendue » refuse de produire autre chose
  qu'un aperçu. Une nouvelle sortie client s'inscrit ici, sinon le test échoue.

D18 (22/12/2026, dossier v5.6) : une fois la page d'information publiée, les cabinets individuels et de groupe sont
livrés avec le nom d'exercice de leurs praticiens (``AUTORISEES_D18``) ; numéro RPPS, e-mails, mobiles, parcours et
ancien cabinet restent interdits.

Depuis R4 : le fichier de zone ne livre que les structures livrables (R4.6), par une commande inscrite au journal
(R4.7) ; la version client de l'export des mouvements est remplacée par les signaux de structures. Depuis D17 (phase de test)
la page de bon usage n'est plus exigée : sans elle, le courriel du vendeur sert de contact (``obligations.contact``).
"""

from __future__ import annotations

import re
from typing import Iterable

SUSPENDU = ("suspendu depuis la v5.3 (21/12/2026) : aucun nom de praticien ne sort de l'outil "
            "(plans/plan-conformite-rgpd-v5.md, R0.2)")
SUSPENDU_R4 = ("suspendu depuis la v5.3 (21/12/2026) jusqu'aux signaux de structures et aux indices par commune "
               "(plans/plan-conformite-rgpd-v5.md, R1.1 et R4) : il livre encore des noms de praticiens")
PAR_COMMANDE = ("livré seulement par une commande (interface ou API : POST /v1/commandes/{id}/produire), inscrite "
                "ligne par ligne au journal des livraisons (v5.3, R4.7)")
APERCU = ("Aperçu interne pour vérification : NE PAS ENVOYER. Depuis la v5.3, ce document contient des données qui ne "
          "sortent plus de l'outil (noms de praticiens, cabinets individuels).")


class SortieSuspendue(RuntimeError):
    """Une sortie nominative arrêtée par la v5.3."""


def production() -> bool:
    """Mode production (``PROSPECTION_MODE=production``, plan R15) : aucune sortie interne n'y est permise."""
    import os

    return os.environ.get("PROSPECTION_MODE", "").strip().lower() == "production"


class LivraisonRefusee(ValueError):
    """Une sortie client qui enfreint les règles de livraison (colonne, mot ou nom interdits)."""


def suspendre(quoi: str, motif: str = SUSPENDU) -> None:
    """Refuse la sortie ``quoi`` (« l'extrait gratuit de 20 lignes ») avec le motif commun."""
    raise SortieSuspendue(f"{quoi} : {motif}")


# --- colonnes --------------------------------------------------------------------------------------------------------

_NOMS = "nom ou numéro d'un praticien"
_EMAIL = "e-mail du registre (non stocké depuis la v5.3)"
_PARCOURS = "parcours d'une personne"
COLONNES_INTERDITES: dict[str, str] = {
    # noms et identifiants de praticiens
    "praticien": _NOMS, "praticien_concerne": _NOMS, "praticiens": _NOMS, "qui": _NOMS, "rpps": _NOMS,
    "phrase": "phrase qui nomme le praticien",
    "detail": "texte libre du registre « Nom (RPPS n) : … »",
    # e-mails
    "email": _EMAIL, "source_email": _EMAIL, "email_rpps": _EMAIL, "email_mx_ok": _EMAIL, "a_email": _EMAIL,
    # informations individuelles
    "specialites": "spécialités individuelles",
    "contexte_exercice": _PARCOURS,
    "derniere_presence_rpps": _PARCOURS,
    "statut_structure": "statut « détachée » : parcours d'une personne",
    # ancien cabinet : veille clients seulement (R3)
    "ancien_cabinet": "ancien cabinet : veille clients seulement",
    "telephone_ancien_cabinet": "ancien cabinet : veille clients seulement",
    "telephone_ancien_cabinet_info": "ancien cabinet : veille clients seulement",
    "telephone_ancien_cabinet_source": "ancien cabinet : veille clients seulement",
    # interne
    "opposition": "liste d'opposition : interne",
    "ameli": "avis de l'annuaire Ameli : non livré",
}


# D18 (22/12/2026) : noms d'exercice des praticiens d'un cabinet, livrés une fois la page d'information publiée
AUTORISEES_D18 = ("praticiens",)


def colonnes_interdites(codes: Iterable[str]) -> list[str]:
    """Colonnes de ``codes`` qu'aucun livrable ne contient, avec leur motif (« rpps : nom ou numéro d'un praticien »).
    Avec D18 (``obligations.individuels_livres``), « praticiens » est permise."""
    from . import obligations

    ok = set(AUTORISEES_D18) if obligations.individuels_livres() else set()
    return [f"{c} : {COLONNES_INTERDITES[c]}" for c in codes if c in COLONNES_INTERDITES and c not in ok]


# --- vocabulaire -----------------------------------------------------------------------------------------------------

VOCABULAIRE_BANNI = ("n'exerce plus", "reste salarié", "le retrouver à", "détachée", "dernière présence RPPS", "sûr",
                     "certifié CNIL")
_BANNI = re.compile("|".join(rf"(?<!\w){re.escape(m).replace(chr(39), '[’' + chr(39) + ']')}(?!\w)"
                             for m in VOCABULAIRE_BANNI), re.IGNORECASE)
# « sûr » banni, pas « sûrement » ni « assurer » : la frontière de mot le garantit ; « bien sûr » reste interdit


def mots_bannis(texte: str) -> list[str]:
    """Mots de ``VOCABULAIRE_BANNI`` présents dans ``texte`` (casse et apostrophe ignorées)."""
    return sorted({m.group(0).lower() for m in _BANNI.finditer(texte or "")})


# --- téléphones ------------------------------------------------------------------------------------------------------

def est_mobile(numero: str | None) -> bool:
    """Numéro mobile (libphonenumber, France et outre-mer) : jamais livré (D5). « fixe ou mobile » ne l'est pas."""
    from .enrich.phones import normalise

    return normalise(numero)[2] == "mobile"


# --- contrôle d'une sortie -------------------------------------------------------------------------------------------

NUMERO_SEUL = re.compile(r"^\s*\+?[\d][\d\s.]{8,16}\d\s*$")


def problemes(textes: Iterable[str], *, colonnes: Iterable[str] = (), noms: Iterable[str] = ()) -> list[str]:
    """Ce qui interdit de livrer : colonnes interdites, mots bannis, cellule qui n'est qu'un numéro mobile (quelle que
    soit la colonne), et noms de ``noms`` (praticiens connus, par exemple ceux du jeu de test) cités dans ``textes``."""
    out = colonnes_interdites(colonnes)
    noms = [n for n in noms if n and len(n) >= 3]
    motif_noms = re.compile("|".join(rf"(?<!\w){re.escape(n)}(?!\w)" for n in noms), re.IGNORECASE) if noms else None
    for t in textes:
        if not isinstance(t, str) or not t:
            continue
        out += [f"mot banni « {m} » : {t[:80]}" for m in mots_bannis(t)]
        if NUMERO_SEUL.match(t) and est_mobile(t):           # filet : une cellule qui n'est qu'un numéro mobile
            out.append(f"numéro mobile : {t}")
        if motif_noms and (m := motif_noms.search(t)):
            out.append(f"nom de praticien « {m.group(0)} » : {t[:80]}")
    return out


def controler(textes: Iterable[str], *, colonnes: Iterable[str] = (), noms: Iterable[str] = (), quoi: str = "") -> None:
    """Lève ``LivraisonRefusee`` si ``problemes`` en trouve."""
    if p := problemes(textes, colonnes=colonnes, noms=noms):
        raise LivraisonRefusee(f"{quoi or 'sortie'} : " + " ; ".join(p[:10]) + (f" (+{len(p) - 10})" if len(p) > 10 else ""))


def textes_xlsx(path) -> list[str]:
    """Toutes les cellules texte d'un classeur, propriétés comprises (pour ``problemes``)."""
    from openpyxl import load_workbook

    wb = load_workbook(path, read_only=True)
    out = [str(v) for v in (wb.properties.title, wb.properties.subject, wb.properties.description) if v]
    for ws in wb.worksheets:
        out += [v for row in ws.iter_rows(values_only=True) for v in row if isinstance(v, str)]
    return out


# --- registre des sorties client --------------------------------------------------------------------------------------

CONTROLEE, SUSPENDUE = "contrôlée", "suspendue"
SORTIES: dict[str, tuple[str, str]] = {
    "premier_courriel": (CONTROLEE, "courriel.premier_courriel : premier contact d'un labo (comptes seulement)"),
    "linkedin": (CONTROLEE, "linkedin : invitation, message après acceptation, relance (comptes seulement)"),
    "presentation": (CONTROLEE, "presentation.preparer : dossier labo (1-linkedin, 1-premier-message)"),
    "resume_zone": (CONTROLEE, "presentation.resume : portrait et textes de la page Historique (GET /v1/portrait)"),
    "message_test": (CONTROLEE, "message_test.preparer : 5 signaux livrables à juger, courriel et LinkedIn (structures et "
                                "adresses, jamais le champ praticiens ; GET /v1/message-test)"),
    "portrait": (CONTROLEE, "portrait.calculer / ecrire_pdf : portrait chiffré de zone (PDF, CLI, dossier de présentation)"),
    "signaux": (CONTROLEE, "export_signaux.exporter : signaux de structures et indices par commune (profils Terrain, "
                           "Complet ; GET /v1/signaux/export, CLI signaux)"),
    "rapport_zone": (CONTROLEE, "rapport_zone.produire : rapport de zone mensuel (PDF et classeur en comptes seulement ; "
                                "pour un client, signaux du mois par export_signaux.livrer, R5)"),
    "alertes_concurrents": (CONTROLEE, "concurrents.exporter : alertes concurrents de la zone (labos en société fermés, "
                                       "annonces BODACC au libellé neutre ; labos en nom propre en indices ; R7.2)"),
    "offre": (CONTROLEE, "demo.offre : fiche d'offre Essentiel / Pro du dossier de démonstration, avec les chiffres de la "
                         "zone (comptes seulement ; D17)"),
    "newsletter": (CONTROLEE, "newsletter.produire / flash : brouillons de la newsletter mensuelle et des flashs (chiffres "
                              "agrégés, aucun nom ni commune ; envoi par l'auteur depuis un outil hébergé dans l'UE ; R8)"),
    "tournees": (CONTROLEE, "tournees.produire : planificateur de tournées de visite d'une zone (cabinets du fichier de zone, "
                            "mêmes règles ; D18.8, Pro ; CLI tournees)"),
    "page_information": (CONTROLEE, "information.produire : page publique « Réglementation et bon usage des données » et "
                                    "déclaration data.gouv.fr (D18 ; publiée par l'auteur, jamais par l'outil)"),
    "relances": (CONTROLEE, "relances / appels / sms : brouillons de relance d'un labo"),
    "audit_clients": (CONTROLEE, "sous_traitance.auditer / veiller : audit et alertes du fichier clients d'un labo (art. 28) ; "
                                 "seuls les noms fournis par le labo y figurent (D6) ; avec D18, part par commune et cabinets "
                                 "non clients (données élémentaires publiées)"),
    "extrait_gratuit": (SUSPENDUE, "vente.gratuit : extrait de 20 lignes (aperçu seulement, R0.2)"),
    "fichier_client": (CONTROLEE, "segment.produire : fichier d'une commande (structures livrables, filigrane du client, "
                                  "journal ligne par ligne, R4.6 et R4.7)"),
    "export_mouvements_client": (SUSPENDUE, "export_mouvements.exporter, version client (aperçu seulement) : remplacée "
                                            "par l'export des signaux ; profil Interne refusé pour un client (R4.5)"),
}

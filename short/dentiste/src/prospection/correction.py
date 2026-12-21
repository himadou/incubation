"""Enchaînement de la correction gratuite et choix de la valeur livrée par champ (§3.4).

``run()`` exécute les étapes sur le périmètre préparé (``perimetre.prepare``) ;
``resolve()`` choisit, pour chaque structure, le téléphone, l'e-mail et le SIRET livrés, avec leur
source, parmi les valeurs d'origine RPPS et les valeurs de ``enrichissement``.

Priorité : valeur RPPS de la structure, puis propagée depuis le même site, puis FINESS, puis
API Recherche d'entreprises, puis annuaire santé Ameli (téléphone), puis vérification manuelle
(``enrich/manuel.py``, confiance B). Une invalidation manuelle retire la valeur visée à l'étape « manuel ». Avec ``validation``, un téléphone invalide, un e-mail mal formé,
MSSanté ou sans MX, un SIRET qui n'a pas 14 chiffres ne sont pas livrés.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import duckdb

from .dedup import group_sites, propagate_contacts
from .enrich import ameli as ameli_enrich
from .enrich import ensure_table, phones, reset
from .enrich import finess as finess_enrich
from .enrich import manuel as manuel_enrich
from .enrich import siret as siret_enrich
from .perimetre import Perimetre

log = logging.getLogger(__name__)

PRIORITE = {"origine": 0, "propagation": 1, "finess": 2, siret_enrich.METHODE: 3, ameli_enrich.METHODE: 4,
            manuel_enrich.METHODE: 5}


@dataclass(frozen=True)
class Etape:
    code: str
    libelle: str
    methodes: frozenset[str]
    validation: bool


ETAPES = (
    Etape("rpps", "RPPS brut (valeurs de la structure)", frozenset({"origine"}), False),
    Etape("site", "+ regroupement par site et propagation", frozenset({"origine", "propagation"}), False),
    Etape("controle", "+ contrôle (téléphone E.164, e-mail : syntaxe, MSSanté, MX)",
          frozenset({"origine", "propagation"}), True),
    Etape("siret", "+ SIRET par l'API Recherche d'entreprises",
          frozenset({"origine", "propagation", siret_enrich.METHODE}), True),
    Etape("finess", "+ FINESS (centres de santé)",
          frozenset({"origine", "propagation", siret_enrich.METHODE, "finess"}), True),
    Etape("ameli", "+ annuaire santé Ameli (téléphone)",
          frozenset({"origine", "propagation", siret_enrich.METHODE, "finess", ameli_enrich.METHODE}), True),
    Etape("manuel", "+ vérification manuelle (confiance B)",
          frozenset({"origine", "propagation", siret_enrich.METHODE, "finess", ameli_enrich.METHODE,
                     manuel_enrich.METHODE}), True),
)
COMPLET = ETAPES[-1]


def run(pr: Perimetre, *, departements: list[str] | None = None, network: bool = True,
        siret: bool = True) -> dict:
    """Toutes les étapes de correction ; ``departements`` limite les appels à l'API SIRET."""
    con = pr.con
    reset(con)
    group_sites(con)
    stats = {"propagation": propagate_contacts(con, pr.snapshot)}
    if siret:
        stats["siret"] = siret_enrich.enrich(con, departements=departements, network=network)
    else:
        con.execute("CREATE OR REPLACE TABLE siret_essais (id_structure VARCHAR, motif VARCHAR, siret VARCHAR, "
                    "requetes INTEGER)")
    finess_enrich.reset_gestionnaires(con)
    manuel_enrich.reset(con)
    try:
        stats["finess"], pr.sources["FINESS"], pr.sources["FINESS_libelle"] = finess_enrich.enrich(con)
    except FileNotFoundError as exc:
        log.warning("%s", exc)
    try:
        stats["ameli"], pr.sources["Ameli"] = ameli_enrich.enrich(con)
    except FileNotFoundError as exc:
        log.warning("%s", exc)
    stats["manuel"] = manuel_enrich.enrich(con)
    phones.check_table(con, """
        SELECT telephone_rpps FROM structures UNION SELECT valeur FROM enrichissement WHERE champ = 'telephone'
        UNION SELECT telephone_gestionnaire FROM centre_gestionnaire
    """)
    # v5.3 (R1.5) : plus d'e-mail ni de contrôle MX (enrich/email.py n'est plus appelé)
    return stats


def resolve(pr: Perimetre, etape: Etape = COMPLET, table: str = "contacts", *, mobiles: bool = False) -> str:
    """Table ``table`` : une ligne par structure avec téléphone, e-mail, SIRET livrés et leurs sources.

    v5.3 (R1.4, D5) : un numéro mobile n'est jamais livré, quelle que soit la source ; le meilleur numéro fixe restant
    le remplace, sinon rien, et ``mobile_retire`` le dit (« numéro mobile non transmis »). ``mobiles`` : garder les
    mobiles, pour les seules mesures (``mesure.py``) comparables à la phase A ; jamais pour une livraison."""
    con = pr.con
    ensure_table(con)
    methodes = ", ".join(f"'{m}'" for m in sorted(etape.methodes))
    prio = " ".join(f"WHEN '{m}' THEN {p}" for m, p in PRIORITE.items())
    # structure détachée (perimetre.ajouter_detachees) : valeurs de sa dernière extraction, pas de la courante
    colonnes = {r[0] for r in con.execute("DESCRIBE structures").fetchall()}
    jour_rpps = (f"coalesce(derniere_presence_rpps, DATE '{pr.snapshot}')" if "derniere_presence_rpps" in colonnes
                 else f"DATE '{pr.snapshot}'")
    source_rpps = f"'RPPS – extraction du ' || strftime({jour_rpps}, '%d/%m/%Y')"
    tel_val = "t.e164" if etape.validation else "c.valeur"
    tel_ok = "coalesce(t.valide, false)" if etape.validation else "true"
    siret_ok = "regexp_matches(c.valeur, '^[0-9]{14}$')" if etape.validation else "true"
    sans_mobile = "true" if mobiles else "coalesce(t.type, '') <> 'mobile'"
    invalide = "false"
    if manuel_enrich.METHODE in etape.methodes:
        con.execute("CREATE TABLE IF NOT EXISTS manuel_invalides (id_structure VARCHAR, champ VARCHAR, cle VARCHAR)")
        invalide = """EXISTS (SELECT 1 FROM manuel_invalides i WHERE i.id_structure = c.id_structure
                    AND i.champ = c.champ AND (i.cle = '' OR i.cle = CASE c.champ
                        WHEN 'telephone' THEN right(regexp_replace(c.valeur, '[^0-9]', '', 'g'), 9)
                        ELSE lower(trim(c.valeur)) END))"""
    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        WITH cand AS (
            SELECT id_structure, 'telephone' AS champ, telephone_rpps AS valeur, {source_rpps} AS source,
                   'origine' AS methode, {jour_rpps} AS date_verification, 'A' AS confiance
            FROM structures WHERE telephone_rpps IS NOT NULL
            UNION ALL
            SELECT id_structure, 'siret', replace(siret_rpps, ' ', ''), {source_rpps}, 'origine', {jour_rpps}, 'A'
            FROM structures WHERE siret_rpps IS NOT NULL
            UNION ALL
            SELECT id_structure, champ, valeur, source, methode, date_verification, confiance
            FROM enrichissement WHERE champ <> 'email'      -- v5.3 (R1.5) : aucun e-mail livré
        ), ok AS (
            SELECT c.*,
                   CASE c.champ WHEN 'telephone' THEN {tel_val} ELSE c.valeur END AS livre,
                   NULL::BOOLEAN AS mx_ok,
                   CASE c.methode {prio} ELSE 9 END AS priorite
            FROM cand c
            LEFT JOIN tel_check t ON c.champ = 'telephone' AND t.valeur = c.valeur
            WHERE c.methode IN ({methodes}) AND NOT {invalide}
              AND CASE c.champ WHEN 'telephone' THEN {tel_ok} AND {sans_mobile} ELSE {siret_ok} END
        ), mobile AS (
            SELECT DISTINCT c.id_structure FROM cand c JOIN tel_check t ON t.valeur = c.valeur
            WHERE c.champ = 'telephone' AND t.type = 'mobile' AND c.methode IN ({methodes}) AND NOT {invalide}
        ), best AS (
            SELECT * FROM ok
            QUALIFY row_number() OVER (PARTITION BY id_structure, champ ORDER BY priorite, livre) = 1
        )
        SELECT s.id_structure,
               t.livre AS telephone, t.source AS source_telephone, t.date_verification AS date_telephone,
               t.confiance AS confiance_telephone, t.methode AS methode_telephone,
               m.livre AS email, m.source AS source_email, m.mx_ok AS email_mx_ok,
               m.date_verification AS date_email, m.confiance AS confiance_email, m.methode AS methode_email,
               r.livre AS siret, r.source AS source_siret, r.methode AS methode_siret,
               CASE WHEN t.livre IS NULL AND m.livre IS NULL THEN NULL
                    ELSE least(coalesce(t.confiance, 'Z'), coalesce(m.confiance, 'Z')) END AS confiance_contact,
               greatest(t.date_verification, m.date_verification) AS date_verification_contact,
               {'false' if mobiles else 't.livre IS NULL AND mo.id_structure IS NOT NULL'} AS mobile_retire
        FROM structures s
        LEFT JOIN mobile mo ON mo.id_structure = s.id_structure
        LEFT JOIN best t ON t.id_structure = s.id_structure AND t.champ = 'telephone'
        LEFT JOIN best m ON m.id_structure = s.id_structure AND m.champ = 'email'
        LEFT JOIN best r ON r.id_structure = s.id_structure AND r.champ = 'siret'
    """)
    return table

"""Téléphones depuis l'annuaire santé Ameli (CNAM), pour les structures sans téléphone RPPS.

Le fichier Ameli n'a pas de numéro RPPS : un praticien de la structure est retrouvé par
**nom + premier prénom + code postal**, puis la ligne Ameli n'est retenue que si son adresse
concorde avec celle de la structure (même numéro de voie quand les deux en ont un, nom de voie
proche : règle de ``siret.address_match``). Une structure qui reçoit plusieurs numéros
différents n'en reçoit aucun. Centres de santé : jointure sur le numéro FINESS (fichier CDS).

Chaque tentative est notée dans ``ameli_essais`` (motif : accepté, praticien absent d'Ameli,
sans téléphone, adresse discordante, plusieurs numéros). Les valeurs acceptées sont ensuite
propagées dans le même site par lien strict (``lien_id``) quand le site n'a qu'un numéro.
Confiance A (source officielle). Les colonnes ``*_rpps`` ne sont jamais modifiées.
"""

from __future__ import annotations

import re

import duckdb

from ..export import date_courte
from ..ingest import ameli
from . import add_rows, ensure_table
from .siret import _plain, address_match

METHODE = "ameli"
SOURCE = "Annuaire santé Ameli (CNAM)"

MOTIFS = ("accepté", "praticien absent d'Ameli", "sans téléphone dans Ameli", "adresse discordante",
          "plusieurs numéros")


def _digits(tel: str | None) -> str:
    return re.sub(r"\D", "", tel or "")


def _prenom(text: str | None) -> str:
    tokens = _plain(text or "").split()
    return tokens[0] if tokens else ""


def choose(praticiens: list[tuple[str, str]], adresse: str | None, code_postal: str | None,
           index: dict[tuple[str, str], list[tuple]]) -> tuple[str | None, str]:
    """(téléphone retenu ou None, motif) pour une structure.

    ``index`` : (nom normalisé, code postal) -> lignes Ameli (prénom, téléphone, voie).
    """
    trouve = avec_tel = False
    numeros: dict[str, str] = {}
    for prenom, nom in praticiens:
        for a_prenom, tel, voie in index.get((_plain(nom), code_postal or ""), []):
            if _prenom(a_prenom) != _prenom(prenom):
                continue
            trouve = True
            if not _digits(tel):
                continue
            avec_tel = True
            if address_match(adresse, voie, code_postal):
                numeros.setdefault(_digits(tel), tel)
    if len(numeros) == 1:
        return next(iter(numeros.values())), "accepté"
    if numeros:
        return None, "plusieurs numéros"
    if not trouve:
        return None, "praticien absent d'Ameli"
    if not avec_tel:
        return None, "sans téléphone dans Ameli"
    return None, "adresse discordante"


def _index(con: duckdb.DuckDBPyConnection, table: str) -> dict[tuple[str, str], list[tuple]]:
    index: dict[tuple[str, str], list[tuple]] = {}
    for nom, prenom, tel, voie, cp in con.execute(
        f"SELECT nom, prenom, telephone, voie, trim(code_postal) FROM {table}"
    ).fetchall():
        index.setdefault((_plain(nom), cp or ""), []).append((prenom, tel, voie))
    return index


def _centres(con: duckdb.DuckDBPyConnection, table: str, cds: str) -> dict[str, tuple[str | None, str]]:
    """id_structure -> (téléphone, motif) pour les centres sans téléphone RPPS, par numéro FINESS."""
    rows = con.execute(f"""
        SELECT s.id_structure, c.telephone, coalesce(c.specialite ILIKE '%dentiste%', false) AS dentaire
        FROM {table} s LEFT JOIN {cds} c ON c.finess = s.finess_site
        WHERE s.est_centre AND s.telephone_rpps IS NULL AND s.finess_site IS NOT NULL
          AND s.id_structure NOT IN (SELECT id_structure FROM enrichissement WHERE champ = 'telephone')
    """).fetchall()
    par: dict[str, list[tuple[str, bool]]] = {}
    for sid, tel, dentaire in rows:
        par.setdefault(sid, [])
        if _digits(tel):
            par[sid].append((tel, dentaire))
    out = {}
    for sid, tels in par.items():
        dentaires = [t for t, d in tels if d]
        choix = {_digits(t): t for t in (dentaires or [t for t, _ in tels])}
        if len(choix) == 1:
            out[sid] = (next(iter(choix.values())), "accepté")
        elif choix:
            out[sid] = (None, "plusieurs numéros")
        else:
            out[sid] = (None, "sans téléphone dans Ameli")
    return out


def _propagate(con: duckdb.DuckDBPyConnection, table: str, groupes: str, source: str, day: str) -> int:
    """Numéro Ameli propagé aux structures sans téléphone du même lien strict, si le lien n'a qu'un numéro."""
    rows = con.execute(f"""
        WITH tel AS (
            SELECT id_structure, regexp_replace(telephone_rpps, '[^0-9]', '', 'g') AS cle, telephone_rpps AS valeur
            FROM {table} WHERE telephone_rpps IS NOT NULL
            UNION ALL
            SELECT id_structure, regexp_replace(valeur, '[^0-9]', '', 'g'), valeur
            FROM enrichissement WHERE champ = 'telephone'
        ), lien AS (
            SELECT g.lien_id, any_value(t.valeur) AS valeur, min(t.id_structure) AS depuis,
                   bool_or(e.id_structure IS NOT NULL) AS a_ameli
            FROM tel t JOIN {groupes} g USING (id_structure)
            LEFT JOIN (SELECT id_structure FROM enrichissement WHERE methode = '{METHODE}') e USING (id_structure)
            WHERE t.cle <> ''
            GROUP BY g.lien_id HAVING count(DISTINCT t.cle) = 1
        )
        SELECT g.id_structure, 'telephone', l.valeur, ? || ' – même site (' || l.depuis || ')',
               '{METHODE}', DATE '{day}', 'A'
        FROM {groupes} g JOIN lien l USING (lien_id)
        WHERE l.a_ameli AND g.id_structure NOT IN (SELECT id_structure FROM tel)
    """, [source]).fetchall()
    return add_rows(con, rows)


def enrich(con: duckdb.DuckDBPyConnection, *, table: str = "structures",
           groupes: str = "groupes") -> tuple[dict[str, int], str]:
    """Ajoute les téléphones Ameli ; renvoie (comptes par motif, date de publication du fichier PS)."""
    ensure_table(con)
    ps, day = ameli.load_ps(con)
    source = f"{SOURCE} – extraction du {date_courte(day)}"
    index = _index(con, ps)
    essais: list[tuple] = []
    for sid, adresse, cp, praticiens in con.execute(f"""
        SELECT id_structure, adresse, code_postal, praticiens_liste
        FROM {table} WHERE telephone_rpps IS NULL AND NOT est_centre
          AND id_structure NOT IN (SELECT id_structure FROM enrichissement WHERE champ = 'telephone')
    """).fetchall():
        tel, motif = choose([(p["prenom"], p["nom"]) for p in praticiens or []], adresse, cp, index)
        essais.append((sid, motif, tel))
    try:
        cds, _ = ameli.load_cds(con)
        essais += [(sid, motif, tel) for sid, (tel, motif) in _centres(con, table, cds).items()]
    except FileNotFoundError:
        pass
    con.execute("CREATE OR REPLACE TABLE ameli_essais (id_structure VARCHAR, motif VARCHAR, telephone VARCHAR)")
    if essais:
        con.executemany("INSERT INTO ameli_essais VALUES (?, ?, ?)", essais)
    counts = {m: sum(1 for e in essais if e[1] == m) for m in MOTIFS}
    counts["telephone"] = add_rows(con, [(sid, "telephone", tel, source, METHODE, day, "A")
                                         for sid, motif, tel in essais if motif == "accepté"])
    counts["propagation"] = _propagate(con, table, groupes, source, day)
    return counts, day

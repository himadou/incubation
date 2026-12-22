"""Téléphone d'un signal Sirene retrouvé à la même adresse dans l'annuaire santé Ameli (option B, 22/12/2026).

Le flux Sirene ne donne aucun numéro. Pour un signal Sirene (société créée, nouveau site, centre ouvert), on cherche
dans le dernier fichier Ameli archivé (dentistes et centres de santé) les fiches **du même code postal et du même
numéro de voie**, nom de voie proche (``siret.address_match``). Le numéro est livré seulement si ces fiches donnent
**un seul numéro fixe** (règle prudente, **hypothèse**) :

- aucune fiche à l'adresse, plusieurs fixes différents, ou seulement des mobiles : pas de numéro ;
- un mobile n'est jamais livré (D5), ni un numéro sous opposition ;
- aucun nom n'est lu ni livré : seuls l'adresse et le numéro servent ;
- la fiabilité du signal ne change pas (« à confirmer ») ; ``telephone_info`` dit que la ligne est celle du cabinet
  inscrit à cette adresse, qui peut être un autre cabinet du même immeuble.

Mesure du 22/12/2026 (Ameli du 21/12/2026, 121 signaux Sirene en France) : 52 avec un seul fixe, 5 avec plusieurs
fixes, 3 avec seulement des mobiles, 61 sans fiche à l'adresse.
"""

from __future__ import annotations

import logging
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Iterable

from .enrich.phones import national, normalise
from .enrich.siret import address_match, split_address
from .ingest import ameli as ameli_ingest

log = logging.getLogger(__name__)

SOURCE = "Annuaire santé Ameli (même adresse)"
INFO = ("ligne du cabinet dentaire inscrit à cette adresse dans l'annuaire Ameli : la nouvelle société peut être un "
        "autre cabinet du même immeuble")
TROUVE = "un seul numéro fixe à l'adresse"
MOTIFS = (TROUVE, "aucune fiche Ameli à l'adresse", "plusieurs numéros fixes à l'adresse",
          "seulement des numéros mobiles à l'adresse", "numéro sous opposition", "adresse sans numéro de voie")

Index = dict[str, list[tuple[str | None, str]]]     # {code postal : [(voie, téléphone)]}


def dernier() -> str | None:
    """Jour du dernier fichier Ameli archivé (remplacé dans les tests : jamais l'archive réelle)."""
    jours = [p.name for p in ameli_ingest.snapshots()]
    return jours[-1] if jours else None


@lru_cache(maxsize=2)
def _index(jour: str, modifie: int) -> Index:
    import duckdb

    racine = ameli_ingest.RAW_DIR / "ameli"
    con = duckdb.connect()
    try:
        ameli_ingest.load_ps(con, racine / jour)
        lignes = con.execute("SELECT voie, code_postal, telephone FROM ameli_ps WHERE telephone IS NOT NULL").fetchall()
        cds = [p for p in ameli_ingest.snapshots(ameli_ingest.CDS) if p.name <= jour]
        if cds:
            ameli_ingest.load_cds(con, cds[-1])
            lignes += con.execute("SELECT voie, code_postal, telephone FROM ameli_cds "
                                  "WHERE telephone IS NOT NULL").fetchall()
    finally:
        con.close()
    return construire_index(lignes)


def construire_index(lignes: Iterable[tuple[str | None, str | None, str | None]]) -> Index:
    """Index à partir de lignes (voie, code postal, téléphone)."""
    idx: Index = defaultdict(list)
    for voie, cp, tel in lignes:
        if cp and tel:
            idx[cp.strip()].append((voie, tel))
    return dict(idx)


def charger() -> Index:
    """Index du dernier fichier Ameli archivé ({} s'il n'y en a pas ou s'il est illisible : jamais d'erreur)."""
    jour = dernier()
    if not jour:
        return {}
    try:
        modifie = (ameli_ingest.RAW_DIR / "ameli" / jour / f"{ameli_ingest.PS}.gz").stat().st_mtime_ns
        return _index(jour, modifie)
    except (FileNotFoundError, KeyError) as exc:
        log.warning("Téléphones des signaux Sirene sans Ameli : %s", exc)
        return {}


def cle(numero: str | None) -> str | None:
    """Neuf derniers chiffres (comme ``opposition.cle_telephone``)."""
    chiffres = "".join(ch for ch in str(numero or "") if ch.isdigit())
    return chiffres[-9:] or None


def trouver(adresse: str | None, code_postal: str | None, index: Index,
            opposes: set[str] = frozenset()) -> tuple[str | None, str]:
    """(numéro lisible ou None, motif parmi ``MOTIFS``)."""
    num, _ = split_address(adresse)
    if not num or not code_postal:
        return None, "adresse sans numéro de voie"
    numeros: dict[str, str] = {}
    for voie, tel in index.get(code_postal.strip(), ()):
        n2, _ = split_address(voie, code_postal)
        if n2 == num and address_match(adresse, voie, code_postal):
            e164, valide, type_ = normalise(tel)
            if valide:
                numeros[e164] = type_
    if not numeros:
        return None, "aucune fiche Ameli à l'adresse"
    fixes = [e for e, t in numeros.items() if t != "mobile"]
    if not fixes:
        return None, "seulement des numéros mobiles à l'adresse"
    if len(fixes) > 1:
        return None, "plusieurs numéros fixes à l'adresse"
    if cle(fixes[0]) in opposes:
        return None, "numéro sous opposition"
    return national(fixes[0]), TROUVE


def completer(signaux_: list[dict], *, index: Index | None = None, opposes: set[str] = frozenset()) -> Counter:
    """Ajoute le numéro aux signaux Sirene sans téléphone (en place) ; renvoie les motifs comptés (« Sirene : téléphone Ameli, … », lus par ``mesure_signaux``)."""
    from .signaux import SOURCE_SIRENE

    index = charger() if index is None else index
    motifs: Counter = Counter()
    if not index:
        return motifs
    for s in signaux_:
        if s.get("source") != SOURCE_SIRENE or s.get("telephone"):
            continue
        tel, motif = trouver(s.get("adresse"), s.get("code_postal"), index, opposes)
        motifs[f"Sirene : téléphone Ameli, {motif} (information)"] += 1
        if tel:
            s.update(telephone=tel, telephone_source=SOURCE, telephone_info=INFO)
    return motifs

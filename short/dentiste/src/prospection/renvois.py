"""Renvois à une colonne dans les textes lus par un labo : Guide, Lisez-moi (plans/plan-export-terrain.md, lot 1).

Un texte ne doit jamais renvoyer à une colonne absente du fichier livré, et il la nomme par son libellé affiché. Les
textes sont donc écrits avec deux marques :

- ``<code>`` : la colonne ``code``, rendue « libellé » ; elle doit être livrée ;
- ``[avec|sans]`` : la clause ``avec`` si toutes les colonnes qu'elle cite sont livrées, sinon ``sans`` (vide si
  absent). Exemple : ``"appeler le cabinet où il exerçait[ (colonne <ancien_cabinet>)]."``

Sans liste de colonnes (``libelles=None``), toutes sont réputées livrées sous leur nom technique : c'est le texte des
interfaces internes et du fichier client d'avant les profils.
"""

from __future__ import annotations

import re
from typing import Mapping

_CLAUSE = re.compile(r"\[([^\[\]|]*)(?:\|([^\[\]|]*))?\]")
_CODE = re.compile(r"<([a-z_]+)>")


def codes(texte: str) -> set[str]:
    """Colonnes citées par un texte, clauses comprises."""
    return set(_CODE.findall(texte))


def resoudre(texte: str, libelles: Mapping[str, str] | None = None) -> str:
    """Texte rendu pour les colonnes livrées ``libelles`` (code -> libellé affiché). Une colonne citée hors clause et
    non livrée est une erreur de rédaction : ``ValueError``."""
    def present(code: str) -> bool:
        return libelles is None or code in libelles

    def nom(m: re.Match) -> str:
        return f"« {m[1] if libelles is None else libelles[m[1]]} »"

    def clause(m: re.Match) -> str:
        return m[1] if all(present(c) for c in _CODE.findall(m[1])) else (m[2] or "")

    t = _CLAUSE.sub(clause, texte)
    if absents := sorted(c for c in _CODE.findall(t) if not present(c)):
        raise ValueError(f"Renvoi à une colonne non livrée : {', '.join(absents)} ({texte[:60]}…)")
    return _CODE.sub(nom, t)

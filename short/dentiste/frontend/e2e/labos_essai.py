"""Labos fictifs pour le parcours Playwright de la page Recrutement : importés par ``labos.importer`` avec une API
Recherche d'entreprises simulée (aucun appel réseau), dans la base de ``PROSPECTION_DATA_DIR``.

Côte-d'Or : LABO ESSAI CERTAIN (IDCC 0993, 3 à 5 salariés, Dijon), JEAN ESSAI PROTHESE DENTAIRE (entrepreneur
individuel, Beaune), LABO ESSAI OPPOSE (opposé à la diffusion commerciale : ne doit jamais s'afficher).
"""

from __future__ import annotations

import httpx

from prospection import labos, store
from prospection.enrich import siret


def etab(siret_: str, cp: str, commune: str, lat: str, lon: str) -> dict:
    return {"siret": siret_, "code_postal": cp, "commune": commune, "libelle_commune": "ESSAI", "est_siege": True,
            "adresse": f"1 RUE DE L'ESSAI {cp}", "etat_administratif": "A", "latitude": lat, "longitude": lon,
            "tranche_effectif_salarie": "02", "annee_tranche_effectif_salarie": "2024"}


def entreprise(siren: str, nom: str, e: dict, *, idcc=None, tranche="02", ei=False, opposition=False) -> dict:
    return {"siren": siren, "nom_complet": nom, "activite_principale": "32.50A", "nature_juridique": "1000" if ei else "5499",
            "tranche_effectif_salarie": tranche, "annee_tranche_effectif_salarie": "2024", "date_creation": "2012-03-01",
            "etat_administratif": "A", "nombre_etablissements": 1, "nombre_etablissements_ouverts": 1,
            "opposition_diffusion_commerciale": opposition, "categorie_entreprise": "PME",
            "complements": {"liste_idcc": idcc, "est_entrepreneur_individuel": ei}, "siege": e,
            "matching_etablissements": [e]}


IDCC = [entreprise("900000001", "LABO ESSAI CERTAIN", etab("90000000100011", "21000", "21231", "47.322", "5.041"), idcc=["0993"]),
        entreprise("900000003", "LABO ESSAI OPPOSE", etab("90000000300011", "21000", "21231", "47.320", "5.040"),
                   idcc=["0993"], opposition=True)]
NAF = [entreprise("900000002", "JEAN ESSAI PROTHESE DENTAIRE", etab("90000000200011", "21200", "21054", "47.025", "4.838"),
                  tranche="NN", ei=True)]


def repondre(request: httpx.Request) -> httpx.Response:
    p = dict(request.url.params)
    if p.get("activite_principale") == "32.50Y":
        return httpx.Response(400, json={"erreur": "non valide"})
    res = [] if p.get("departement") != "21" else IDCC if p.get("id_convention_collective") else NAF
    return httpx.Response(200, json={"results": res, "page": 1, "total_pages": 1, "total_results": len(res)})


if __name__ == "__main__":
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as cache:
        client = siret.Client(cache_dir=Path(cache), http=httpx.Client(transport=httpx.MockTransport(repondre)),
                              min_interval=0)
        bilan = labos.importer(store.connect(), departements=["21"], client=client, placer=labos.Placement({}))
    print(bilan["entreprises"], "labos fictifs importés")

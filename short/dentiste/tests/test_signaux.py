"""R4.1 à R4.4 : signaux de structures et indices par commune (lignes de mouvements fictives)."""

from datetime import date

import pytest

from prospection import conformite, signaux

from test_conformite import ref_geo  # noqa: F401  (fixture)

LE = date(2026, 12, 21)


def M(n, sous_type, type_structure="société d'exercice", fiabilite="sur", jour="2026-12-01", commune="14258", **k):
    return {"id_mouvement": f"m{n}", "id_structure": f"R{n:014d}", "jour": date.fromisoformat(jour),
            "sous_type": sous_type, "fiabilite": fiabilite, "sirene_avis": None, "opposition": False,
            "type_structure": type_structure, "raison_sociale": f"SELARL STRUCTURE {n}", "enseigne": None,
            "adresse": f"{n} rue de la Gare", "complement_adresse": None, "code_postal": "14700", "commune": "Falaise",
            "code_commune": commune, "departement": "14", "distance_km": 3, "telephone": "02 31 00 00 01",
            "telephone_source": "RPPS", "telephone_info": None, "siret": None,
            "detail": "Dr JEAN FICTIF (RPPS 10000000001) s'installe", "praticien": "JEAN FICTIF", **k}


def test_signaux_livrables_et_libelles():
    rows = [M(1, "reprise", sirene_avis="cree"), M(2, "nouvelle_adresse", "centre de santé", "probable"),
            M(3, "demenage"), M(4, "deuxieme_site"), M(5, "nouveau_praticien"),
            M(6, "adresse_occupee", "cabinet de groupe"),                      # rattaché (livrable)
            M(7, "avec_successeur"), M(8, "contact"), M(9, "arrivee"), M(10, "administratif"),
            M(11, "reprise", fiabilite="a_verifier"), M(12, "reprise", jour="2025-01-01"),
            M(13, "reprise", siret="12345678900011"), M(14, "nouvelle_adresse", telephone="06 12 34 56 78")]
    infos = {f"R{n:014d}": {"nb_praticiens": nb} for n, nb in ((5, 5), (1, 2))}
    r = signaux.construire(rows, natures={"R00000000000006": "livrable"}, structures=infos,
                           diffusion={"12345678900011": "opposition à la diffusion commerciale (Sirene)"}, le=LE)
    par = {s["id_structure"][-2:].lstrip("0"): s for s in r.signaux}
    assert set(par) == {"1", "2", "3", "4", "5", "6", "14"}
    assert par["1"]["signal"] == signaux.NOUVEAU_TITULAIRE and par["1"]["fiabilite"] == signaux.CONFIRME_SIRENE
    assert par["1"]["nb_praticiens"] == "2 à 3"
    assert par["1"]["a_contacter_avant"] == "2027-01-30" and par["1"]["valable_jusqu_au"] == "2027-05-30"
    assert par["2"]["signal"] == signaux.CENTRE_OUVERT and par["2"]["fiabilite"] == signaux.A_CONFIRMER
    assert par["3"]["signal"] == signaux.NOUVELLE_ADRESSE and par["3"]["fiabilite"] == signaux.LU_AU_REGISTRE
    assert par["4"]["signal"] == signaux.NOUVEAU_SITE
    assert par["5"]["signal"] == "La structure compte désormais 4 à 9 praticiens"
    assert par["6"]["signal"] == signaux.NOUVELLE_STRUCTURE
    assert par["14"]["telephone"] is None                                      # mobile jamais livré
    assert r.ecartes["à vérifier (jamais livré)"] == 1 and r.ecartes["durée de conservation dépassée"] == 1
    assert r.ecartes["diffusion Sirene partielle ou opposition commerciale"] == 1
    assert r.ecartes["aucun signal pour ce type d'événement"] == 4
    # R4.2 : libellé neutre, rien de « detail » ni d'un nom de praticien ; vocabulaire autorisé
    textes = [str(v) for s in r.signaux for v in s.values() if v]
    assert conformite.problemes(textes, colonnes=r.signaux[0].keys(), noms=["FICTIF", "10000000001"]) == []
    assert par["1"]["evenement"] == ("Nouveau titulaire dans la structure : SELARL STRUCTURE 1, 1 rue de la Gare, "
                                     "14700 Falaise (registre du 01/12/2026)")


def test_un_signal_par_structure_et_jour():
    a, b = M(1, "deuxieme_site"), M(1, "deuxieme_site")
    b["id_mouvement"] = "autre praticien"
    r = signaux.construire([a, b], natures={}, structures={}, le=LE)
    assert len(r.signaux) == 1 and r.ecartes["même signal pour un autre praticien de la structure"] == 1


def test_indices_par_commune(ref_geo):  # noqa: F811
    rows = ([M(k, "nouvelle_adresse", "cabinet individuel", "probable") for k in range(1, 4)]          # Falaise : 3
            + [M(10, "reprise", "cabinet de groupe", commune="14001"),                                   # sans rattachement
               M(11, "demenage", "cabinet individuel", commune="14002")]                                 # EPCI E1 : 2
            + [M(20, "deuxieme_site", "cabinet individuel", commune="14003", jour="2026-11-10")]          # mois précédent
            + [M(30, "nouveau_praticien", "cabinet individuel"), M(31, "contact", "cabinet individuel"),
               M(32, "reprise", "cabinet individuel", "a_verifier")])
    r = signaux.construire(rows, natures={}, structures={}, le=LE)
    assert r.signaux == []
    dec = [(c.niveau, c.nom, c.libelle) for c in r.indices["2026-12"]]
    assert ("commune", "Falaise", "3") in dec
    assert sorted(r.indices) == ["2026-11", "2026-12"]
    assert [c.libelle for c in r.indices["2026-11"]] == ["moins de 3"]
    assert sum(c.nombre or 0 for c in r.indices["2026-12"]) <= 5
    assert r.ecartes["équipe d'une structure en indice"] == 1


@pytest.mark.parametrize("n, attendu", [(None, None), (1, "1"), (2, "2 à 3"), (3, "2 à 3"), (4, "4 à 9"), (9, "4 à 9"),
                                        (10, "10 et plus"), (42, "10 et plus")])
def test_ordre_de_grandeur(n, attendu):
    assert signaux.ordre_de_grandeur(n) == attendu


def test_fiabilite_livree():
    assert signaux.fiabilite("a_verifier", "cree") is None
    assert signaux.fiabilite("sur", "cree") == signaux.CONFIRME_SIRENE
    assert signaux.fiabilite("sur", None) == signaux.LU_AU_REGISTRE
    assert signaux.fiabilite("probable", None) == signaux.A_CONFIRMER
    assert not any(conformite.mots_bannis(f) for f in signaux.FIABILITES)

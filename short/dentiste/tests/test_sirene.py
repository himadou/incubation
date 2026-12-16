"""Sirene comme confirmation (option A du 15/12/2026) : établissements inventés, aucun appel réseau."""

from __future__ import annotations

import json

import pytest

from prospection import mouvements, sirene
from prospection.sirene import Etablissement

from test_mouvements import batir, par_nom, suite


def E(creation="2026-09-16", etat="A", fermeture=None, adresse="2 rue B", cp="14700"):
    return Etablissement("12345678900011", creation, etat, fermeture, adresse, cp)


@pytest.mark.parametrize("e, sous_type, attendu", [
    (E(), "nouvelle_adresse", ("cree", True, False)),                 # créé 3 mois avant, même adresse : confirmé
    (E(adresse="40 rue Z"), "nouvelle_adresse", ("cree", False, False)),   # autre adresse : information seulement
    (E(creation="2026-12-30"), "reprise", ("cree", True, False)),      # enregistré peu après le RPPS
    (E(creation="2020-01-01"), "demenage", ("ancien", False, False)),
    (E(creation="2026-09-16"), "nouveau_praticien", ("cree", False, False)),   # pas un sous-type confirmable
    (E(etat="F", fermeture="2026-11-30"), "sans_successeur", ("ferme", True, False)),
    (E(), "sans_successeur", ("actif", False, True)),
    (E(etat="F"), "demenage", ("ferme", False, False)),
])
def test_avis(e, sous_type, attendu):
    av = sirene.avis(e, sous_type, "2026-12-11", "2 rue B", "14700")
    assert (av.code, av.confirme, av.doute) == attendu


def test_textes_et_effet():
    assert sirene.avis(E(), "reprise", "2026-12-11", "2 rue B", "14700").texte == "établissement créé le 16/09/2026"
    assert sirene.avis(E(etat="F", fermeture="2026-11-30"), "autre_site", "2026-12-11", None, None).texte == \
        "établissement fermé le 30/11/2026"
    assert sirene.avis(None, "reprise", "2026-12-11", None, None) is None
    confirme, doute = sirene.Avis("cree", "", confirme=True), sirene.Avis("actif", "", doute=True)
    assert sirene.effet(confirme, "probable") == "sur"
    assert sirene.effet(confirme, "a_verifier") == "a_verifier"        # jamais à partir de « à vérifier »
    assert sirene.effet(doute, "sur") == "a_verifier" and sirene.effet(None, "probable") == "probable"


def test_extraire_et_completer(tmp_path, monkeypatch):
    monkeypatch.setattr(sirene, "dossier", lambda: tmp_path)
    reponse = {"results": [{"matching_etablissements": [
        {"siret": "12345678900011", "date_creation": "2026-09-16", "etat_administratif": "A", "date_fermeture": None,
         "adresse": "2 RUE B 14700 FALAISE", "code_postal": "14700"}]}]}
    assert sirene._extraire(reponse, "12345678900011") == E(adresse="2 RUE B")
    assert sirene._extraire(reponse, "99999999900011") is None

    class Client:
        envoyes: list = []
        def __init__(self, **k): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def get(self, url, params):
            Client.envoyes.append(params)
            class R:
                text = json.dumps(reponse)
                def raise_for_status(self): pass
                def json(self): return reponse
            return R()
    import httpx
    monkeypatch.setattr(httpx, "Client", Client)
    monkeypatch.setattr(sirene, "PAR_SECONDE", 10_000)
    assert sirene.completer(["12345678900011", "12345678900011", "abc", None]) == {
        "demandes": 1, "deja": 0, "trouves": 1, "introuvables": 0}
    assert Client.envoyes == [{"q": "12345678900011"}]                  # SIRET seul
    assert sirene.completer(["12345678900011"])["deja"] == 1


def test_confirmation_dans_les_mouvements(tmp_path, monkeypatch):
    """Un déménagement « probable » dont le nouvel établissement Sirene est récent, à la même adresse, passe en « sûr » ;
    un départ encore actif dans Sirene passe en « à vérifier »."""
    batir(tmp_path, monkeypatch, suite(6))
    m = par_nom(mouvements.lister())
    assert m["Dr Denis ROUX"][0]["fiabilite"] == "probable" and m["Dr Bruno DE LA TOUR"][0]["fiabilite"] == "probable"
    # SIRET du registre fictif : 000…0<n> ; un cabinet sans SIRET au registre prendrait celui retrouvé (telephones.sirets)
    etabs = {"00000000000021": E(creation="2026-10-01", adresse="2 rue B"), "00000000000030": E(adresse="5 rue C")}
    monkeypatch.setattr(sirene, "etablissement", lambda s: etabs.get(s))
    m = par_nom(mouvements.lister())
    denis, bruno = m["Dr Denis ROUX"][0], m["Dr Bruno DE LA TOUR"][0]
    assert denis["fiabilite"] == "sur" and denis["sirene_avis"] == "cree" and denis["siret"] == "00000000000021"
    assert "Sirene : établissement créé le 01/10/2026" in denis["detail"]
    assert bruno["fiabilite"] == "a_verifier" and bruno["sirene"] == "établissement encore actif"
    monkeypatch.setattr(mouvements, "SIRENE", False)
    assert par_nom(mouvements.lister())["Dr Denis ROUX"][0]["fiabilite"] == "probable"


def test_depart_sur_seulement_si_sirene_le_dit_ferme(tmp_path, monkeypatch):
    """Décision de l'auteur (16/12/2026) : un départ lu dans le RPPS seul est au plus « probable »."""
    batir(tmp_path, monkeypatch, suite(6))
    chloe = par_nom(mouvements.lister())["Dr Chloe PETIT"][0]
    assert chloe["fiabilite"] == "probable" and chloe["siret"]
    monkeypatch.setattr(sirene, "etablissement",
                        lambda s: E(etat="F", fermeture="2026-11-30") if s == chloe["siret"] else None)
    chloe = par_nom(mouvements.lister())["Dr Chloe PETIT"][0]
    assert chloe["fiabilite"] == "sur" and chloe["sirene_avis"] == "ferme"


@pytest.mark.parametrize("e, attendu", [
    (E(creation="2014-01-06"), sirene.REGLE_CORRECTION),            # déjà là depuis des années : correction
    (E(creation="2025-10-01"), sirene.REGLE_DEMENAGEMENT),          # 14 mois avant le registre : vrai déménagement
    (E(creation="2025-03-01"), None),                               # entre 18 mois et 2 ans : rien
    (E(creation="2014-01-06", adresse="40 rue Z"), None),           # pas à la nouvelle adresse
    (E(creation="2014-01-06", etat="F"), None),
])
def test_arbitrer(e, attendu):
    assert sirene.arbitrer(e, "2026-12-11", "2 rue B", "14700") == attendu


def test_demenagement_douteux_tranche_par_sirene(tmp_path, monkeypatch):
    """Décision de l'auteur (16/12/2026) : un déménagement « à vérifier » (règle d'adresse douteuse) dont
    l'établissement est à la nouvelle adresse depuis plus de 2 ans devient une correction (administratif)."""
    batir(tmp_path, monkeypatch, suite(6))
    douteux = [m for m in mouvements.lister()["mouvements"] if m["sous_type"] == "demenage"
               and m["regle_classement"] in mouvements.DOUTES and m["siret"]]
    assert douteux
    m0 = douteux[0]
    ancien = E(creation="2014-01-06", adresse=m0["adresse"], cp=m0["code_postal"])
    monkeypatch.setattr(sirene, "etablissement", lambda s: ancien if s == m0["siret"] else None)
    ids = {m["id_mouvement"] for m in mouvements.lister()["mouvements"]}
    assert m0["id_mouvement"] not in ids
    adm = next(m for m in mouvements.lister(administratif=True)["mouvements"] if m["id_mouvement"] == m0["id_mouvement"])
    assert adm["categorie"] == "administratif" and adm["regle_classement"] == sirene.REGLE_CORRECTION
    recent = E(creation="2025-10-01", adresse=m0["adresse"], cp=m0["code_postal"])
    monkeypatch.setattr(sirene, "etablissement", lambda s: recent if s == m0["siret"] else None)
    m1 = next(m for m in mouvements.lister()["mouvements"] if m["id_mouvement"] == m0["id_mouvement"])
    assert m1["regle_classement"] == sirene.REGLE_DEMENAGEMENT and m1["fiabilite"] == "probable"

"""R6.1 : flux quotidien Sirene (API Insee simulée). Jamais la vraie clé ni le réseau."""

import gzip
import json
from datetime import date

import httpx
import pytest

from prospection.ingest import sirene_flux


def _etab(siret, jour, cj="5485", diffusion="O"):
    return {"siret": siret, "siren": siret[:9], "dateCreationEtablissement": jour, "statutDiffusionEtablissement":
            diffusion, "dateDernierTraitementEtablissement": f"{jour}T10:00:00.000",
            "adresseEtablissement": {"codePostalEtablissement": "14700"},
            "periodesEtablissement": [{"etatAdministratifEtablissement": "A",
                                       "activitePrincipaleEtablissement": "86.23Z"}],
            "uniteLegale": {"categorieJuridiqueUniteLegale": cj, "denominationUniteLegale": "SELARL FICTIVE",
                            "nomUniteLegale": "DUPONT", "prenom1UniteLegale": "JEAN", "sexeUniteLegale": "M"}}


@pytest.fixture
def api(tmp_path, monkeypatch):
    cle = tmp_path / "cle"
    cle.write_text("cle-de-test\n")
    monkeypatch.setenv("PROSPECTION_CLE_API_SIRENE", str(cle))
    monkeypatch.setattr(sirene_flux, "RAW_DIR", tmp_path / "raw")
    vus = []
    # 18/12 : deux pages ; 19/12 : rien (404) ; 20/12 : une page
    pages = {("2026-12-18", "*"): ([_etab("11111111100011", "2026-12-18"), _etab("22222222200022", "2026-12-18",
                                                                                 "1000")], "C2"),
             ("2026-12-18", "C2"): ([_etab("33333333300033", "2026-12-18", diffusion="P")], "C2"),
             ("2026-12-20", "*"): ([_etab("11111111100011", "2026-12-20")], "*")}

    def repondre(req: httpx.Request):
        assert req.headers["X-INSEE-Api-Key-Integration"] == "cle-de-test"
        vus.append(req.url.path)
        if req.url.path.endswith("/informations"):
            return httpx.Response(200, json={"datesDernieresMisesAJourDesDonnees": [
                {"collection": "Établissements", "dateDerniereMiseADisposition": "2026-12-21T07:49:09.000"}]})
        q, cur = req.url.params["q"], req.url.params["curseur"]
        assert "86.23Z" in q and "86.23Y" in q
        jour = q.split("dateDernierTraitementEtablissement:[")[1][:10]
        if (jour, cur) not in pages:
            return httpx.Response(404, json={"header": {"statut": 404}})
        etabs, suivant = pages[(jour, cur)]
        return httpx.Response(200, json={"header": {"total": 3, "curseurSuivant": suivant}, "etablissements": etabs})

    return httpx.Client(transport=httpx.MockTransport(repondre)), vus


def test_archive_jours_termines_sans_etat_civil(api, tmp_path):
    http, vus = api
    recs = sirene_flux.archive(depuis=date(2026, 12, 18), http=http, pause=0)
    assert [r.upstream_id for r in recs] == ["siret:2026-12-18", "siret:2026-12-19", "siret:2026-12-20"]
    # le 21/12 n'est pas terminé (mise à disposition du 21 au matin) : pas archivé
    assert sirene_flux.jours_archives() == ["2026-12-18", "2026-12-19", "2026-12-20"]
    brut = gzip.open(tmp_path / "raw" / "sirene-flux" / "2026-12-18" / "etablissements.jsonl.gz", "rt").read()
    assert "DUPONT" not in brut and "JEAN" not in brut and "sexeUniteLegale" not in brut
    assert json.loads(brut.splitlines()[0])["uniteLegale"]["denominationUniteLegale"] == "SELARL FICTIVE"
    assert gzip.open(tmp_path / "raw" / "sirene-flux" / "2026-12-19" / "etablissements.jsonl.gz").read() == b""
    # la version la plus récente de chaque établissement ; la diffusion partielle est gardée pour l'exclure à la lecture
    lus = {e["siret"]: e for e in sirene_flux.lire()}
    assert set(lus) == {"11111111100011", "22222222200022", "33333333300033"}
    assert lus["11111111100011"]["dateDernierTraitementEtablissement"].startswith("2026-12-20")
    assert lus["33333333300033"]["statutDiffusionEtablissement"] == "P"
    assert [e["siret"] for e in sirene_flux.lire(depuis="2026-12-19")] == ["11111111100011"]
    # second passage : rien à redemander
    n = len(vus)
    assert sirene_flux.archive(http=http, pause=0) == [] and len(vus) == n + 1      # /informations seulement


def test_sans_cle(monkeypatch):
    monkeypatch.delenv("PROSPECTION_CLE_API_SIRENE", raising=False)
    with pytest.raises(sirene_flux.CleAbsente):
        sirene_flux.archive()


def test_flux_des_labos(tmp_path, monkeypatch):
    """R7.1 : même archivage pour l'activité des labos, dans son propre dossier."""
    cle = tmp_path / "cle"
    cle.write_text("cle-de-test\n")
    monkeypatch.setenv("PROSPECTION_CLE_API_SIRENE", str(cle))
    monkeypatch.setattr(sirene_flux, "RAW_DIR", tmp_path / "raw")
    requetes = []

    def repondre(req: httpx.Request):
        if req.url.path.endswith("/informations"):
            return httpx.Response(200, json={"datesDernieresMisesAJourDesDonnees": [
                {"collection": "Établissements", "dateDerniereMiseADisposition": "2026-12-21T07:49:09.000"}]})
        requetes.append(req.url.params["q"])
        e = _etab("44444444400044", "2026-12-20", cj="1000")
        return httpx.Response(200, json={"header": {"curseurSuivant": "*"}, "etablissements": [e]})

    http = httpx.Client(transport=httpx.MockTransport(repondre))
    sirene_flux.archive(depuis=date(2026, 12, 20), http=http, pause=0, flux="sirene-flux-labos")
    assert all("32.50A" in q and "32.50Y" in q and "86.23Z" not in q for q in requetes)
    assert sirene_flux.jours_archives(flux="sirene-flux-labos") == ["2026-12-20"]
    assert sirene_flux.jours_archives() == []                                # le flux dentaire n'est pas touché
    brut = gzip.open(tmp_path / "raw" / "sirene-flux-labos" / "2026-12-20" / "etablissements.jsonl.gz", "rt").read()
    assert "DUPONT" not in brut and "JEAN" not in brut
    assert [e["siret"] for e in sirene_flux.lire(flux="sirene-flux-labos")] == ["44444444400044"]

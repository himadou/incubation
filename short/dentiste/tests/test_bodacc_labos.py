"""R6.4 : annonces BODACC des labos, demandées par SIREN (fausse API, données fictives)."""

import json
from datetime import date
from urllib.parse import parse_qs, urlparse

import httpx

from prospection.ingest import bodacc
from prospection import labos


def _annonce(id_, siren, jour, famille="modification"):
    return {"id": id_, "dateparution": jour, "familleavis": famille, "familleavis_lib": "Modifications diverses",
            "typeavis": "annonce", "typeavis_lib": "Avis initial", "registre": [f"{siren[:3]} {siren[3:6]} {siren[6:]}", siren],
            "url_complete": f"https://www.bodacc.fr/x?q.id=id:{id_}", "commercant": "DUPONT, Jean",
            "listepersonnes": '{"personne": {"nom": "DUPONT"}}', "acte": "Nomination de M. Jean DUPONT gérant"}


ANNONCES = [_annonce("A1", "111111111", "2026-03-02"), _annonce("A2", "222222222", "2026-12-10", "collective"),
            _annonce("A3", "111111111", "2026-12-17"), {**_annonce("A4", "111111111", "2026-12-16"), "typeavis": "annulation"}]


def _api(appels):
    def handler(req):
        q = parse_qs(urlparse(str(req.url)).query)
        appels.append(q)
        where = q["where"][0]
        assert 'familleavis != "dpc"' in where
        champs = q["select"][0].split(", ")
        assert "commercant" not in champs and "listepersonnes" not in champs and "acte" not in champs
        debut, fin = [w.split("'")[1] for w in where.split("dateparution")[1:]]
        rows = [a for a in ANNONCES if any(f'"{s}"' in where for s in a["registre"]) and debut <= a["dateparution"] <= fin]
        # l'API ne renvoie que les champs demandés ; on renvoie tout pour vérifier qu'ils sont retirés à l'archivage
        return httpx.Response(200, text="".join(json.dumps(r) + "\n" for r in rows))
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_archive_labos_rattrapage_puis_jours_stables(tmp_path, monkeypatch):
    monkeypatch.setattr(bodacc, "LABOS_DIR", tmp_path / "bodacc-labos")
    appels = []
    http = _api(appels)
    # 1er passage le 15/12 : rattrapage des deux SIREN jusqu'au 11/12 (jour stable)
    rec = bodacc.archive_labos(["111111111", "222222222"], today=date(2026, 12, 15), http=http, pause=0)
    assert [r.name for r in rec] == ["annonces.jsonl"]
    racine = tmp_path / "bodacc-labos"
    assert [p.name for p in racine.iterdir()] == ["rattrapage-2026-12-15"]
    assert {a["id"] for a in bodacc.annonces_labos()} == {"A1", "A2"}
    assert all("commercant" not in a and "acte" not in a and "listepersonnes" not in a for a in bodacc.annonces_labos())
    # le 20/12 : jours 12 à 16 archivés (vides compris), un nouveau SIREN rattrapé à part
    bodacc.archive_labos(["111111111", "222222222", "333333333"], today=date(2026, 12, 20), http=http, pause=0)
    noms = sorted(p.name for p in racine.iterdir())
    assert noms == ["2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16",
                    "rattrapage-2026-12-15", "rattrapage-2026-12-20"]
    assert json.loads((racine / "rattrapage-2026-12-20" / "sirens.json").read_text())["sirens"] == ["333333333"]
    ids = {a["id"] for a in bodacc.annonces_labos()}
    assert ids == {"A1", "A2"}                      # A4 : annulation ; A3 (17/12) : jour pas encore stable
    n = len(appels)
    assert bodacc.archive_labos(["111111111", "222222222", "333333333"], today=date(2026, 12, 20), http=http, pause=0) == []
    assert len(appels) == n                         # rien à redemander
    bodacc.archive_labos(["111111111", "222222222", "333333333"], today=date(2026, 12, 22), http=http, pause=0)
    assert {a["id"] for a in bodacc.annonces_labos()} == {"A1", "A2", "A3"}
    assert [a["id"] for a in labos.annonces_bodacc("111111111")] == ["A3", "A1"]
    assert labos.annonces_bodacc("111111111")[0] == {"id": "A3", "date": "2026-12-17", "famille": "Modifications diverses",
                                                     "type": "Avis initial", "lien": "https://www.bodacc.fr/x?q.id=id:A3"}


def test_lots_de_sirens(tmp_path, monkeypatch):
    monkeypatch.setattr(bodacc, "LABOS_DIR", tmp_path / "bodacc-labos")
    monkeypatch.setattr(bodacc, "LOT_SIRENS", 2)
    appels = []
    bodacc.archive_labos([f"{i:09d}" for i in range(5)], today=date(2026, 12, 15), http=_api(appels), pause=0)
    assert len(appels) == 3

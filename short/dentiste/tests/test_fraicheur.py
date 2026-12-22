"""R6.5 : fraîcheur des sources archivées, fin du secours sur l'ancienne extraction FINESS."""

import gzip
import json
from datetime import date

import duckdb
import pytest

from prospection import fraicheur


def _copie(root, source, jour):
    d = root / source / jour
    d.mkdir(parents=True)
    with gzip.open(d / "x.gz", "wb") as f:
        f.write(b"x")


def test_etat_et_alertes(tmp_path):
    _copie(tmp_path, "rpps", "2026-12-15")
    _copie(tmp_path, "rpps", "2026-12-21")
    _copie(tmp_path, "ameli", "2026-11-30")                    # 22 jours : en retard
    (tmp_path / "bodacc" / "mois").mkdir(parents=True)          # dossier non daté : ignoré
    _copie(tmp_path, "bodacc", "2026-12-20")
    (tmp_path / "sirene-flux" / "2026-12-21").mkdir(parents=True)   # dossier sans fichier : ignoré
    r = tmp_path / "bodacc-labos" / "rattrapage-2026-12-22"
    r.mkdir(parents=True)
    (r / "sirens.json").write_text(json.dumps({"du": "2024-12-22", "jusqu_au": "2026-12-18", "sirens": ["1"]}))
    par = {x["source"]: x for x in fraicheur.etat(date(2026, 12, 22), tmp_path)}
    assert par["rpps"] == {**par["rpps"], "derniere": "2026-12-21", "age_jours": 1, "statut": "a_jour"}
    assert par["ameli"]["statut"] == "en_retard" and par["ameli"]["age_jours"] == 22
    assert par["bodacc"]["statut"] == "a_jour" and par["bodacc-labos"]["derniere"] == "2026-12-18"
    assert par["sirene-flux"]["statut"] == "absente" and par["sirene-stock"]["automatique"] is False
    assert {x["source"] for x in fraicheur.alertes(date(2026, 12, 22), tmp_path)} == \
        {"ameli", "finess-structures", "sirene-flux", "sirene-flux-labos", "sirene-stock", "zonage", "cnam", "drees"}


def test_plus_de_secours_sur_l_ancien_finess(monkeypatch, tmp_path):
    from prospection.enrich import finess as finess_enrich
    from prospection.ingest import finess

    monkeypatch.setattr(finess, "RAW_DIR", tmp_path)
    con = duckdb.connect()
    con.execute("CREATE TABLE structures (id_structure VARCHAR, est_centre BOOLEAN, finess_site VARCHAR, "
                "telephone_rpps VARCHAR, siret_rpps VARCHAR)")
    with pytest.raises(FileNotFoundError, match="FINESS – Structures"):
        finess_enrich.enrich(con)


"""Plan v5, L1 : base métier, import, file de tâches, worker et API /v1."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from prospection import conversations, importer, store, taches, vente, worker
from prospection.api import app as api_app
from prospection.api import create_app

from test_v4 import v4env  # noqa: F401  (fixture : archive RPPS/FINESS/BODACC de test)


@pytest.fixture
def db(tmp_path):
    return tmp_path / "app.sqlite"


@pytest.fixture
def client(db, tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    for source, jours in {"rpps": ["2026-11-19", "2026-11-20", "pas-une-date"], "finess": ["2026-05-12"]}.items():
        for j in jours:
            (raw / source / j).mkdir(parents=True)
    monkeypatch.setattr(api_app, "RAW_DIR", raw)
    monkeypatch.setattr(api_app, "DATA_DIR", tmp_path)
    monkeypatch.setattr(api_app, "SORTIES", tmp_path / "out")
    return TestClient(create_app(db))


def test_migrations_idempotentes(db):
    con = store.connect(db)
    assert con.execute("PRAGMA user_version").fetchone()[0] == len(store.MIGRATIONS)
    store.connect(db)                                             # deuxième ouverture : rien à rejouer
    cols = {r[1] for r in con.execute("PRAGMA table_info(conversation)")}
    assert {"prevente", "prochaine_action", "relance_envoyee", "opposition"} <= cols


def test_upsert_prospect_sans_effacer(db):
    con = store.connect(db)
    pid, cree = store.upsert_prospect(con, {"segment": "labo", "prenom": "Camille", "entreprise": "Labo",
                                            "code_postal": "21000", "courriel": "c@labo.fr", "rayon_km": "40"})
    pid2, cree2 = store.upsert_prospect(con, {"segment": "labo", "prenom": "Camille", "entreprise": "Labo",
                                              "code_postal": "21000", "courriel": "", "telephone": "0380000000"})
    r = con.execute("SELECT * FROM prospect").fetchall()
    assert (cree, cree2, pid) == (True, False, pid2) and len(r) == 1
    assert r[0]["courriel"] == "c@labo.fr" and r[0]["telephone"] == "0380000000" and r[0]["rayon_km"] == 40.0


def test_import_prospects_et_suivi(db, tmp_path):
    liste = tmp_path / "prospects.csv"
    liste.write_text("segment;prenom;nom;entreprise;code_postal;commune;zone;rayon_km;profil_linkedin;opposition\n"
                     "labo;Camille;Martin;Laboratoire Martin;21000;Dijon;;40;;\n"
                     "labo;[Prénom];;Axis Dental;71850;Charnay;;40;;\n"
                     "agent;Dominique;Bernard;;;;21,71,89;;;oui\n", encoding="utf-8")
    suivi = conversations.build(tmp_path / "suivi.xlsx")
    from openpyxl import load_workbook

    wb = load_workbook(suivi)
    ws = wb["Conversations"]
    col = {c.value: c.column for c in ws[1]}
    for k, v in {"segment": "labo", "entreprise": "Laboratoire Martin", "interlocuteur": "Camille Martin",
                 "zone": "21000:40", "prevente": "devis envoyé"}.items():
        ws.cell(2, col[k], v)
    wb.save(suivi)

    con = store.connect(db)
    b = importer.run(con, listes={liste: "liste test"}, suivi=suivi)
    assert (b.prospects_crees, b.conversations_creees) == (3, 1)
    b2 = importer.run(con, listes={liste: "liste test"}, suivi=suivi)       # idempotent
    assert (b2.prospects_crees, b2.prospects_maj, b2.conversations_creees, b2.conversations_maj) == (0, 3, 0, 1)
    p = {r["entreprise"] or r["prenom"]: dict(r) for r in con.execute("SELECT * FROM prospect")}
    assert p["Axis Dental"]["prenom"] == "" and p["Dominique"]["opposition"] == 1
    assert p["Laboratoire Martin"]["source"] == "liste test"
    conv = con.execute("SELECT * FROM conversation").fetchone()
    assert conv["numero"] == 1 and conv["prevente"] == "devis envoyé"
    assert conv["prospect_id"] == p["Laboratoire Martin"]["id"]


def test_file_de_taches_et_worker(db, monkeypatch):
    con = store.connect(db)
    ok = store.ajouter_tache(con, "ping", {"message": "bonjour"})
    ko = store.ajouter_tache(con, "inconnu")
    monkeypatch.setitem(taches.TYPES, "panne", lambda p, progres: 1 / 0)
    boom = store.ajouter_tache(con, "panne")
    monkeypatch.setattr(store, "CHEMIN", db)
    worker.run(une_fois=True, archiver=False)
    assert store.tache(con, ok)["statut"] == "termine" and store.tache(con, ok)["resultat"] == {"pong": "bonjour"}
    assert store.tache(con, ko)["statut"] == "echec" and "inconnu" in store.tache(con, ko)["erreur"]
    assert store.tache(con, boom)["statut"] == "echec" and "ZeroDivisionError" in store.tache(con, boom)["erreur"]
    assert store.get_etat(con, "worker") is not None


def test_tache_interrompue_reprise(db):
    con = store.connect(db)
    t = store.ajouter_tache(con, "ping")
    assert store.prendre_tache(con)["id"] == t and store.prendre_tache(con) is None
    assert store.reprendre_taches_interrompues(con) == 1 and store.tache(con, t)["statut"] == "en_attente"


def test_tache_extrait_produit_les_fichiers(v4env, db, monkeypatch):  # noqa: F811
    monkeypatch.setattr(vente, "DATA_DIR", v4env)
    monkeypatch.setattr(taches, "DATA_DIR", v4env)
    monkeypatch.setattr(store, "CHEMIN", db)
    con = store.connect(db)
    t = store.ajouter_tache(con, "extrait", {"depts": "21", "reseau": False, "siret": False})
    worker.run(une_fois=True, archiver=False)
    r = store.tache(con, t)
    assert r["statut"] == "termine", r["erreur"]
    assert r["resultat"]["dossier"] == "out/gratuit/dept-21/2026-12-01"
    assert any(f.endswith(".xlsx") and "extrait-gratuit" in f for f in r["resultat"]["fichiers"])


def test_api_etat_zones_taches(client, db):
    e = client.get("/v1/etat").json()
    assert e["rpps"] == {"extractions": 2, "premiere": "2026-11-19", "derniere": "2026-11-20"}
    assert e["finess"]["derniere"] == "2026-05-12" and e["bodacc"]["extractions"] == 0
    assert e["worker"]["actif"] is False and e["base"]["prospects"] == 0

    z = client.get("/v1/zones").json()
    assert {"code": "21", "nom": "Côte-d'Or", "locatif": "en Côte-d'Or"} in z["departements"]
    assert any(r["nom"] == "Bourgogne-Franche-Comté" and "21" in r["departements"] for r in z["regions"])

    r = client.post("/v1/taches", json={"type": "ping", "params": {"message": "x"}})
    assert r.status_code == 202 and r.json()["statut"] == "en_attente"
    assert client.get(f"/v1/taches/{r.json()['id']}").json()["type"] == "ping"
    assert len(client.get("/v1/taches").json()) == 1


def test_api_erreurs_problem_json(client):
    for r, code in [(client.get("/v1/taches/999"), 404),
                    (client.post("/v1/taches", json={"type": "inconnu"}), 422),
                    (client.post("/v1/taches", json={"type": "extrait", "params": {"rayon": "abc"}}), 422),
                    (client.post("/v1/taches", json={"params": {}}), 422),
                    (client.get("/v1/zones/communes", params={"code_postal": "21"}), 422)]:
        assert r.status_code == code and r.headers["content-type"].startswith("application/problem+json"), r.text
        assert r.json()["status"] == code and r.json()["title"]


def test_api_sorties_limitees_au_dossier_out(client, tmp_path):
    (tmp_path / "out" / "gratuit").mkdir(parents=True)
    (tmp_path / "out" / "gratuit" / "a.csv").write_text("x", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("s", encoding="utf-8")
    assert client.get("/v1/sorties/out/gratuit/a.csv").text == "x"
    assert client.get("/v1/sorties/secret.txt").status_code == 404
    assert client.get("/v1/sorties/out/../secret.txt").status_code == 404


def test_api_cors_local(client):
    r = client.options("/v1/etat", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"
    r = client.options("/v1/etat", headers={"Origin": "https://exemple.com", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers


def test_contrat_openapi_a_jour():
    """Le contrat versionné (api/openapi.json) correspond au code : `uv run prospection openapi` après
    chaque changement de l'API."""
    from prospection import PROJECT_ROOT

    publie = json.loads((PROJECT_ROOT / "api" / "openapi.json").read_text(encoding="utf-8"))
    assert publie == json.loads(json.dumps(create_app().openapi())), "contrat OpenAPI périmé : uv run prospection openapi"

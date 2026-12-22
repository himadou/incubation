"""Plan v5, L1 : base métier, import, file de tâches, worker et API /v1."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from prospection import categories, conversations, importer, store, taches, vente, worker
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
            (raw / source / j).mkdir(parents=True, exist_ok=True)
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
    a = store.ajouter_tache(con, "extrait", {"depts": "21", "reseau": False, "siret": False, "apercu": True})
    worker.run(une_fois=True, archiver=False)
    worker.run(une_fois=True, archiver=False)
    r = store.tache(con, t)                                    # v5.3 (R0.2) : l'envoi est suspendu
    assert r["statut"] == "echec" and "v5.3" in r["erreur"]
    r = store.tache(con, a)
    assert r["statut"] == "termine", r["erreur"]
    assert r["resultat"]["dossier"] == "out/apercu-extrait/dept-21/2026-12-01"
    assert any(f.endswith(".xlsx") and "APERCU-extrait-gratuit" in f for f in r["resultat"]["fichiers"])


def test_apercu_extrait_a_part_et_marque(v4env, db, monkeypatch):  # noqa: F811
    """L'aperçu (vérification) est à part, préfixé APERCU- et marqué « NE PAS ENVOYER » ; l'extrait à envoyer est
    suspendu depuis la v5.3 (R0.2)."""
    from openpyxl import load_workbook

    from prospection import cli

    monkeypatch.setattr(vente, "DATA_DIR", v4env)
    monkeypatch.setattr(taches, "DATA_DIR", v4env)
    monkeypatch.setattr(store, "CHEMIN", db)
    base = {"depts": "21", "reseau": False, "siret": False}
    from prospection import conformite

    a = taches.extrait({**base, "apercu": True, "prospect_id": 7}, lambda _: None)
    with pytest.raises(conformite.SortieSuspendue):
        taches.extrait(base, lambda _: None)
    assert a["apercu"] and a["dossier"] == "out/apercu-extrait/prospect-7-dept-21/2026-12-01"
    assert [f.split("/")[-1] for f in a["fichiers"]] == ["APERCU-extrait-gratuit-dept-21.csv",
                                                         "APERCU-extrait-gratuit-dept-21.xlsx"]
    wa = load_workbook(v4env / a["dossier"] / "APERCU-extrait-gratuit-dept-21.xlsx")
    garde_a = dict(wa["Lisez-moi"].iter_rows(values_only=True))
    assert "NE PAS ENVOYER" in garde_a["ATTENTION"] and "NE PAS ENVOYER" in garde_a["Fichier"]
    assert cli.main(["gratuit", "--dept", "21", "--sans-reseau", "--sans-siret"]) == 2      # suspendu
    csv_a = (v4env / a["dossier"] / "APERCU-extrait-gratuit-dept-21.csv").read_text(encoding="utf-8-sig")
    assert csv_a.startswith("# Aperçu interne pour vérification : NE PAS ENVOYER")
    # CLI : un aperçu par prospect de la base, les refus d'être recontacté sont ignorés
    con = store.connect(db)
    for i, (zone, opp) in enumerate((("21", 0), ("21000:30", 0), ("21", 1)), start=1):
        con.execute("INSERT INTO prospect (cle, segment, prenom, zone, opposition, cree_le, maj_le) "
                    "VALUES (?, 'labo', 'X', ?, ?, '2026-12-01', '2026-12-01')", (f"k{i}", zone, opp))
    ids = [r[0] for r in con.execute("SELECT id FROM prospect ORDER BY id")]
    assert cli.main(["apercu-extraits", "--sans-reseau", "--sans-siret"]) == 0
    dossiers = sorted(p.name for p in (v4env / "out" / "apercu-extrait").iterdir())
    assert f"prospect-{ids[0]}-dept-21" in dossiers and f"prospect-{ids[1]}-rayon-21000-30km" in dossiers
    assert not any(d.startswith(f"prospect-{ids[2]}-") for d in dossiers)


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


# --- L2 : segments, historique, aperçu ---------------------------------------------------------------

from datetime import date as _date  # noqa: E402

import duckdb  # noqa: E402

from prospection import export_mouvements, historique, segment  # noqa: E402


def test_spec_validation_et_derives():
    s = segment.charger({"zone": {"type": "region", "code": "27"}, "mode": {"type": "alerte"}})
    assert s.version == 5 and s.mode.frequence == "mensuelle" and "21" in s.zone_fichier().departements
    assert segment.charger({"version": 1, "zone": {"type": "national"}}).version == 5      # montée v1 -> … -> v5
    assert s.libelle_zone() == "région Bourgogne-Franche-Comté" and not s.licence_requise
    assert segment.charger({"zone": {"type": "national"}}).licence_requise
    assert segment.charger({"zone": {"type": "departements", "codes": ["2a", "21", "21"]}}).zone.codes == ["2A", "21"]
    s = segment.charger({"zone": {"type": "rayon", "code_postal": "21000", "km": 40},
                         "colonnes": ["telephone", "id_structure"]})
    assert s.colonnes_livrees() == ["id_structure", "telephone"]                    # ordre du fichier standard
    for invalide in ({"zone": {"type": "departements", "codes": ["99"]}},
                     {"zone": {"type": "rayon", "code_postal": "210", "km": 40}},
                     {"zone": {"type": "national"}, "colonnes": ["inconnue"]},
                     {"zone": {"type": "national"}, "periode": {"du": "2026-12-01", "au": "2026-11-01"}},
                     {"zone": {"type": "national"}, "mode": {"type": "ponctuel", "frequence": "mensuelle"}},
                     {"zone": {"type": "national"}, "filtre": {}},
                     {"version": 9, "zone": {"type": "national"}}):
        with pytest.raises(ValueError):
            segment.charger(invalide)


def test_spec_prix_regles():
    g = {"fichier_petit": 39, "fichier_moyen": 59, "fichier_grand": 79, "seuil_moyen": 300, "seuil_grand": 800,
         "rayon_min": 59, "rayon_max": 89, "abonnement": 19, "alerte_rapide": 29}
    deps = segment.charger({"zone": {"type": "departements", "codes": ["21", "71", "89"]}})
    assert segment.prix(deps, 391, g)["fichier_ht"] == 59                          # un palier sur le total
    ray = segment.charger({"zone": {"type": "rayon", "code_postal": "69003", "km": 40},
                           "mode": {"type": "alerte", "frequence": "hebdomadaire"}})
    p = segment.prix(ray, 783, g)
    assert (p["palier"], p["fichier_ht"], p["mensuel_ht"]) == ("moyen", 74, 29)
    ab = segment.charger({"zone": {"type": "departements", "codes": ["23"]}, "mode": {"type": "abonnement"}})
    assert segment.prix(ab, 28, g)["mensuel_ht"] == 19
    assert segment.prix(segment.charger({"zone": {"type": "national"}}), 23000, g)["fichier_ht"] is None


def test_segment_filtres_et_colonnes(v4env, monkeypatch):  # noqa: F811
    from prospection import fichier

    tout = segment.charger({"zone": {"type": "departements", "codes": ["21"]}})
    _, rows, st = segment.executer(tout, network=False, siret=False)
    idx = {c: i for i, c in enumerate(fichier.COLUMNS)}
    centres = segment.charger({"zone": {"type": "departements", "codes": ["21"]},
                               "filtres": {"types_structure": ["centre"]}, "colonnes": "essentielles"})
    _, rc, sc = segment.executer(centres, network=False, siret=False)
    assert rc and all(r[idx["type_structure"]] == "centre de santé" for r in rc)
    assert sc["retirees_filtres"] == len(rows) - len(rc) and sc["sites"] <= st["sites"]
    nouveaux = segment.charger({"zone": {"type": "departements", "codes": ["21"]}, "filtres": {"statuts": ["nouveau"]}})
    _, rn, _ = segment.executer(nouveaux, network=False, siret=False)
    assert rn and all(r[idx["statut"]] == "nouveau" for r in rn)
    monkeypatch.setattr(segment.fichier, "DATA_DIR", v4env)
    principal, stats = segment.produire(centres, commande="C-TEST", out_dir=v4env / "out" / "c", network=False,
                                        siret=False, apercu=True)
    from openpyxl import load_workbook

    wb = load_workbook(principal, read_only=True)
    entete = next(wb["Cabinets"].iter_rows(values_only=True))
    assert list(entete) == [c for c in segment.COLONNES_ESSENTIELLES if c in fichier.colonnes_client()]
    garde = {r[0]: r[1] for r in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert garde["Spécification"] == "segment v5" and garde["Commande"] == "C-TEST"
    assert "centre de santé" in garde["Filtres"]


def test_profil_terrain_du_fichier_client(v4env, monkeypatch, tout_livrable):  # noqa: F811
    """Plan export terrain, lot 1 bis (D1, D8) : la spécification garde la liste résolue du profil ; le fichier suit
    l'ordre et les libellés du profil, avec les colonnes de suivi vides en listes déroulantes et l'identifiant masqué."""
    from openpyxl import load_workbook

    from prospection import profil_fichier

    zone = {"type": "departements", "codes": ["21"]}
    spec = segment.charger({"zone": zone, **profil_fichier.TERRAIN.spec()})
    assert spec.colonnes_livrees()[:3] == ["raison_sociale", "type_structure", "adresse"]         # ordre du profil
    assert segment.charger(spec.model_dump(mode="json")) == spec                                  # relue à l'identique
    monkeypatch.setattr(segment.fichier, "DATA_DIR", v4env)
    principal, _ = segment.produire(spec, out_dir=v4env / "out" / "t", network=False, siret=False, apercu=True)
    wb = load_workbook(principal)
    ws = wb["Cabinets"]
    entete = [c.value for c in ws[1]]
    assert entete == [c.libelle or c.code for c in profil_fichier.TERRAIN.cabinets]
    assert entete[12:15] == ["Votre client ?", "Contacté le", "Résultat"]
    lignes = list(ws.iter_rows(min_row=2, values_only=True))
    assert lignes and all(l[12] is l[13] is l[14] is None for l in lignes)
    assert ws.column_dimensions["P"].hidden and entete[15] == "id_structure"
    assert {str(dv.sqref).split(":")[0] for dv in ws.data_validations.dataValidation} == {"M2", "O2"}
    garde = {r[0]: r[1] for r in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert garde["Spécification"] == "segment v5, profil « Terrain »"
    assert "« Votre client ? », « Contacté le », « Résultat »" in garde["Colonnes de suivi"]
    assert "« Valable jusqu'au »" in garde                                                        # définition renommée
    guide = " ".join(str(c) for r in wb["Guide"].iter_rows(values_only=True) for c in r if c)
    assert not re.search(r"« (telephone|praticien_concerne|telephone_ancien_cabinet) »", guide)   # libellés affichés
    # « Complet » : le fichier standard d'avant, inchangé
    complet = segment.charger({"zone": zone, **profil_fichier.COMPLET.spec()})
    assert complet.colonnes_livrees() == segment.charger({"zone": zone}).colonnes_livrees()


def test_fichier_terrain_telephones_lisibles_tri_et_controle(v4env, monkeypatch, tout_livrable):  # noqa: F811
    """Suite du lot 1 bis : téléphones « 03 80 12 34 56 », lignes par priorité, numéros douteux signalés dans
    « telephone_info » (contrôle du lot 3), jamais retirés."""
    from openpyxl import load_workbook

    from prospection import controle_tel, profil_fichier

    monkeypatch.setattr(controle_tel.Controle, "alertes",
                        lambda self, tel, s, **k: [controle_tel.PORTABLE] if tel else [])
    monkeypatch.setattr(segment.fichier, "DATA_DIR", v4env)
    zone = {"type": "departements", "codes": ["21"]}
    terrain = segment.charger({"zone": zone, **profil_fichier.TERRAIN.spec()})
    assert terrain.telephone_lisible and terrain.tri_priorite
    ws = load_workbook(segment.produire(terrain, out_dir=v4env / "out" / "t", network=False, siret=False, apercu=True)[0])["Cabinets"]
    entete = [c.value for c in ws[1]]
    lignes = [dict(zip(entete, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    tels = [l["Téléphone du cabinet"] for l in lignes if l["Téléphone du cabinet"]]
    assert tels and all(re.fullmatch(r"0\d( \d\d){4}", t) for t in tels)
    # Complet avec tri : priorités croissantes, cases vides (Établi) à la fin ; téléphones E.164 sans l'option
    complet = segment.charger({"zone": zone, **profil_fichier.COMPLET.spec(), "tri_priorite": True})
    ws = load_workbook(segment.produire(complet, out_dir=v4env / "out" / "c", network=False, siret=False, apercu=True)[0])["Cabinets"]
    entete = [c.value for c in ws[1]]
    lignes = [dict(zip(entete, r)) for r in ws.iter_rows(min_row=2, values_only=True)]
    prios = [l["priorite"] if isinstance(l["priorite"], int) else 99 for l in lignes]
    assert prios == sorted(prios) and len(set(prios)) > 1
    assert all(t.startswith("+33") for t in (l["telephone"] for l in lignes) if t)
    assert "telephone_info" in entete and segment.charger({"version": 3, "zone": zone}).tri_priorite is False


def test_spec_v3_refuse_les_libelles_incoherents():
    zone = {"type": "national"}
    with pytest.raises(ValueError, match="non livrée"):
        segment.charger({"zone": zone, "profil": "X", "colonnes": ["id_structure"], "libelles": {"commune": "Ville"}})
    with pytest.raises(ValueError, match="en double"):
        segment.charger({"zone": zone, "profil": "X", "colonnes": ["commune", "adresse"],
                         "libelles": {"commune": "Lieu", "adresse": "Lieu"}})
    with pytest.raises(ValueError, match="inconnues"):
        segment.charger({"zone": zone, "colonnes": ["n_existe_pas"]})
    # « Choisir » sans profil : ordre du fichier standard, colonnes de suivi à la fin
    s = segment.charger({"zone": zone, "colonnes": ["resultat", "telephone", "commune"]})
    assert s.colonnes_livrees() == ["commune", "telephone", "resultat"]


def test_profils_du_fichier_enregistres(tmp_path):
    from prospection import profil_fichier, profils

    db = store.connect(tmp_path / "app.sqlite")
    copie = profil_fichier.ProfilFichier(**{**profil_fichier.TERRAIN.definition(), "nom": "Labo"})
    profils.enregistrer(db, copie, export="fichier")
    assert [p.nom for p in profils.lister(db, "fichier")] == ["Terrain", "Complet", "Labo"]
    assert [p.nom for p in profils.lister(db, "mouvements")] == ["Terrain", "Complet"]            # séparés par export
    with pytest.raises(profils.ProfilRefuse):
        profils.enregistrer(db, copie, export="mouvements")
    with pytest.raises(ValueError, match="obligatoire"):
        profil_fichier.ProfilFichier(nom="Sans id", cabinets=[{"code": "commune"}])
    db.execute("UPDATE profil_export SET definition = json_insert(definition, '$.cabinets[#]', json('{\"code\": \"vieux\"}'))")
    assert "vieux" in profils.trouver(db, "Labo", "fichier").avertissements[0]


def _snapshots(tmp_path, jours: dict[str, list[tuple]], sans: dict[str, dict[str, int]] | None = None) -> dict[str, Path]:
    """{jour: [(id, adresse, cp, tel, decideurs, praticiens)]} -> parquet au format historique ;
    ``sans`` : {jour: {rpps: nombre de lignes libérales sans structure}}."""
    out = {}
    for j, lignes in jours.items():
        (tmp_path / j).mkdir(parents=True, exist_ok=True)
        p = tmp_path / j / "structures.parquet"
        con = duckdb.connect()
        if sans is not None:
            con.execute("CREATE TABLE s (rpps VARCHAR, n BIGINT)")
            if sans.get(j):
                con.executemany("INSERT INTO s VALUES (?, ?)", list(sans[j].items()))
            con.execute(f"COPY s TO '{tmp_path / j / historique.SANS_STRUCTURE}' (FORMAT parquet)")
        con.execute("CREATE TABLE t (id_structure VARCHAR, departement VARCHAR, adresse VARCHAR, code_postal VARCHAR, "
                    "telephone_rpps VARCHAR, email_rpps VARCHAR, raison_sociale VARCHAR, "
                    "rpps_decideurs VARCHAR[], rpps_praticiens VARCHAR[])")
        for i, a, cp, tel, dec, prat in lignes:
            con.execute("INSERT INTO t VALUES (?, '21', ?, ?, ?, NULL, ?, ?, ?)", [i, a, cp, tel, i, dec, prat])
        con.execute(f"COPY t TO '{p}' (FORMAT parquet)")
        out[j] = p
    return out


def test_historique_evenements(tmp_path):
    A = ("A", "1 rue x", "21000", "0380", ["r1"], ["r1"])
    B = ("B", "2 rue y", "21000", "0381", ["r2"], ["r2"])
    C = ("C", "3 rue z", "21000", None, ["r3"], ["r3"])
    D = ("D", "4 rue w", "21000", None, ["r4"], ["r4", "r9"])
    jours = {
        "2026-11-01": [A, B, C, D],
        "2026-11-02": [A, ("B", "9 av neuve", "21000", "0381", ["r2"], ["r2"]), D,
                       ("E", "5 rue v", "21000", None, ["r5"], ["r5"])],                  # C absente (1)
        "2026-11-03": [("A", "1 rue x", "21000", "0399", ["r1", "r6"], ["r1", "r6"]),
                       ("B", "9 av neuve", "21000", "0381", ["r2"], ["r2"]), C, ("E", "5 rue v", "21000", None, ["r5"], ["r5"])],
        "2026-11-04": [A, B, C],                                                         # D et E absentes
        "2026-11-05": [A, B, C],
        "2026-11-06": [A, B, C, D],                                                      # D revient après 3 absences
    }
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path, jours))
    ev = {(str(j), t, i, r) for j, t, i, r in con.execute(
        "SELECT jour, type, id_structure, rpps FROM evenement").fetchall()}
    assert ("2026-11-02", "apparu", "E", None) in ev and ("2026-11-02", "praticien_nouveau", "E", "r5") in ev
    assert ("2026-11-02", "demenage", "B", None) in ev
    assert ("2026-11-03", "contact_modifie", "A", None) in ev and ("2026-11-03", "praticien_nouveau", "A", "r6") in ev
    assert not any(i == "C" and t in ("disparu", "reapparu", "apparu") for _, t, i, _ in ev)     # absence courte
    assert not any(t == "apparu" and j == "2026-11-01" for j, t, _, _ in ev)            # première extraction = stock
    statut = dict(con.execute("SELECT id_structure, statut FROM structure").fetchall())
    assert statut["A"] == "présente" and statut["E"] == "disparue"         # absente des 04, 05 et 06
    # D : absente les 03, 04 et 05 (3 extractions) : disparue le 05, réapparue le 06, jamais « apparue »
    ev = {(str(j), t, i, d) for j, t, i, d in con.execute(
        "SELECT jour, type, id_structure, jour_precedent FROM evenement").fetchall()}
    assert ("2026-11-05", "disparu", "D", _date(2026, 11, 2)) in ev
    assert ("2026-11-06", "reapparu", "D", _date(2026, 11, 5)) in ev
    assert not any(t == "apparu" and i == "D" for _, t, i, _ in ev)
    assert ("2026-11-06", "disparu", "E", _date(2026, 11, 3)) in ev
    assert con.execute("SELECT count(*) FROM ids_vus WHERE type = 'praticien' AND id = 'r9'").fetchone()[0] == 1


def test_historique_devenir_des_praticiens_disparus(tmp_path):
    """Cas réels du 20/11/2026 : BITTON (Saint-Maurice) garde son autre cabinet libéral, TRUJILLO (Digne)
    ne reste que salarié en centre de santé ; un troisième n'a plus aucune ligne au RPPS."""
    X = ("X", "4 rue des reservoirs", "94410", None, ["r10"], ["r10"])
    Y = ("Y", "24 av des canadiens", "94410", None, ["r10"], ["r10"])
    Z = ("Z", "2 rue lesseps", "04000", None, ["r11"], ["r11"])
    W = ("W", "1 rue w", "21000", None, ["r12"], ["r12"])
    jours = {"2026-11-19": [X, Y, Z, W], **{f"2026-11-2{i}": [Y] for i in range(3)}}
    out = _snapshots(tmp_path, jours)

    def lignes(j):
        l = [("r10", "MAXIME BITTON", "L", "SA07", "Y", "CABINET DU DR BITTON", "24 AV DES CANADIENS", "94410", "ST MAURICE"),
             ("r11", "TOM TRUJILLO", "S", "SA05", "C", "CDS CLINADENT", "5 SAINT ROCH", "83200", "TOULON")]
        if j == "2026-11-19":
            l += [("r10", "MAXIME BITTON", "L", "SA07", "X", "CABINET DU DR BITTON", "4 RUE DES RESERVOIRS", "94410", None),
                  ("r11", "TOM TRUJILLO", "L", "SA07", "Z", "CABINET DU DR TRUJILLO", "2 RUE LESSEPS", "04000", "DIGNE"),
                  ("r12", "ANNE W", "L", "SA07", "W", "CABINET W", "1 RUE W", "21000", "DIJON")]
        return l
    for j, p in out.items():
        con = duckdb.connect()
        con.execute("CREATE TABLE a (rpps VARCHAR, nom VARCHAR, mode VARCHAR, secteur VARCHAR, id_structure VARCHAR, "
                    "raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, commune VARCHAR)")
        con.executemany("INSERT INTO a VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", lignes(j))
        con.execute(f"COPY a TO '{p.parent / historique.ACTIVITES}' (FORMAT parquet)")
    con = duckdb.connect()
    historique.construire(con, out)
    detail = dict(con.execute("SELECT id_structure, detail FROM evenement WHERE type = 'disparu'").fetchall())
    assert set(detail) == {"X", "Z", "W"}
    assert "MAXIME BITTON (RPPS r10) : toujours libéral, CABINET DU DR BITTON, 24 AV DES CANADIENS" in detail["X"]
    assert "TOM TRUJILLO (RPPS r11) : désormais salarié seulement, CDS CLINADENT, 5 SAINT ROCH, 83200 TOULON" in detail["Z"]
    assert "ANNE W (RPPS r12) : plus aucune activité de chirurgien-dentiste au RPPS" in detail["W"]


def test_historique_nature_des_apparitions(tmp_path):
    """v4.11 (cas réels du 20 au 25/11/2026) : seule une structure où un praticien devient décideur à une
    adresse nouvelle pour lui est un « Nouveau cabinet » ; un rattachement (SELAS DRS COMPAGNONE ET
    DURET : décideurs sans structure la veille) et un changement administratif (SELARL DU DOCTEUR MIKE
    MARANGONE : même décideur, même adresse) n'en sont pas."""
    A = ("A", "1 rue a", "21000", None, ["ra"], ["ra"])
    B = ("B", "2 rue b", "21000", None, ["rb"], ["rb", "rc"])
    N1 = ("N1", "9 rue n", "21000", None, ["r1"], ["r1"])           # r1 était sans structure
    N2 = ("N2", "1 rue a", "21000", None, ["ra"], ["ra"])           # même décideur, même adresse que A
    N3 = ("N3", "2 rue b", "21000", None, ["rc"], ["rc"])           # collaborateur de B devenu titulaire
    N4 = ("N4", "4 rue d", "21000", None, ["r4"], ["r4"])           # absent du RPPS la veille
    N5 = ("N5", "5 rue e", "21000", None, ["r5"], ["r5"])           # salarié la veille, hors périmètre
    out = _snapshots(tmp_path, {"2026-11-19": [A, B], "2026-11-20": [A, B, N1, N2, N3, N4, N5]},
                     sans={"2026-11-19": {"r1": 1}, "2026-11-20": {}})
    lignes = {"2026-11-19": ["ra", "rb", "rc", "r1", "r5"], "2026-11-20": ["ra", "rb", "rc", "r1", "r4", "r5"]}
    for j, p in out.items():
        con = duckdb.connect()
        con.execute("CREATE TABLE a (rpps VARCHAR, nom VARCHAR, mode VARCHAR, secteur VARCHAR, id_structure VARCHAR, "
                    "raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, commune VARCHAR)")
        con.executemany("INSERT INTO a VALUES (?, ?, 'L', NULL, NULL, NULL, NULL, NULL, NULL)", [(r, r) for r in lignes[j]])
        con.execute(f"COPY a TO '{p.parent / historique.ACTIVITES}' (FORMAT parquet)")
    con = duckdb.connect()
    historique.construire(con, out)
    ev = {(i, t): (r, d, pr) for t, i, r, d, pr in con.execute(
        "SELECT type, id_structure, rpps, detail, id_precedent FROM evenement").fetchall()}
    assert ("N1", "rattachee") in ev and ev[("N1", "rattachee")][0] == "r1"
    assert ("N2", "administratif") in ev and ev[("N2", "administratif")][2] == "A"
    assert "collaborateur ou salarié devenu décideur" in ev[("N3", "apparu")][1]
    assert "première installation" in ev[("N4", "apparu")][1]
    assert "première structure libérale" in ev[("N5", "apparu")][1]
    assert not any(t == "apparu" and i in ("N1", "N2") for i, t in ev)
    assert {i for i, t in ev if t == "praticien_nouveau"} == {"N4"}     # r1, rc, r5 étaient déjà au RPPS


def test_historique_continue_apres_un_long_arret(tmp_path):
    """Machine éteinte du 02 au 14/11 : l'historique reprend à partir de la dernière extraction valide.
    Rien n'est perdu (dates moins précises : jour_precedent = 01/11) et l'absence ne crée pas de
    « disparu » : le délai compte des extractions, pas des jours."""
    A = ("A", "1 rue x", "21000", "0380", ["r1"], ["r1"])
    B = ("B", "2 rue y", "21000", "0381", ["r2"], ["r2"])
    B2 = ("B", "9 rue neuve", "21000", "0381", ["r2"], ["r2"])
    E = ("E", "5 rue v", "21000", None, ["r5"], ["r5"])
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path, {"2026-11-01": [A, B], "2026-11-15": [B2, E]}))
    ev = {(str(j), t, i, str(p)) for j, t, i, p in con.execute(
        "SELECT jour, type, id_structure, jour_precedent FROM evenement WHERE rpps IS NULL").fetchall()}
    assert ("2026-11-15", "apparu", "E", "2026-11-01") in ev
    assert ("2026-11-15", "demenage", "B", "2026-11-01") in ev
    assert not any(t == "disparu" for _, t, _, _ in ev)               # A absente d'une seule extraction
    statut = dict(con.execute("SELECT id_structure, statut FROM structure").fetchall())
    assert statut["A"] == "absente"                                   # pas encore « disparue »


def test_historique_garde_fous():
    assert historique.controler(1000, None) is None and historique.controler(950, 1000) is None
    assert "chute anormale" in historique.controler(800, 1000) and historique.controler(0, None)


def test_historique_publier_et_api(v4env, client, monkeypatch):  # noqa: F811
    monkeypatch.setattr(historique, "DATA_DIR", v4env)
    monkeypatch.setattr(export_mouvements, "DATA_DIR", v4env)
    etat = historique.publier()
    assert etat["extractions"] == ["2026-11-01", "2026-12-01"] and etat["evenements"].get("apparu")
    assert (v4env / "historique" / "COURANT").read_text() == etat["version"]
    historique.publier()
    # silence calculé à la lecture (un worker arrêté ne republie rien) ; trou de 3 jours de l'ANS = pas d'alerte
    assert historique.etat_courant(_date(2026, 12, 5))["alertes"] == []
    alerte = historique.etat_courant(_date(2026, 12, 6))["alertes"]
    assert len(alerte) == 1 and "depuis 5 jours (dernière : 2026-12-01)" in alerte[0]
    assert len(list((v4env / "historique" / "versions").iterdir())) == 2
    r = client.get("/v1/historique").json()
    assert r["derniere"] == "2026-12-01"
    assert sum(r["par_categorie"].values()) == sum(r["evenements"].values()) and r["par_categorie"]
    ev = client.get("/v1/evenements", params={"type": "apparu"}).json()
    assert ev and all(e["type"] == "apparu" for e in ev)
    assert client.get("/v1/evenements", params={"type": "inconnu"}).status_code == 422
    r = client.get("/v1/evenements/export", params={"apercu": True, "type": "apparu", "departement": "21", "profil": "Complet"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/vnd.openxmlformats")
    from io import BytesIO

    from openpyxl import load_workbook
    wb = load_workbook(BytesIO(r.content), read_only=True)
    lignes = list(wb["Détail"].iter_rows(values_only=True))
    assert lignes[0] == tuple(x.entete for x in export_mouvements.ConfigExport(profil="Complet").livrees()["detail"])
    attendus = [e for e in ev if e["departement"] == "21"]
    i_ev = lignes[0].index("changement_rpps")
    assert len(lignes) - 1 == len(attendus) > 0 and all("Nouveau cabinet" in l[i_ev] for l in lignes[1:])
    assert wb.sheetnames == ["À faire", "Détail", "Guide", "Lisez-moi"] and lignes[0][:4] == ("evenement", "sous_type", "priorite", "action")
    guide = list(wb["Guide"].iter_rows(values_only=True))
    # une ligne par sous-type (v4.13), sans l'administratif (masqué), puis les trois fiabilités et la justesse mesurée
    assert guide[0][3:] == ("ce_que_ca_veut_dire", "ce_que_vous_pouvez_en_faire", "exemple_invente",
                            "ce_que_montre_le_registre", "causes_possibles", "a_verifier")
    sens, fiabilites = guide[1:-4], guide[-4:]
    assert [l[0] for l in sens] == [c.libelle for c in categories.CATEGORIES for _ in c.sous_types]
    assert all(all(v for i, v in enumerate(l) if i != 1) for l in sens)        # définition, exemple… remplis
    assert all(l[0].startswith("Fiabilité : ") and l[3] for l in fiabilites)
    assert "retraite" in {l[0]: l[7] for l in sens}["Départ d'un dentiste"]
    assert not {historique.LIBELLES[t] for t in historique.TYPES_EVENEMENT} & {l[0] for l in sens}
    # catégories : filtre, et l'export suit le filtre
    cats = client.get("/v1/evenements", params={"limite": 5000}).json()
    assert all(e["categorie_libelle"] == categories.PAR_CODE[e["categorie"]].libelle for e in cats)
    utiles = client.get("/v1/evenements", params={"limite": 5000, "categorie": list(categories.CODES_PAR_DEFAUT)}).json()
    assert len(utiles) == sum(e["categorie"] != "administratif" for e in cats) and len(utiles) < len(cats)
    assert client.get("/v1/evenements", params={"categorie": "inconnue"}).status_code == 422
    r = client.get("/v1/evenements/export", params={"apercu": True, "categorie": "installation", "profil": "complet"})
    lignes_cat = list(load_workbook(BytesIO(r.content), read_only=True)["Détail"].iter_rows(values_only=True))
    assert {l[0] for l in lignes_cat[1:]} <= {"Installation"}
    ref = client.get("/v1/referentiels").json()["categories_evenement"]
    assert [c["code"] for c in ref if c["par_defaut"]] == list(categories.CODES_PAR_DEFAUT)
    garde = {k: v for k, v in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert "Nouveau cabinet" in garde["Filtres"] and garde["Lignes « Administratif »"].startswith("masquées") and garde["Lignes"] == str(len(attendus))
    assert "clinique" in garde["etablissement"] and "etablissement" in lignes[0]
    assert all("etablissement" in e and "complement_adresse" in e for e in ev)
    # colonnes au choix, toutes proposées dans les deux versions (numéro RPPS compris, jamais par défaut en client)
    choix = client.get("/v1/referentiels").json()["export_mouvements"]
    assert {"action", "fiabilite"} <= {c["code"] for c in choix["a_faire"]}
    assert {c["code"]: c["obligatoire"] for c in choix["a_faire"]}["votre_client"] is True
    assert client.get("/v1/evenements/export", params={"apercu": True, "profil": "Inconnu"}).status_code == 422
    r = client.get("/v1/evenements/export", params={"apercu": True, "colonnes_detail": ["commune", "detail"], "a_faire": False, "guide": False})
    wb = load_workbook(BytesIO(r.content), read_only=True)
    assert wb.sheetnames == ["Détail", "Lisez-moi"]
    assert next(wb["Détail"].iter_rows(values_only=True)) == ("commune", "fiabilite", "detail", "id_mouvement")
    r = client.get("/v1/evenements/export", params={"apercu": True, "colonnes_detail": "rpps"})
    assert r.status_code == 200
    assert client.get("/v1/evenements/export", params={"apercu": True, "colonnes_detail": "xyz"}).status_code == 422
    assert client.get("/v1/evenements/export", params={"apercu": True, "type": "inconnu"}).status_code == 422

    # tri par lieu : communes qui ont le plus d'événements d'abord ; compteurs sur tous les événements filtrés
    tous = client.get("/v1/evenements", params={"limite": 5000}).json()
    assert [e["jour"] for e in tous] == sorted((e["jour"] for e in tous), reverse=True)   # défaut inchangé
    par_lieu = client.get("/v1/evenements", params={"limite": 5000, "tri": "lieu"}).json()
    from collections import Counter
    compte = Counter(e["lieu"] for e in tous)
    assert len(par_lieu) == len(tous) and len(compte) > 1
    assert all(e["nb_evenements_lieu"] == compte[e["lieu"]] for e in par_lieu)
    assert [e["nb_evenements_lieu"] for e in par_lieu] == sorted((e["nb_evenements_lieu"] for e in par_lieu), reverse=True)
    vus = []                                              # un lieu = un bloc contigu
    for e in par_lieu:
        if not vus or vus[-1] != e["lieu"]:
            assert e["lieu"] not in vus
            vus.append(e["lieu"])
    deux = client.get("/v1/evenements", params={"limite": 2, "tri": "lieu"}).json()
    assert [e["nb_evenements_lieu"] for e in deux] == [e["nb_evenements_lieu"] for e in par_lieu[:2]]  # avant la limite
    assert client.get("/v1/evenements", params={"tri": "commune"}).status_code == 422
    # vue lisible : mêmes filtres, administratif masqué sauf demande ; l'export a les mêmes lignes
    mv = client.get("/v1/mouvements").json()
    assert mv["zone"] is None and 0 < mv["total"] == len(mv["mouvements"]) <= len(utiles)      # fusionnés
    assert mv["total"] <= client.get("/v1/mouvements", params={"administratif": True}).json()["total"] <= len(tous)
    assert client.get("/v1/mouvements", params={"code_commune": "99999"}).status_code == 422
    assert client.get("/v1/mouvements", params={"type": "inconnu"}).status_code == 422
    zone = client.get("/v1/mouvements", params={"code_commune": "21231", "rayon_km": 30}).json()
    assert "Dijon" in zone["zone"] and 0 < zone["total"] <= mv["total"]
    par_lieu = client.get("/v1/mouvements", params={"tri": "lieu", "administratif": True}).json()["mouvements"]
    r = client.get("/v1/evenements/export", params={"apercu": True, "tri": "lieu", "administratif": True, "version": "interne"})
    lignes = list(load_workbook(BytesIO(r.content), read_only=True)["Détail"].iter_rows(values_only=True))
    i = lignes[0].index("nb_evenements_lieu")
    assert [l[i] for l in lignes[1:]] == [e["nb_evenements_lieu"] for e in par_lieu]


def test_historique_signale_les_reconstructions_en_echec(v4env, client, db, monkeypatch):  # noqa: F811
    """Une reconstruction qui échoue laisse la page sur l'ancienne version : l'état le dit (30/11/2026 :
    erreur interne de DuckDB, page figée au 28/11 sans alerte)."""
    monkeypatch.setattr(historique, "DATA_DIR", v4env)
    historique.publier()
    con = store.connect(db)
    t = store.ajouter_tache(con, "historique")
    store.finir_tache(con, t, resultat={})
    assert client.get("/v1/historique").json()["echec_publication"] is None
    for _ in range(2):
        t = store.ajouter_tache(con, "historique")
        store.finir_tache(con, t, erreur="InternalException : INTERNAL Error: dict-surviving join\n\nStack Trace: …")
    e = client.get("/v1/historique").json()["echec_publication"]
    assert e["essais"] == 2 and e["erreur"] == "InternalException : INTERNAL Error: dict-surviving join"
    assert e["depuis"] <= e["fin"]
    t = store.ajouter_tache(con, "historique")
    store.finir_tache(con, t, resultat={})
    assert client.get("/v1/historique").json()["echec_publication"] is None


def test_historique_mise_a_jour_a_la_demande(v4env, client, db, monkeypatch):  # noqa: F811
    """Bouton « Mettre à jour » : vérifie d'abord, ne lance que la tâche utile, jamais en double."""
    from test_v4 import NEW, write_snapshot

    monkeypatch.setattr(historique, "DATA_DIR", v4env)
    historique.publier()                                             # extractions 2026-11-01 et 2026-12-01
    con = store.connect(db)

    def finir(t):
        store.finir_tache(con, t, resultat={})

    # à jour : la dernière publication de l'ANS est déjà dans l'historique, rien n'est lancé
    b = historique.lancer_mise_a_jour(con, amont=lambda: "2026-12-01")
    assert b["action"] == "aucune" and "À jour" in b["raison"] and b["tache_id"] is None
    assert con.execute("SELECT count(*) FROM tache").fetchone()[0] == 0
    # data.gouv.fr injoignable : rien n'est lancé, la raison le dit
    def panne():
        raise ConnectionError("réseau")
    b = historique.lancer_mise_a_jour(con, amont=panne)
    assert b["action"] == "aucune" and "non vérifiées" in b["raison"]
    # nouvelle publication de l'ANS : archivage (le worker enchaîne la reconstruction) ; un 2e clic suit la même tâche
    b = historique.lancer_mise_a_jour(con, amont=lambda: "2026-12-03")
    assert b["action"] == "archive" and "2026-12-03" in b["raison"]
    assert store.tache(con, b["tache_id"])["type"] == "archive"
    b2 = historique.lancer_mise_a_jour(con, amont=lambda: "2026-12-03")
    assert b2["action"] == "suivre" and b2["tache_id"] == b["tache_id"]
    finir(b["tache_id"])
    # extraction archivée mais pas publiée : reconstruction, sans interroger data.gouv.fr
    write_snapshot(v4env / "raw" / "rpps", "2026-12-03", NEW)
    b = historique.lancer_mise_a_jour(con, amont=panne)
    assert b["action"] == "historique" and "2026-12-03" in b["raison"] and b["avertissement"] is None
    t = b["tache_id"]
    store.finir_tache(con, t, erreur="InternalException : INTERNAL Error: x")
    t = historique.lancer_mise_a_jour(con, amont=panne)["tache_id"]
    store.finir_tache(con, t, erreur="InternalException : INTERNAL Error: x")
    # deux échecs d'affilée : nouvel essai, avec un avertissement
    b = historique.lancer_mise_a_jour(con, amont=panne)
    assert b["action"] == "historique" and "2 derniers essais" in b["avertissement"]
    finir(b["tache_id"])
    # par l'API (data.gouv.fr remplacé)
    historique.publier()
    monkeypatch.setattr(historique, "publication_amont", lambda: "2026-12-03")
    r = client.post("/v1/historique/mise-a-jour")
    assert r.status_code == 200 and r.json()["action"] == "aucune"
    monkeypatch.setattr(historique, "publication_amont", lambda: "2026-12-09")
    r = client.post("/v1/historique/mise-a-jour").json()
    assert r["action"] == "archive" and client.get(f"/v1/taches/{r['tache_id']}").json()["type"] == "archive"


def test_api_apercu_et_validation(v4env, client):  # noqa: F811
    from prospection.api import cache as api_cache
    api_cache.vider()
    spec = {"zone": {"type": "departements", "codes": ["21"]}}
    a = client.post("/v1/apercu", json=spec).json()
    assert a["sites"] > 0 and a["extraction"] == "2026-12-01" and a["prix"]["fichier_ht"] == 39
    assert set(a["contacts"]) == {"telephone", "siret", "telephone_gestionnaire"}   # v5.3 (R1.5) : aucun e-mail
    filtre = client.post("/v1/apercu", json={**spec, "filtres": {"types_structure": ["centre"]}}).json()
    assert filtre["sites"] < a["sites"] and filtre["retirees_filtres"] > 0
    assert client.post("/v1/apercu", json={"zone": {"type": "national"}}).json()["licence_requise"] is True
    r = client.post("/v1/segments/valider", json={"zone": {"type": "region", "code": "00"}})
    assert r.status_code == 422 and r.headers["content-type"].startswith("application/problem+json")
    assert client.post("/v1/segments/valider", json=spec).json()["version"] == 5


def test_apercu_reutilise_la_correction(v4env, tmp_path, monkeypatch):  # noqa: F811
    """L'aperçu fait la correction une fois (tout le périmètre, sans réseau) et la refait quand une
    entrée change ; les lignes sont celles du calcul limité à la zone."""
    from prospection import fichier
    from prospection.enrich import manuel
    from prospection.perimetre import prepare

    appels = []
    vrai_run = fichier.run
    monkeypatch.setattr(fichier, "run", lambda pr, **kw: appels.append(kw) or vrai_run(pr, **kw))
    monkeypatch.setattr(manuel, "FICHIER", tmp_path / "contacts-manuels.csv")
    spec = segment.SpecV1.model_validate({"zone": {"type": "departements", "codes": ["21"]}})
    pr = prepare()
    a = segment.apercu(spec, pr=pr)
    assert segment.apercu(spec, pr=pr) == a and len(appels) == 1 and appels[0]["departements"] is None
    manuel.FICHIER.write_text("id_structure;champ;valeur\n", encoding="utf-8")     # une entrée change
    segment.apercu(spec, pr=pr)
    assert len(appels) == 2
    _, memo, _ = segment.executer(spec, pr=pr, network=False, memoriser=True)
    _, ref, _ = segment.executer(spec, pr=prepare(), network=False)
    assert sorted(map(tuple, memo)) == sorted(map(tuple, ref)) and len(appels) == 3


# --- L3 réduit : prospection, conversations, commandes, oppositions ---------------------------------

def test_prospects_et_conversations_base_seule_source(client, db, tmp_path, monkeypatch):
    r = client.post("/v1/prospects", json={"segment": "labo", "prenom": "Camille", "nom": "Martin",
                                           "entreprise": "Laboratoire Martin", "code_postal": "21000"})
    assert r.status_code == 201
    pid = r.json()["id"]
    assert client.post("/v1/prospects", json={"segment": "labo", "prenom": "Camille", "nom": "Martin",
                                              "entreprise": "Laboratoire Martin", "code_postal": "21000"}).status_code == 409
    assert client.post("/v1/prospects", json={"segment": "labo", "prenom": "X"}).status_code == 422
    assert client.post("/v1/prospects", json={"segment": "dentiste", "code_postal": "21000"}).status_code == 422
    c = client.post("/v1/conversations", json={"prospect_id": pid, "champs": {"date": "2026-11-23"}}).json()
    assert c["numero"] == 1 and c["champs"]["entreprise"] == "Laboratoire Martin" and c["champs"]["zone"] == "21000:40"
    assert client.patch(f"/v1/conversations/{c['id']}", json={"champs": {"prevente": "peut-être demain"}}).status_code == 422
    assert client.patch(f"/v1/conversations/{c['id']}", json={"champs": {"inconnu": "x"}}).status_code == 422
    assert client.patch("/v1/conversations/999", json={"champs": {}}).status_code == 404
    client.patch(f"/v1/conversations/{c['id']}", json={"champs": {"prevente": "devis signé", "montant": "59"}})
    for i in range(2):
        client.post("/v1/conversations", json={"champs": {"segment": "agent", "date": "2026-11-24", "entreprise": f"Agent {i}",
                                                          "prevente": "payé", "montant": "39,5"}})
    syn = client.get("/v1/synthese").json()
    assert (syn["preventes"], syn["conversations_tenues"], syn["decision"]) == (3, 3, "GO")
    assert syn["montant_prevendu_ht"] == 138.0
    assert {s["segment"]: s["preventes"] for s in syn["par_segment"]}["agent"] == 2
    # un refus de prospect est reporté dans le suivi
    client.patch(f"/v1/prospects/{pid}", json={"opposition": True})
    assert client.get("/v1/conversations").json()[0]["champs"]["opposition"] == "oui"
    assert client.post(f"/v1/prospects/{pid}/messages").status_code == 409
    assert client.post(f"/v1/prospects/{pid}/extrait").status_code == 409
    # les relances lisent la base par défaut ; le tableur n'est qu'un export
    from prospection import conversations, relances

    con = store.connect(db)
    monkeypatch.setattr(store, "CHEMIN", db)
    assert [r["n°"] for r in relances.charger_suivi()] == ["1", "2", "3"]
    x = conversations.exporter(con, tmp_path / "export.xlsx")
    lu = relances.lire_suivi(x)
    assert lu[0]["entreprise"] == "Laboratoire Martin" and lu[0]["prevente"] == "devis signé"
    assert len(lu) == 3
    # suppression : refusée tant que le refus doit rester connu ; sinon la conversation reste, détachée
    assert client.delete(f"/v1/prospects/{pid}").status_code == 409
    autre = client.post("/v1/prospects", json={"segment": "agent", "nom": "Durand", "code_postal": "21000"}).json()["id"]
    c2 = client.post("/v1/conversations", json={"prospect_id": autre, "champs": {"date": "2026-11-25"}}).json()
    assert client.delete(f"/v1/prospects/{autre}").status_code == 204
    assert client.get(f"/v1/prospects/{autre}").status_code == 404
    assert client.delete(f"/v1/prospects/{autre}").status_code == 404
    assert next(x for x in client.get("/v1/conversations").json() if x["id"] == c2["id"])["prospect_id"] is None


def test_prospect_messages_et_extrait(v4env, client, db):  # noqa: F811
    from prospection.api import cache as api_cache

    api_cache.vider()
    pid = client.post("/v1/prospects", json={"segment": "agent", "prenom": "Dominique", "nom": "Bernard",
                                             "zone": "21"}).json()["id"]
    m = client.post(f"/v1/prospects/{pid}/messages").json()
    assert m["sites"] > 0 and "Dominique" in m["invitation"] and m["extraction"] == "2026-12-01"
    assert "« oui »" in m["message"] and "extrait" not in m["message"] and m["remarque"] == ""
    sans_prenom = client.post("/v1/prospects", json={"segment": "labo", "entreprise": "Labo X",
                                                     "code_postal": "21000"}).json()["id"]
    assert "[Prénom]" in client.post(f"/v1/prospects/{sans_prenom}/messages").json()["invitation"]
    r = client.post(f"/v1/prospects/{pid}/extrait")                     # v5.3 (R0.2) : envoi suspendu
    assert r.status_code == 409 and "v5.3" in r.text
    a = client.post(f"/v1/prospects/{pid}/extrait", params={"apercu": "true"}).json()
    assert a["params"] == {"depts": "21", "docx": False, "apercu": True, "prospect_id": pid}


def test_commande_devis_production_livraison_opposition(v4env, client, db, monkeypatch, tout_livrable):  # noqa: F811
    from prospection import fichier, taches, vente, worker
    from prospection.api import cache as api_cache, metier

    import prospection
    from prospection import tracabilite

    # segment.produire lit DATA_DIR du paquet : sans cela, les fichiers du test allaient dans le vrai data/out/
    for mod in (prospection, metier, api_cache, vente, taches, fichier, tracabilite):
        monkeypatch.setattr(mod, "DATA_DIR", v4env)
    monkeypatch.setattr(store, "CHEMIN", db)
    api_cache.vider()
    cl = client.post("/v1/clients", json={"nom": "Laboratoire Martin", "code_postal": "21000",
                                          "commune": "Dijon"}).json()
    spec = {"zone": {"type": "departements", "codes": ["21"]}}
    assert client.post("/v1/commandes", json={"client_id": 999, "spec": spec}).status_code == 404
    assert client.post("/v1/commandes", json={"client_id": cl["id"], "spec": {"zone": {}}}).status_code == 422
    cmd = client.post("/v1/commandes", json={"client_id": cl["id"], "spec": spec, "finalite": "prospection"}).json()
    annee = cmd["numero"][1:5]
    assert cmd["numero"] == f"C{annee}-001" and cmd["prix_ht"] == 39 and cmd["statut"] == "brouillon"
    assert client.post("/v1/commandes", json={"client_id": cl["id"], "spec": spec}).json()["numero"] == f"C{annee}-002"
    d = client.post(f"/v1/commandes/{cmd['id']}/devis").json()
    assert d["fichier"] == f"out/devis/devis-D{annee}-001.pdf" and (v4env / d["fichier"]).exists()
    cmd = client.get(f"/v1/commandes/{cmd['id']}").json()
    assert cmd["statut"] == "devis_envoye" and cmd["devis"] == d["fichier"]
    # production réservée aux commandes payées
    assert client.post(f"/v1/commandes/{cmd['id']}/produire").status_code == 409
    essai = client.post(f"/v1/commandes/{cmd['id']}/produire", params={"essai": "true"}).json()
    assert "commande_id" not in essai["params"]
    client.patch(f"/v1/commandes/{cmd['id']}", json={"statut": "payee"})
    # opposition saisie dans la base : retirée du fichier livré
    o = client.post("/v1/oppositions", json={"type": "id_structure", "valeur": "S1", "source": "courriel"})
    assert o.status_code == 201
    assert client.post("/v1/oppositions", json={"type": "id_structure", "valeur": "S1"}).status_code == 409
    # v5.3 (R4.7) : livraison filigranée au nom du client, chaque ligne inscrite au journal ; fichier de contrôle à part
    t_essai = client.post(f"/v1/commandes/{cmd['id']}/produire", params={"essai": "true"}).json()
    t = client.post(f"/v1/commandes/{cmd['id']}/produire").json()
    con = store.connect(db)
    while (x := store.prendre_tache(con)):
        params = x["params"]
        x["params"] = {**params, "reseau": False, "siret": False}
        worker.executer(con, x)
    essai = store.tache(con, t_essai["id"])
    assert essai["statut"] == "termine" and essai["resultat"]["livraison_id"] is None
    assert Path(essai["resultat"]["fichier"]).name.startswith("APERCU-")
    fini = store.tache(con, t["id"])
    assert fini["statut"] == "termine", fini["erreur"]
    assert fini["resultat"]["retirees_opposition"] >= 1 and fini["resultat"]["livraison_id"]
    livre = v4env / fini["resultat"]["fichier"]
    assert not livre.name.startswith("APERCU-")
    from openpyxl import load_workbook

    wb = load_workbook(livre)
    assert wb.properties.description.startswith("Licence : Laboratoire Martin")
    garde = {r[0]: r[1] for r in wb["Lisez-moi"].iter_rows(values_only=True)}
    assert garde["Destinataire"].startswith("Laboratoire Martin") and "ATTENTION" not in garde
    envoi = con.execute("SELECT * FROM envoi").fetchone()
    assert envoi["export"] == "fichier" and envoi["destinataire"] == "Laboratoire Martin"
    livres = [r["id_structure"] for r in con.execute("SELECT id_structure FROM envoi_ligne")]
    assert livres and len(livres) == envoi["nb_lignes"]
    assert len(client.get(f"/v1/commandes/{cmd['id']}").json()["livraisons"]) == 1
    assert "S1" not in livres                                        # opposé avant : jamais livré
    # art. 19 : une opposition reçue ensuite donne les clients qui ont reçu la ligne, et un brouillon par client
    o2 = client.post("/v1/oppositions", json={"type": "id_structure", "valeur": livres[0], "source": "téléphone"}).json()
    dests = client.get(f"/v1/oppositions/{o2['id']}/propagation").json()
    assert [d["destinataire"] for d in dests] == ["Laboratoire Martin"] and dests[0]["lignes"] == [livres[0]]
    b = client.post(f"/v1/oppositions/{o2['id']}/brouillons").json()
    assert len(b["fichiers"]) == 1 and (v4env / b["fichiers"][0]).read_text().count(livres[0]) == 1
    assert client.get(f"/v1/oppositions/{o.json()['id']}/propagation").json() == []      # S1 jamais livré
    # commande sans client : refusée
    sans = store.ajouter_tache(con, "fichier", {"spec": cmd["spec"], "commande": "X", "commande_id": 999,
                                                "reseau": False, "siret": False})
    worker.executer(con, store.prendre_tache(con))
    assert store.tache(con, sans)["statut"] == "echec"


def test_referentiels_pour_l_interface(client):
    r = client.get("/v1/referentiels").json()
    champs = {c["nom"]: c["choix"] for c in r["champs_conversation"]}
    assert champs["prevente"] == ["non", "devis envoyé", "devis signé", "payé"] and champs["notes"] is None
    assert r["seuil_go"] == 3 and r["objectifs_segment"]["labo"] == 15
    assert {t["valeur"] for t in r["types_structure"]} == {"groupe", "societe", "centre"}          # v5.3 (R4.6)
    assert not {"praticiens", "praticien_concerne", "telephone_rpps"} & set(r["colonnes"])
    assert r["prix"]["fichier_petit"] == 39 and "id_structure" in r["colonnes"]


def test_archive_echec_garde_la_cause(monkeypatch):
    """La tâche archive remonte la fin de stderr de la sous-commande en échec (avant : jetée)."""
    import subprocess

    from prospection import taches

    def faux_run(cmd, **_):
        source = cmd[cmd.index("--source") + 1]
        if source == "bodacc":
            trace = "Traceback (most recent call last):\n  ...\nhttpx.ConnectError: [Errno -3] name resolution\n"
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr=trace)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(taches.subprocess, "run", faux_run)
    with pytest.raises(RuntimeError) as exc:
        taches.archive({}, lambda _: None)
    message = str(exc.value)
    assert "'bodacc': 1" in message and "'rpps': 0" in message
    assert "[bodacc] " in message and "ConnectError" in message
    assert "[rpps]" not in message


def test_alertes_etat_archivage_en_echec(v4env, client, db, monkeypatch):  # noqa: F811
    """/v1/etat signale un dernier archivage en échec (avec la cause) et le silence du RPPS archivé."""
    from prospection import store, worker

    monkeypatch.setattr(historique, "DATA_DIR", v4env)
    con = store.connect(db)
    t = store.ajouter_tache(con, "archive")
    store.finir_tache(con, t, erreur="RuntimeError : échec de l'archivage : {'bodacc': 1}\n[bodacc] httpx.ConnectError: dns")
    alertes = client.get("/v1/etat").json()["alertes"]
    assert any(a.startswith(f"dernier archivage en échec (tâche {t},") and a.endswith("httpx.ConnectError: dns")
               for a in alertes)
    store.finir_tache(con, store.ajouter_tache(con, "archive"), resultat={"codes": {}})
    assert worker.alertes(con, aujourd_hui=_date(2026, 12, 5)) == []               # rattrapé ; trou de 3 jours
    silence = worker.alertes(con, aujourd_hui=_date(2026, 12, 6))                   # fixture : dernière le 01/12
    assert len(silence) == 1 and "archivée depuis 5 jours" in silence[0]           # sans historique publié


def test_worker_archive_au_demarrage_et_reessai_apres_echec(db):
    """Après un arrêt de plusieurs jours, l'archivage part tout de suite ; après un échec (réseau pas
    prêt au démarrage), nouvel essai après 15, 30 puis 60 min ; jamais deux archivages en file."""
    from datetime import datetime, timedelta, timezone

    from prospection import store, worker

    con = store.connect(db)
    t0 = datetime(2026, 11, 24, 8, 0, tzinfo=timezone.utc)
    assert worker._archive_due(con, 2, t0)                                   # jamais archivé
    con.execute("INSERT INTO etat (cle, valeur, maj_le) VALUES ('derniere_archive', '{}', ?)",
                ((t0 - timedelta(days=6)).isoformat(),))
    assert worker._archive_due(con, 2, t0)                                   # machine éteinte 6 jours
    t = store.ajouter_tache(con, "archive")
    assert not worker._archive_due(con, 2, t0)                               # déjà en file
    con.execute("UPDATE tache SET statut = 'echec', fin = ? WHERE id = ?", (t0.isoformat(), t))
    con.execute("UPDATE etat SET maj_le = ? WHERE cle = 'derniere_archive'", (t0.isoformat(),))
    assert not worker._archive_due(con, 2, t0 + timedelta(minutes=14))
    assert worker._archive_due(con, 2, t0 + timedelta(minutes=15))
    for n, attente in ((2, 30), (3, 60)):
        t = store.ajouter_tache(con, "archive")
        con.execute("UPDATE tache SET statut = 'echec', fin = ? WHERE id = ?", (t0.isoformat(), t))
        assert len(worker.echecs_archive(con)) == n
        assert not worker._archive_due(con, 2, t0 + timedelta(minutes=attente - 1))
        assert worker._archive_due(con, 2, t0 + timedelta(minutes=attente))
    t = store.ajouter_tache(con, "archive")                                  # 4e échec : intervalle normal
    con.execute("UPDATE tache SET statut = 'echec', fin = ? WHERE id = ?", (t0.isoformat(), t))
    assert not worker._archive_due(con, 2, t0 + timedelta(minutes=90))
    assert worker._archive_due(con, 2, t0 + timedelta(hours=2))
    t = store.ajouter_tache(con, "archive")
    store.finir_tache(con, t, resultat={})
    assert worker.echecs_archive(con) == []


def test_couverture_publications_rpps(v4env, client, db, monkeypatch):  # noqa: F811
    """Couverture : publications de l'ANS (historique d'activité) contre extractions archivées ;
    une publication manquée est signalée dans /v1/etat, sans alerte (le système continue)."""
    import httpx

    from prospection import datagouv, store
    from prospection.ingest import rpps

    def activite(jour, titre, changes=("url", "checksum", "filesize")):
        return {"created_at": f"{jour}T13:02:09+00:00", "key": "dataset:resource:updated",
                "extras": {"resource_title": titre}, "changes": list(changes)}

    pages = {
        1: {"data": [activite("2026-12-03", "ps-libreacces-personne-activite.txt"),
                     activite("2026-12-02", "ps-libreacces-savoirfaire.txt"),          # autre fichier
                     activite("2026-12-01", "ps-libreacces-personne-activite.txt")],
            "next_page": "https://www.data.gouv.fr/api/1/activity/?page=2"},
        2: {"data": [activite("2026-11-15", "ps-libreacces-personne-activite.txt"),
                     activite("2026-11-02", "ps-libreacces-personne-activite.txt", ["description"]),
                     activite("2026-11-01", "ps-libreacces-personne-activite.txt"),
                     activite("2026-10-30", "ps-libreacces-personne-activite.txt")],   # avant l'archive
            "next_page": "https://www.data.gouv.fr/api/1/activity/?page=3"},
    }

    def handler(request):
        if "/datasets/" in request.url.path:
            return httpx.Response(200, json={"id": "abc"})
        return httpx.Response(200, json=pages[int(request.url.params.get("page", 1))])

    http = httpx.Client(transport=httpx.MockTransport(handler))
    assert datagouv.publications(rpps.DATASET, "ps-libreacces-personne-activite", "2026-11-01", client=http) == [
        "2026-11-01", "2026-11-15", "2026-12-01", "2026-12-03"]
    c = rpps.couverture(client=http)                         # fixture : archivées 01/11 et 01/12
    assert c["manquees"] == ["2026-11-15", "2026-12-03"]

    con = store.connect(db)
    t = store.ajouter_tache(con, "archive")
    store.finir_tache(con, t, resultat={"codes": {}, "couverture": c})
    e = client.get("/v1/etat").json()
    assert e["couverture"]["publiees"] == 4 and e["couverture"]["archivees"] == 2
    assert e["couverture"]["manquees"] == ["2026-11-15", "2026-12-03"]
    assert not any("2026-11-15" in a for a in e["alertes"])


def test_historique_succession(tmp_path):
    """L'ANS change l'identifiant d'un cabinet ou le scinde (cas réel : CABINET DU DR MAGNAN, Chamonix,
    19 -> 20/11/2026), ou rattache un praticien à la structure d'un confrère à la même adresse : ce n'est
    ni une disparition ni une apparition, mais une succession (avec déménagement si l'adresse change)."""
    X = ("X", "225 RUE PACCARD", "74400", None, ["r1"], ["r1", "r2"])
    Y1 = ("Y1", "225 Rue du Docteur Paccard", "74400", None, ["r1"], ["r1"])      # nom de voie réécrit
    Y2 = ("Y2", "225 Rue du Docteur Paccard", "74400", None, ["r2"], ["r2"])
    M = ("M", "4 rue des reservoirs", "94410", None, ["r3"], ["r3"])
    N = ("N", "24 avenue des canadiens", "94410", None, ["r3"], ["r3"])           # vrai déménagement
    F = ("F", "27 RUE LECLERC", "76410", None, [], ["r4"])                         # sans décideur
    G = ("G", "27 rue du Maréchal Leclerc", "76410", None, ["r5"], ["r5"])
    G2 = ("G", "27 rue du Maréchal Leclerc", "76410", None, ["r5"], ["r5", "r4"])  # fusion à la même adresse
    S = ("S", "1 rue a", "21000", None, ["r6"], ["r6", "r7"])                      # vraie fermeture
    T = ("T", "9 rue b", "21000", None, ["r8"], ["r8", "r7"])                      # salarié parti ailleurs
    U = ("U", "3 rue c", "21000", None, ["r9"], ["r9"])
    jours = {
        "2026-11-19": [X, M, F, G, S, U],
        "2026-11-20": [Y1, Y2, N, G2, U],
        "2026-11-22": [Y1, Y2, N, G2, U, T],
        "2026-11-24": [Y1, Y2, N, G2, U, T],
    }
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path, jours))
    ev = {(str(j), t, i, p) for j, t, i, p in con.execute(
        "SELECT jour, type, id_structure, id_precedent FROM evenement WHERE rpps IS NULL").fetchall()}
    assert ("2026-11-20", "succession", "Y1", "X") in ev and ("2026-11-20", "succession", "Y2", "X") in ev
    assert ("2026-11-20", "succession", "N", "M") in ev and ("2026-11-20", "demenage", "N", "M") in ev
    assert ("2026-11-20", "succession", "G", "F") in ev
    assert not any(t == "demenage" and i in ("Y1", "Y2", "G") for _, t, i, _ in ev)
    assert not any(t == "apparu" and i in ("Y1", "Y2", "N") for _, t, i, _ in ev)
    assert {i for _, t, i, _ in ev if t == "disparu"} == {"S"}
    assert ("2026-11-22", "apparu", "T", None) in ev                  # r7 n'est décideur ni dans S ni dans T
    statut = {i: (s, r) for i, s, r in con.execute(
        "SELECT id_structure, statut, remplacee_par FROM structure").fetchall()}
    assert statut["X"] == ("remplacée", ["Y1", "Y2"]) and statut["F"] == ("remplacée", ["G"])
    assert statut["S"] == ("disparue", None)


def test_historique_detachement(tmp_path):
    """L'ANS retire la structure mais garde la ligne d'activité libérale du praticien, sans structure
    (cas réels : SELARL MAUD COTRET, Reims ; SELARL DOCTEUR AMELIE REIBEL DOMERGUE, Paris 16e, 19 -> 20/11/2026) :
    la structure est « détachée », pas disparue. Rattachée plus tard à une nouvelle structure (cas réel :
    Cabinet du Dr CHABBERT -> SELAS DR CHABBERT, 4 extractions plus tard) : succession."""
    K = ("K", "1 PLACE PAUL JAMOT", "51100", "0326", ["r1"], ["r1", "r2"])           # reste détachée
    L = ("L", "884 Avenue du Chemin Neuf", "34190", None, ["r3"], ["r3"])
    L2 = ("L2", "884 Avenue du Chemin Neuf", "34190", None, ["r3"], ["r3"])          # rattachement au 5e jour
    P = ("P", "2 rue p", "21000", None, ["r4"], ["r4"])                              # ligne sans structure déjà là
    Q = ("Q", "3 rue q", "21000", None, ["r5"], ["r5"])                              # détachée puis plus rien
    U = ("U", "9 rue u", "21000", None, ["r9"], ["r9"])
    jours = {"2026-11-19": [K, L, P, Q, U], "2026-11-20": [U], "2026-11-22": [U], "2026-11-24": [U],
             "2026-11-25": [L2, U], "2026-11-26": [L2, U]}
    sans = {"2026-11-19": {"r4": 1},
            "2026-11-20": {"r1": 1, "r3": 1, "r4": 1, "r5": 1},
            "2026-11-22": {"r1": 1, "r3": 1, "r4": 1, "r5": 1},
            "2026-11-24": {"r1": 1, "r3": 1, "r4": 1, "r5": 1},
            "2026-11-25": {"r1": 1, "r4": 1},
            "2026-11-26": {"r1": 1, "r4": 1}}
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path, jours, sans))
    ev = {(str(j), t, i) for j, t, i in con.execute(
        "SELECT jour, type, id_structure FROM evenement WHERE type <> 'praticien_nouveau'").fetchall()}
    assert ("2026-11-24", "detachee", "K") in ev and not any(i == "K" and t == "disparu" for _, t, i in ev)
    assert ("2026-11-24", "detachee", "L") in ev and ("2026-11-25", "succession", "L2") in ev
    assert not any(i in ("L", "L2") and t in ("disparu", "apparu") for _, t, i in ev)
    assert ("2026-11-24", "disparu", "P") in ev and not any(i == "P" and t == "detachee" for _, t, i in ev)
    assert ("2026-11-24", "detachee", "Q") in ev and ("2026-11-25", "disparu", "Q") in ev
    statut = {i: (s, r) for i, s, r in con.execute(
        "SELECT id_structure, statut, rpps_detache FROM structure").fetchall()}
    assert statut["K"] == ("détachée", "r1") and statut["P"] == ("disparue", None)
    assert statut["Q"] == ("disparue", None) and statut["L"][0] == "remplacée"


def test_historique_detachement_egalite_deterministe(tmp_path):
    """Deux décideurs détachés aussi longtemps : le décideur retenu est toujours le même (plus petit RPPS),
    sinon chaque republication de l'historique changeait au hasard statut et détail (constaté le 01/12/2026)."""
    K = ("K", "1 rue k", "21000", None, ["r7", "r2", "r5"], ["r7", "r2", "r5"])
    U = ("U", "9 rue u", "21000", None, ["r9"], ["r9"])
    jours = {"2026-11-19": [K, U], "2026-11-20": [U], "2026-11-22": [U]}
    sans = {j: {"r7": 1, "r2": 1, "r5": 1} for j in ("2026-11-20", "2026-11-22")}
    snaps = _snapshots(tmp_path, jours, sans)
    for _ in range(5):
        con = duckdb.connect()
        historique.construire(con, snaps)
        assert con.execute("SELECT rpps FROM detachement WHERE id_structure = 'K'").fetchall() == [("r2",)]
        assert con.execute("SELECT rpps_detache FROM structure WHERE id_structure = 'K'").fetchall() == [("r2",)]


def test_historique_detachee_des_la_premiere_absence(tmp_path):
    """Statut « détachée » (structure livrée) dès la première extraction sans structure ; l'événement,
    lui, attend DELAI_DISPARU extractions comme une disparition."""
    K = ("K", "1 rue k", "21000", None, ["r1"], ["r1"])
    U = ("U", "9 rue u", "21000", None, ["r9"], ["r9"])
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path, {"2026-11-19": [K, U], "2026-11-20": [U]},
                                          {"2026-11-20": {"r1": 1}}))
    assert con.execute("SELECT statut FROM structure WHERE id_structure = 'K'").fetchall() == [("détachée",)]
    assert con.execute("SELECT count(*) FROM evenement WHERE type IN ('detachee', 'disparu')").fetchone()[0] == 0


def test_perimetre_ajoute_les_detachees(tmp_path, monkeypatch):
    """Les structures détachées de la version d'historique sont livrées telles qu'à leur dernière présence."""
    from prospection import perimetre

    version = tmp_path / "v"
    version.mkdir()
    duckdb.sql("SELECT * FROM (VALUES ('K', '1 PLACE PAUL JAMOT', '51100', 'détachée', DATE '2026-11-19'), "
               "('D', '2 rue d', '21000', 'disparue', DATE '2026-11-19'), "
               "('A', '3 rue a', '21000', 'présente', DATE '2026-11-25')) "
               "t(id_structure, adresse, code_postal, statut, last_seen)").write_parquet(str(version / "structure.parquet"))
    con = duckdb.connect()
    con.execute("CREATE TABLE structures AS SELECT 'A' AS id_structure, '3 rue a' AS adresse, '21000' AS code_postal, "
                "'0380' AS telephone_rpps")
    assert perimetre.ajouter_detachees(con, version, "2026-11-25") == 1
    lignes = con.execute("SELECT id_structure, adresse, detachee, derniere_presence_rpps FROM structures "
                         "ORDER BY 1").fetchall()
    assert lignes == [("A", "3 rue a", False, _date(2026, 11, 25)), ("K", "1 PLACE PAUL JAMOT", True, _date(2026, 11, 19))]
    con.execute("CREATE TABLE s2 AS SELECT 'A' AS id_structure")
    assert perimetre.ajouter_detachees(con, None, "2026-11-25", "s2") == 0      # pas d'historique pour ce jour


def test_historique_site_en_etablissement():
    """01/12/2026 : chirurgienne orale à la « CLINIQUE DE L ATLANTIQUE » (complément d'adresse), non confirmée
    par le standard : signalée. « rue de l'Hôpital » et une « clinique dentaire » ne le sont pas."""
    con = duckdb.connect()
    cas = [("CLINIQUE DE L ATLANTIQUE", "26 RUE DU MOULIN DES JUSTICES", "CLINIQUE DE L ATLANTIQUE"),
           ("Centre Hospitalier de Lens", "99 rue x", "Centre Hospitalier de Lens"),
           (None, "POLYCLINIQUE STE MARGUERITE", "POLYCLINIQUE STE MARGUERITE"),
           (None, "34 BOULEVARD DE L'HÔPITAL", None),
           ("CLINIQUE DENTAIRE MUTUALISTE", "1 rue y", None),
           ("CLINIQUET", "1 rue z", None),
           (None, None, None)]
    for complement, adresse, attendu in cas:
        assert con.execute(f"SELECT {historique._etablissement_sql('c', 'a')} FROM (SELECT ?::VARCHAR c, ?::VARCHAR a)",
                           [complement, adresse]).fetchone()[0] == attendu, (complement, adresse)



def test_historique_categories_pour_un_labo(tmp_path, monkeypatch):
    """01/12/2026 : un collaborateur devenu titulaire au même cabinet (même code postal et même numéro, adresse
    écrite autrement) est une reprise ; ailleurs, une installation ; un nouveau site, un nouveau lieu ;
    un « déménagement » depuis une adresse vide et un rattachement sont administratifs."""
    d = tmp_path / "historique" / "versions" / "v1"
    d.mkdir(parents=True)
    (tmp_path / "historique" / "COURANT").write_text("v1")
    con = duckdb.connect()
    con.execute("CREATE TABLE s AS SELECT * FROM (VALUES "
                "('R', '65 AVENUE JEAN JAURES', '30900'), ('I', '43 Bd René Coty', '26200'), "
                "('N', '26 Avenue Joffre', '92380'), ('D', '2 rue x', '97229'), ('A', '1 rue a', '21000'), "
                "('P', '3 rue p', '21000'), ('Z', '4 rue z', '21000'), ('C', '5 rue c', '21000')) "
                "t(id_structure, adresse, code_postal)")
    con.execute("CREATE TABLE s2 AS SELECT *, id_structure AS raison_sociale, NULL::VARCHAR enseigne, "
                "NULL::VARCHAR commune, NULL::VARCHAR code_commune, 'cabinet individuel' type_structure, "
                "NULL::VARCHAR telephone_rpps, 'présente' statut FROM s")
    con.execute(f"COPY s2 TO '{d / 'structure.parquet'}' (FORMAT parquet)")
    con.execute("CREATE TABLE e AS SELECT jour::DATE jour, type, id_structure, NULL::VARCHAR rpps, "
                "NULL::DATE jour_precedent, '21' departement, code_postal, detail, NULL::VARCHAR id_precedent "
                "FROM (VALUES "
                "('2026-11-26', 'apparu', 'R', '30900', 'collaborateur ou salarié devenu décideur : 1 exerçait à "
                "SELARL PAUL, 65 Avenue Jean-Jaurès, 30900'), "
                "('2026-12-01', 'apparu', 'I', '26200', 'collaborateur ou salarié devenu décideur : 2 exerçait à "
                "SELARL DUC, 159 BIS CHEMIN DES CONTREBANDIERS, 26200'), "
                "('2026-11-28', 'apparu', 'N', '92380', 'nouveau site : 3 déjà décideur de SELARL D, 19 RUE M, 95180'), "
                "('2026-12-01', 'demenage', 'D', '97229', 'adresse précédente : |97229'), "
                "('2026-11-26', 'rattachee', 'A', '21000', 'x'), ('2026-11-26', 'praticien_nouveau', 'P', '21000', ''), "
                "('2026-11-26', 'disparu', 'Z', '21000', ''), ('2026-11-26', 'contact_modifie', 'C', '21000', '')"
                ") t(jour, type, id_structure, code_postal, detail)")
    con.execute(f"COPY e TO '{d / 'evenement.parquet'}' (FORMAT parquet)")
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)
    cat = {e["id_structure"]: e["categorie"] for e in historique.evenements(limite=None)}
    assert cat == {"R": "reprise", "I": "installation", "N": "nouveau_lieu", "D": "administratif",
                   "A": "administratif", "P": "equipe", "Z": "depart", "C": "contact"}
    assert {e["id_structure"] for e in historique.evenements(limite=None, categories_=["reprise", "installation"])} == {"R", "I"}


def test_historique_sous_types(tmp_path, monkeypatch):
    """v4.13 (plan de classification, K1) : la structure d'origine d'un nouveau cabinet est gardée dans
    ``id_precedent`` ; à la lecture, son statut actuel donne le sous-type. Origine toujours inscrite : passage au
    statut de titulaire, deuxième site ; origine disparue : reprise, déménagement. Priorité = celle du sous-type."""
    O1 = ("O1", "1 rue o", "21000", None, ["r1"], ["r1", "r2"])     # r2 collaborateur, devient titulaire sur place
    P1 = ("P1", "1 rue o", "21000", None, ["r2"], ["r2"])
    O2 = ("O2", "5 rue q", "21000", None, ["r3"], ["r3", "r4"])     # r4 collaborateur ; O2 disparaît ensuite
    P2 = ("P2", "5 rue q", "21000", None, ["r4"], ["r4"])
    D1 = ("D1", "7 rue d", "21000", None, ["r5"], ["r5"])           # r5 ouvre un second cabinet, garde le premier
    N1 = ("N1", "8 rue e", "21000", None, ["r5"], ["r5"])
    D2 = ("D2", "9 rue f", "21000", None, ["r6"], ["r6"])           # r6 ouvre ailleurs, le premier disparaît
    N2 = ("N2", "10 rue g", "21000", None, ["r6"], ["r6"])
    jours = {"2026-11-01": [O1, O2, D1, D2], "2026-11-02": [O1, O2, D1, D2, P1, P2, N1, N2],
             "2026-11-03": [O1, D1, P1, P2, N1, N2], "2026-11-04": [O1, D1, P1, P2, N1, N2],
             "2026-11-05": [O1, D1, P1, P2, N1, N2], "2026-11-06": [O1, D1, P1, P2, N1, N2]}
    con = duckdb.connect()
    historique.construire(con, _snapshots(tmp_path / "snap", jours))
    d = tmp_path / "historique" / "versions" / "v1"
    d.mkdir(parents=True)
    (tmp_path / "historique" / "COURANT").write_text("v1")
    con.execute(f"COPY evenement TO '{d / 'evenement.parquet'}' (FORMAT parquet)")
    cols = {c[0] for c in con.execute("DESCRIBE structure").fetchall()}
    manque = [c for c in ("raison_sociale", "enseigne", "commune", "code_commune", "type_structure", "telephone_rpps")
              if c not in cols]                                     # absentes des instantanés fictifs
    con.execute(f"COPY (SELECT *{''.join(f', NULL::VARCHAR AS {c}' for c in manque)} FROM structure) "
                f"TO '{d / 'structure.parquet'}' (FORMAT parquet)")
    statut = dict(con.execute("SELECT id_structure, statut FROM structure").fetchall())
    assert statut["O2"] == "remplacée" and statut["D2"] == "disparue"     # O2 : fusion avec P2, même adresse
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)
    ev = {e["id_structure"]: e for e in historique.evenements(limite=None, types=["apparu"])}
    assert {i: (e["id_precedent"], e["categorie"], e["sous_type"], e["priorite"]) for i, e in ev.items()} == {
        "P1": ("O1", "reprise", "passage_titulaire", 2), "P2": ("O2", "reprise", "reprise", 2),
        "N1": ("D1", "nouveau_lieu", "deuxieme_site", 2), "N2": ("D2", "nouveau_lieu", "demenage", 3)}
    assert ev["N2"]["sous_type_libelle"] == "Déménagement"
    filtre = historique.evenements(limite=None, sous_types=["reprise", "deuxieme_site"])
    assert {e["id_structure"] for e in filtre} == {"P2", "N1"}
    with pytest.raises(ValueError):
        historique.evenements(sous_types=["inconnu"])


def test_sous_types_coherents():
    """Chaque catégorie d'événement a au moins un sous-type ; sa priorité est la plus forte de ses sous-types ;
    le contact n'est plus dans le fichier client (D3) ; l'API connaît les mêmes codes."""
    from typing import get_args

    from prospection.api.schemas import SousTypeEvenement
    for c in (*categories.CATEGORIES, categories.ADMINISTRATIF):
        assert c.sous_types
        prios = [s.priorite for s in c.sous_types if s.priorite is not None]
        assert c.priorite == (min(prios) if prios else None)
    assert not categories.PAR_CODE["contact"].dans_fichier
    assert set(get_args(SousTypeEvenement)) == set(categories.CODES_SOUS_TYPE)


def _publier_fictif(con, tmp_path):
    """Écrit les tables de ``con`` comme version courante d'un historique fictif sous ``tmp_path``."""
    d = tmp_path / "historique" / "versions" / "v1"
    d.mkdir(parents=True, exist_ok=True)
    (tmp_path / "historique" / "COURANT").write_text("v1")
    for t in historique.TABLES:
        if t != "structure":
            con.execute(f"COPY {t} TO '{d / (t + '.parquet')}' (FORMAT parquet)")
    cols = {c[0] for c in con.execute("DESCRIBE structure").fetchall()}
    manque = [c for c in ("raison_sociale", "enseigne", "commune", "code_commune", "type_structure", "telephone_rpps")
              if c not in cols]
    con.execute(f"COPY (SELECT *{''.join(f', NULL::VARCHAR AS {c}' for c in manque)} FROM structure) "
                f"TO '{d / 'structure.parquet'}' (FORMAT parquet)")


def test_historique_k2_adresse_occupee_et_evenement_lie(tmp_path, monkeypatch):
    """v4.13 (K2) : un confrère venu d'ailleurs s'installe à l'adresse d'un cabinet qui quitte le RPPS : une reprise
    et un départ « avec successeur », un même ``id_evenement`` stable d'une reconstruction à l'autre ; une
    installation parmi d'autres dentistes est « adresse déjà occupée » ; seul, « nouvelle adresse » ; un départ sans
    arrivée à son adresse est « sans successeur »."""
    O = ("O", "1 rue a", "21000", None, ["r1"], ["r1"])        # part : repris par r9, venu d'ailleurs
    N = ("N", "1 Rue A", "21000", None, ["r9"], ["r9"])
    G = ("G", "5 rue g", "21000", None, ["r2"], ["r2"])        # reste ; r3 s'installe à son compte à côté de lui
    H = ("H", "5 rue g", "21000", None, ["r3"], ["r3"])
    K = ("K", "9 rue k", "21000", None, ["r4"], ["r4"])        # seul à son adresse
    Z = ("Z", "7 rue z", "21000", None, ["r5"], ["r5"])        # ferme
    jours = {"2026-11-01": [O, G, Z], "2026-11-02": [O, G, Z, N, H, K]}
    for j in ("2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06"):
        jours[j] = [G, N, H, K]
    snaps = _snapshots(tmp_path / "snap", jours)
    con = duckdb.connect()
    historique.construire(con, snaps)
    lien = con.execute("SELECT id_evenement, id_structure, role, id_lie FROM lien_evenement ORDER BY role").fetchall()
    assert [(i, r, l) for _, i, r, l in lien] == [("N", "arrivee", "O"), ("O", "depart", "N")]
    assert lien[0][0] == lien[1][0]
    con2 = duckdb.connect()
    historique.construire(con2, snaps)
    assert con2.execute("SELECT id_evenement FROM lien_evenement").fetchall()[0][0] == lien[0][0]   # stable
    _publier_fictif(con, tmp_path)
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)
    ev = {(e["id_structure"], e["type"]): e for e in historique.evenements(limite=None)}
    vu = {k: (e["categorie"], e["sous_type"], e["fiabilite"], e["id_ancien_cabinet"])
          for k, e in ev.items() if k[1] in ("apparu", "disparu")}
    assert vu == {("N", "apparu"): ("reprise", "reprise", "probable", "O"),
                  ("O", "disparu"): ("depart", "avec_successeur", "probable", "N"),
                  ("H", "apparu"): ("installation", "adresse_occupee", "probable", None),
                  ("K", "apparu"): ("installation", "nouvelle_adresse", "sur", None),
                  ("Z", "disparu"): ("depart", "sans_successeur", "probable", None)}
    assert ev[("N", "apparu")]["id_evenement"] == ev[("O", "disparu")]["id_evenement"] == lien[0][0]
    assert ev[("H", "apparu")]["nb_structures_adresse_avant"] == 1 and ev[("K", "apparu")]["nb_structures_adresse_avant"] == 0
    assert ev[("N", "apparu")]["priorite"] == 2 and ev[("K", "apparu")]["priorite"] == 1
    # une version publiée avant K2 (sans les nouvelles tables) se lit encore
    for t in ("lien_evenement", "adresse_avant"):
        (tmp_path / "historique" / "versions" / "v1" / f"{t}.parquet").unlink()
    e = {(x["id_structure"], x["type"]): x for x in historique.evenements(limite=None)}
    assert e[("N", "apparu")]["sous_type"] == "nouvelle_adresse" and e[("O", "disparu")]["sous_type"] == "sans_successeur"


def test_historique_k3_arrivees_filtre_prudent(tmp_path, monkeypatch):
    """v4.13 (K3) : un praticien qui rejoint une structure déjà présente est une « Arrivée » s'il vient d'un cabinet à
    une autre adresse ou s'il est nouveau au RPPS ; inscrit sans structure la veille, venu d'un autre cabinet à la
    même adresse ou salarié d'un centre : Administratif (filtre prudent). Un décideur absent du RPPS reste
    « praticien_nouveau ». Catégorie masquée par défaut et hors fichier client."""
    #         id     adresse      dec      praticiens                         centre
    veille = [("E", "1 rue e", ["r1"], ["r1"], False), ("F", "9 rue f", ["r2"], ["r2"], False),
              ("M", "1 rue e", ["r4"], ["r4"], False), ("C", "3 rue c", ["r8"], ["r8"], True),
              ("G", "5 rue g", ["r7"], ["r7"], False)]
    jour = [("E", "1 rue e", ["r1", "r6"], ["r1", "r2", "r3", "r4", "r5", "r6"], False),
            ("F", "9 rue f", ["r2"], ["r2"], False), ("M", "1 rue e", ["r4"], ["r4"], False),
            ("C", "3 rue c", ["r8"], ["r8", "r7"], True), ("G", "5 rue g", ["r7"], ["r7"], False)]
    modes = {("C", "r7"): "S"}
    snaps = {}
    for j, lignes, sans in (("2026-11-01", veille, ["r3"]), ("2026-11-02", jour, [])):
        dj = tmp_path / "snap" / j
        dj.mkdir(parents=True)
        con = duckdb.connect()
        con.execute("CREATE TABLE t (id_structure VARCHAR, departement VARCHAR, adresse VARCHAR, code_postal VARCHAR, "
                    "telephone_rpps VARCHAR, email_rpps VARCHAR, raison_sociale VARCHAR, rpps_decideurs VARCHAR[], "
                    "rpps_praticiens VARCHAR[], est_centre BOOLEAN)")
        con.execute("CREATE TABLE a (rpps VARCHAR, nom VARCHAR, mode VARCHAR, secteur VARCHAR, id_structure VARCHAR, "
                    "raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, commune VARCHAR)")
        for i, adr, dec, prat, centre in lignes:
            con.execute("INSERT INTO t VALUES (?, '21', ?, '21000', NULL, NULL, ?, ?, ?, ?)", [i, adr, i, dec, prat, centre])
            for r in prat:
                con.execute("INSERT INTO a VALUES (?, ?, ?, 'SA07', ?, ?, ?, '21000', 'DIJON')",
                            [r, r, modes.get((i, r), "L"), i, i, adr])
        con.execute("CREATE TABLE s (rpps VARCHAR, n BIGINT)")
        for r in sans:
            con.execute("INSERT INTO s VALUES (?, 1)", [r])
            con.execute("INSERT INTO a VALUES (?, ?, 'L', 'SA07', NULL, NULL, NULL, '21000', 'DIJON')", [r, r])
        con.execute(f"COPY t TO '{dj / 'structures.parquet'}' (FORMAT parquet)")
        con.execute(f"COPY a TO '{dj / historique.ACTIVITES}' (FORMAT parquet)")
        con.execute(f"COPY s TO '{dj / historique.SANS_STRUCTURE}' (FORMAT parquet)")
        snaps[j] = dj / "structures.parquet"
    con = duckdb.connect()
    historique.construire(con, snaps)
    origines = dict(con.execute("SELECT rpps, origine FROM arrivee").fetchall())
    assert origines == {"r2": "autre_adresse", "r3": "sans_structure", "r4": "meme_adresse", "r5": "nouveau_rpps",
                        "r7": "autre_adresse"}                    # r6 : décideur nouveau au RPPS, praticien_nouveau
    _publier_fictif(con, tmp_path)
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)
    ev = {e["rpps"]: e for e in historique.evenements(limite=None) if e["type"] in ("arrivee", "praticien_nouveau")}
    assert {r: (e["type"], e["categorie"]) for r, e in ev.items()} == {
        "r2": ("arrivee", "arrivee"), "r5": ("arrivee", "arrivee"), "r3": ("arrivee", "administratif"),
        "r4": ("arrivee", "administratif"), "r7": ("arrivee", "administratif"), "r6": ("praticien_nouveau", "equipe")}
    assert ev["r2"]["fiabilite"] == "a_verifier" and ev["r2"]["id_ancien_cabinet"] == "F"
    assert "second lieu" in ev["r2"]["detail"] and ev["r2"]["priorite"] == 3
    assert "arrivee" not in categories.CODES_PAR_DEFAUT and not categories.PAR_CODE["arrivee"].dans_fichier


def test_spec_v2_filtres_evenement():
    """v4.13 (K4, D1) : la spécification v2 filtre sur l'événement de la structure ; le périmètre complet reste le
    défaut ; « seulement_changements » retire les structures « Établi »."""
    from prospection import fichier
    idx = {c: i for i, c in enumerate(fichier.COLUMNS)}

    def ligne(ev, st):
        r = [None] * len(fichier.COLUMNS)
        r[idx["evenement"]], r[idx["sous_type"]], r[idx["specialites"]] = ev, st, ""
        return r
    rows = {"I": ligne("Installation", "Nouvelle adresse"), "R": ligne("Reprise d'un cabinet", "Passage au statut de titulaire"),
            "E": ligne("Établi", ""), "N": ligne("Nouveau lieu", "Déménagement")}

    def garde(filtres):
        s = segment.charger({"zone": {"type": "national"}, "filtres": filtres})
        ok = segment._garder(s, idx)
        return {k for k, r in rows.items() if ok(r)}
    assert garde({}) == set(rows)
    assert garde({"seulement_changements": True}) == {"I", "R", "N"}
    assert garde({"evenements": ["installation", "etabli"]}) == {"I", "E"}
    assert garde({"sous_types": ["passage_titulaire", "demenage"]}) == {"R", "N"}
    assert "seulement les structures avec un changement" in segment.resume_filtres(
        segment.charger({"zone": {"type": "national"}, "filtres": {"seulement_changements": True}}))
    for invalide in ({"evenements": ["depart"]}, {"sous_types": ["arrivee"]}):     # hors fichier client
        with pytest.raises(ValueError):
            segment.charger({"zone": {"type": "national"}, "filtres": invalide})


def test_profils_export_api(client):
    """Plan export terrain, lot 1 : lister, dupliquer Terrain, modifier, renommer, supprimer ; intégrés intouchables."""
    profils = client.get("/v1/profils-export/mouvements").json()
    assert [p["nom"] for p in profils] == ["Terrain", "Complet"] and all(p["lecture_seule"] for p in profils)
    assert "rpps" in {c["code"] for c in profils[1]["detail"]}                     # D7 : Complet client compris
    interne = client.get("/v1/profils-export/mouvements", params={"version": "interne"}).json()
    assert "rpps" in {c["code"] for c in interne[1]["detail"]}
    copie = {**profils[0], "nom": "Labo Dupont", "lecture_seule": False}
    copie["a_faire"] = [c for c in copie["a_faire"] if c["code"] != "telephone_source"]
    r = client.post("/v1/profils-export/mouvements", json=copie)
    assert r.status_code == 201 and r.json()["nom"] == "Labo Dupont" and not r.json()["lecture_seule"]
    assert client.post("/v1/profils-export/mouvements", json=copie).status_code == 409
    assert client.post("/v1/profils-export/mouvements", json={**copie, "nom": "Terrain"}).status_code == 409
    sans_suivi = {**copie, "nom": "X", "a_faire": [c for c in copie["a_faire"] if c["code"] != "resultat"]}
    assert client.post("/v1/profils-export/mouvements", json=sans_suivi).status_code == 422
    assert client.put("/v1/profils-export/mouvements/Terrain", json=copie).status_code == 409
    assert client.put("/v1/profils-export/mouvements/Personne", json={**copie, "nom": "Y"}).status_code == 404
    r = client.put("/v1/profils-export/mouvements/Labo Dupont", json={**copie, "nom": "Labo Durand"})
    assert r.status_code == 200
    assert [p["nom"] for p in client.get("/v1/profils-export/mouvements").json()] == ["Terrain", "Complet", "Labo Durand"]
    fichier_ = client.get("/v1/profils-export/fichier").json()                   # fichier client : lot 1 bis
    assert [p["nom"] for p in fichier_] == ["Terrain", "Complet"] and "cabinets" in fichier_[0]
    assert client.post("/v1/profils-export/fichier", json=copie).status_code == 409  # profil d'historique : refusé
    assert client.get("/v1/profils-export/autre").status_code == 422
    assert client.delete("/v1/profils-export/mouvements/Complet").status_code == 409
    assert client.delete("/v1/profils-export/mouvements/labo durand").status_code == 204
    assert client.delete("/v1/profils-export/mouvements/labo durand").status_code == 404


def test_route_fraicheur(client):
    from prospection import fraicheur

    r = client.get("/v1/sources/fraicheur")
    assert r.status_code == 200 and {x["source"] for x in r.json()} == {s.code for s in fraicheur.SOURCES}


def test_routes_concurrents(client, db, tmp_path, monkeypatch):
    import prospection

    monkeypatch.setattr(prospection, "DATA_DIR", tmp_path)
    r = client.get("/v1/concurrents", params={"departement": ["21"]})
    assert r.status_code == 200 and set(r.json()) == {"alertes", "indices", "ecartes"}
    assert client.get("/v1/concurrents", params={"commune": "abc"}).status_code == 422
    e = client.get("/v1/concurrents/export", params={"departement": ["21"]})
    assert e.status_code == 200 and e.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert list((tmp_path / "out" / "concurrents").glob("*.xlsx"))

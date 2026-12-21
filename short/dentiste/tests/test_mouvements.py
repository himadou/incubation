"""Vue lisible de l'historique pour un labo (plan export historique, lots 1 et 2). Praticiens fictifs."""

from __future__ import annotations

import json
import re
from collections import Counter

import duckdb
import pytest
from pydantic import ValidationError
from openpyxl import load_workbook

from prospection import categories, export_mouvements, historique, mouvements, opposition
from prospection.export_mouvements import ConfigExport

# 61200 : plusieurs communes ; 61600 : La Ferté-Macé ; 14700 : Falaise ; 21000 : Dijon, hors zone
REF = {
    "61006": {"nom": "Argentan", "lat": 48.74, "lon": -0.02, "codes_postaux": ["61200"]},
    "61474": {"nom": "Sévigny", "lat": 48.77, "lon": 0.00, "codes_postaux": ["61200"]},
    "14258": {"nom": "Falaise", "lat": 48.89, "lon": -0.20, "codes_postaux": ["14700"]},
    "21231": {"nom": "Dijon", "lat": 47.32, "lon": 5.04, "codes_postaux": ["21000"]},
    "75056": {"nom": "Paris", "lat": 48.86, "lon": 2.34, "codes_postaux": ["75012", "75013"]},
    "75112": {"nom": "Paris 12e Arrondissement", "lat": 48.84, "lon": 2.40, "codes_postaux": ["75012"]},
}


def S(n: int) -> str:
    return f"R{n:014d}"


def P(n: int) -> str:
    return f"1{n:010d}"


PRENOMS = {P(1): ("ANNE-LISE", "DURAND"), P(2): ("BRUNO", "DE LA TOUR"), P(3): ("CHLOE", "PETIT"), P(4): ("DENIS", "ROUX"),
           P(5): ("EVA", "BLANC"), P(6): ("FARID", "NOIR"), P(7): ("GAELLE", "VERT"), P(8): ("HUGO", "GRIS"),
           P(9): ("INES", "ROSE"), P(10): ("JEAN", "BRUN"), P(11): ("KARIM", "BLEU"), P(12): ("LEA", "MAUVE"),
           P(14): ("NINA", "OCRE"), P(15): ("OSCAR", "BEIGE"), P(16): ("PAUL", "CYAN")}
# (id, raison sociale, adresse, cp, code commune, téléphone, titulaires)
VILLE = (S(1), "CABINET DU DR DURAND", "23 RUE DE CHAMPAGNE", "61200", "61006", "+33 0233000001", [P(1)])
VILLE2 = (S(1), "CABINET DU DR DURAND", "8 rue de Champagne", "61200", None, None, [P(1)])        # déménage sur place
PART = (S(2), "SELARL TOUR", "1 rue A", "61200", None, "0233000002", [P(2)])
LOIN = (S(2), "SELARL TOUR", "5 rue B", "21000", None, "0380000002", [P(2)])                       # quitte la zone
VIENT = (S(3), "CABINET PETIT", "9 rue C", "21000", "21231", None, [P(3)])
PROCHE = (S(3), "CABINET PETIT", "2 rue D", "14700", "14258", None, [P(3)])                        # arrive dans la zone
AILLEURS = (S(4), "CABINET ROUX", "3 rue E", "21000", None, "0380000004", [P(4)])
AILLEURS2 = (*AILLEURS[:5], "0380000044", [P(4)])                                                  # contact, hors zone
INCONNU = (S(5), "CABINET BLANC", "3 rue E", "99999", None, None, [P(5)])
INCONNU2 = (*INCONNU[:5], "0233000005", [P(5)])


@pytest.fixture
def env(tmp_path, monkeypatch):
    return batir(tmp_path, monkeypatch, {"2026-11-01": [VILLE, PART, VIENT, AILLEURS, INCONNU],
                                         "2026-11-02": [VILLE2, LOIN, PROCHE, AILLEURS2, INCONNU2]})


def batir(tmp_path, monkeypatch, jours: dict[str, list[tuple]], version: str = "v1"):
    """Historique fictif. Une ligne : (id, raison sociale, adresse, cp, code commune, téléphone, titulaires[, {autre
    praticien: mode}])."""
    monkeypatch.setattr(historique, "DATA_DIR", tmp_path)
    monkeypatch.setattr(export_mouvements, "DATA_DIR", tmp_path)
    monkeypatch.setattr(opposition, "COMMUNE", tmp_path / "opposition.csv")
    monkeypatch.setattr(mouvements.geo, "communes", lambda: REF)
    monkeypatch.setattr(mouvements.ameli, "snapshots", lambda: [])
    mouvements._communes_version.cache_clear()
    snaps = {}
    for j, lignes in jours.items():
        d = tmp_path / "historique" / "snapshots" / j
        d.mkdir(parents=True, exist_ok=True)
        con = duckdb.connect()
        con.execute("CREATE TABLE t (id_structure VARCHAR, raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, "
                    "code_commune VARCHAR, telephone_rpps VARCHAR, rpps_decideurs VARCHAR[], rpps_praticiens VARCHAR[], "
                    "praticiens_liste STRUCT(prenom VARCHAR, nom VARCHAR)[], commune VARCHAR, departement VARCHAR, "
                    "email_rpps VARCHAR, enseigne VARCHAR, type_structure VARCHAR, siret_rpps VARCHAR)")
        con.execute("CREATE TABLE a (rpps VARCHAR, nom VARCHAR, mode VARCHAR, secteur VARCHAR, id_structure VARCHAR, "
                    "raison_sociale VARCHAR, adresse VARCHAR, code_postal VARCHAR, commune VARCHAR)")
        for i, rs, adr, cp, code, tel, dec, *reste in lignes:
            autres = reste[0] if reste else {}
            tous = [*dec, *autres]
            con.execute("INSERT INTO t VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, NULL, 'cabinet individuel', ?)",
                        [i, rs, adr, cp, code, tel, dec, tous, [dict(zip(("prenom", "nom"), PRENOMS[r])) for r in tous],
                         REF[code]["nom"] if code else None, cp[:2], f"{int(i[1:]):014d}"])
            for r in tous:
                con.execute("INSERT INTO a VALUES (?, ?, ?, 'SA07', ?, ?, ?, ?, NULL)",
                            [r, " ".join(PRENOMS[r]), autres.get(r, "L"), i, rs, adr, cp])
        con.execute(f"COPY t TO '{d / 'structures.parquet'}' (FORMAT parquet)")
        con.execute(f"COPY a TO '{d / historique.ACTIVITES}' (FORMAT parquet)")
        snaps[j] = d / "structures.parquet"
    con = duckdb.connect()
    historique.construire(con, snaps)
    v = tmp_path / "historique" / "versions" / version
    v.mkdir(parents=True)
    for t in historique.TABLES:
        con.execute(f"COPY {t} TO '{v / (t + '.parquet')}' (FORMAT parquet)")
    (v / "etat.json").write_text(json.dumps({"version": "20261213T094214163800Z", "premiere": min(jours),
                                             "derniere": max(jours), "extractions": sorted(jours)}))
    (tmp_path / "historique" / "COURANT").write_text(version)
    return tmp_path


def par_id(r: dict) -> dict:
    return {(m["id_structure"], m["type"]): m for m in r["mouvements"]}


def test_commune_reconstituee_dans_l_ordre():
    c = mouvements.Communes([("61200", "23 rue de Champagne", "61006")], [("61200", "4 Impasse du Puits", "SEVIGNY")], REF)
    assert c.resoudre("14700", "x") == ("14258", "Falaise", "code postal d'une seule commune")
    assert c.resoudre("61200", "23 RUE DE CHAMPAGNE")[0::2] == ("61006", "même adresse dans le RPPS")
    assert c.resoudre("61200", "21 bis Rue de Champagne")[0::2] == ("61006", "même rue dans le RPPS")
    assert c.resoudre("61200", "4 impasse du puits")[0::2] == ("61474", "même adresse dans l'annuaire santé Ameli")
    assert c.resoudre("61200", "1 rue inconnue") == (None, None, None)            # plusieurs communes : aucune choisie
    assert c.resoudre("75012", None)[0] == "75112"                                # l'arrondissement, pas Paris
    # ce que le RPPS donne est gardé, sauf commune et code postal de départements différents
    assert c.resoudre("61200", "1 rue inconnue", "61474", "Sévigny") == ("61474", "Sévigny", "RPPS")
    assert c.resoudre("21000", "1 rue x", "61006", "Argentan")[0] == "21231"
    assert c.point(None, "61200")[2] == "code postal" and c.point("61006", "61200")[2] == "commune"
    assert c.point(None, "99999") is None


def test_lignes_lisibles(env):
    m = par_id(mouvements.lister())
    d = m[(S(1), "demenage")]
    assert d["praticien"] == "Dr Anne-Lise DURAND"
    # adresse d'avant lue dans l'extraction précédente (même identifiant) ; commune retrouvée par la rue
    assert (d["commune"], d["commune_source"]) == (None, None)     # 61200 : deux communes, aucune rue connue aujourd'hui
    assert d["detail"] == ("Dr Anne-Lise DURAND : 23 RUE DE CHAMPAGNE, 61200 Argentan → 8 rue de Champagne, 61200 ; "
                           "même rue, autre numéro : peut-être une renumérotation ou une correction d'adresse")
    assert d["regle_classement"] == "meme_voie_autre_numero"
    assert d["fiabilite"] == "a_verifier"                          # commune non résolue
    assert d["ancien_cabinet"] == "CABINET DU DR DURAND, 23 RUE DE CHAMPAGNE, 61200 Argentan"
    assert (d["telephone"], d["telephone_info"], d["telephone_ancien_cabinet"]) == (None, "en déménagement", "02 33 00 00 01")
    contact = m[(S(4), "contact_modifie")]
    assert (contact["telephone"], contact["telephone_info"], contact["ancien_cabinet"]) == ("03 80 00 00 44", None, None)
    assert m[(S(2), "demenage")]["praticien"] == "Dr Bruno DE LA TOUR"


def test_zone_ancienne_ou_nouvelle_adresse(env):
    r = mouvements.lister(zone=mouvements.Zone("61006", 40))
    m = par_id(r)
    assert r["zone"].startswith("40 km autour d'Argentan")
    assert {i for i, _ in m} == {S(1), S(2), S(3), S(5)}                          # S(4) : Dijon, avant comme après
    part, vient, inconnu = m[(S(2), "demenage")], m[(S(3), "demenage")], m[(S(5), "contact_modifie")]
    assert part["dans_zone"] is False and part["distance_km"] > 300               # le client qui part loin reste visible
    assert (part["categorie"], part["sous_type"], part["entrant"]) == ("depart", "hors_zone", False)
    assert "part s'installer à 5 rue B, 21000 Dijon (" in part["detail"]
    assert (vient["sous_type"], vient["entrant"]) == ("demenage", True)
    assert vient["action"] == "Nouveau prospect dans votre zone : passer au 2 rue D, 14700 Falaise, demander le Dr Chloe PETIT."
    assert par_id(mouvements.lister())[(S(2), "demenage")]["sous_type"] == "demenage"     # sans zone : un déménagement
    assert vient["dans_zone"] is True and 15 < vient["distance_km"] < 30
    assert inconnu["distance_km"] is None and inconnu["dans_zone"] is None and inconnu["distance_source"] == "inconnue"
    assert (S(3), "demenage") not in par_id(mouvements.lister(zone=mouvements.Zone("61006", 10)))
    assert all(x["nb_evenements_lieu"] >= 1 for x in r["mouvements"]) and r["total"] == len(r["mouvements"])
    with pytest.raises(ValueError):
        mouvements.lister(zone=mouvements.Zone("00000", 40))


@pytest.mark.parametrize("ligne", [f"{P(1)};;", f";{S(1)};", f";;{1:014d}"])
def test_opposition_retiree_ou_signalee(env, ligne):
    liste = env / "base.csv"
    liste.write_text(f"rpps;id_structure;siret\n{ligne}\n", encoding="utf-8")
    client = mouvements.lister(oppositions=[liste])
    interne = mouvements.lister(oppositions=[liste], version="interne")
    vises = [m for m in interne["mouvements"] if m["opposition"]]
    assert vises and {m["id_structure"] for m in vises} == {S(1)}
    assert client["retires_opposition"] == len(vises) and interne["retires_opposition"] == 0
    assert S(1) not in {m["id_structure"] for m in client["mouvements"]}
    assert not any(m["opposition"] for m in client["mouvements"])


def test_administratif_masque_sauf_demande(env, monkeypatch):
    lire = historique.evenements
    monkeypatch.setattr(historique, "evenements", lambda **k: [
        {**e, "categorie": "administratif", "sous_type": "administratif"} if e["id_structure"] == S(4) else e
        for e in lire(**k)])
    def ids(**k):
        return {m["id_structure"] for m in mouvements.lister(**k)["mouvements"]}
    avec = ids(categories_=["contact"], administratif=True)                      # s'ajoute aux événements choisis
    assert {S(4), S(5)} <= avec and S(3) not in avec
    assert S(4) not in ids() and S(4) in ids(administratif=True) and ids(categories_=["administratif"]) == {S(4)}


def textes(path) -> tuple[dict, list[dict]]:
    wb = load_workbook(path)
    lignes = list(wb["Détail"].iter_rows(values_only=True))
    tout = [str(v) for ws in wb for l in ws.iter_rows(values_only=True) for v in l if v is not None]
    return {"garde": dict(wb["Lisez-moi"].iter_rows(values_only=True)), "tout": tout, "entetes": lignes[0], "wb": wb}, \
        [dict(zip(lignes[0], l)) for l in lignes[1:]]


ARGENTAN = {"code_commune": "61006", "rayon_km": 40}


def test_export_client_et_interne(env):
    terrain, _ = textes(export_mouvements.exporter(ConfigExport(**ARGENTAN), apercu=True))
    assert not any(re.search(r"\b1\d{10}\b", t) for t in terrain["tout"])          # Terrain : aucun numéro RPPS, nulle part
    infos, lignes = textes(export_mouvements.exporter(ConfigExport(**ARGENTAN, profil="Complet"), apercu=True))
    assert infos["wb"].sheetnames == ["À faire", "Détail", "Guide", "Lisez-moi"] and infos["wb"].active.title == "À faire"
    # D7 (17/12/2026) : Complet client garde le numéro RPPS et l'opposition (toujours « non » : lignes opposées retirées)
    assert infos["entetes"][-2:] == ("id_mouvement", "rpps") and "opposition" in infos["entetes"]
    garde = infos["garde"]
    assert "Argentan" in garde["Zone"] and garde["Période"] == "du 01/11/2026 au 02/11/2026"
    assert garde["Justesse mesurée"] == categories.JUSTESSE_MESUREE                 # aussi dans le Guide
    assert any(r[0] == "Fiabilité : justesse mesurée" for r in infos["wb"]["Guide"].iter_rows(values_only=True))
    assert garde["Lignes « Administratif »"].startswith("masquées") and garde["Lignes"] == str(len(lignes))
    assert re.fullmatch(r"\d\d/\d\d/\d{4}", garde["Export du"]) and not any("094214163800Z" in t for t in infos["tout"])
    assert {l["dans_zone"] for l in lignes} == {"oui", "non", None}
    assert [l["distance_km"] for l in lignes if l["id_structure"] == S(5)] == ["inconnue"]

    infos, lignes = textes(export_mouvements.exporter(ConfigExport(version="interne", administratif=True), apercu=True))
    assert infos["entetes"][-1] == "rpps" and "distance_km" not in infos["entetes"]   # sans zone : pas de distance
    assert infos["garde"]["Lignes « Administratif »"].startswith("affichées") and infos["garde"]["Zone"] == "France entière"
    assert "ne pas transmettre" in infos["garde"]["Mouvements de cabinets dentaires"]


def test_feuille_a_faire(env):
    """Départs d'abord, contacts mis à jour absents, colonnes à remplir vides avec leurs listes, identifiant masqué
    (profil Complet : noms techniques, ordre du tableau)."""
    wb = load_workbook(export_mouvements.exporter(ConfigExport(**ARGENTAN, profil="Complet"), apercu=True))
    ws = wb["À faire"]
    entetes, *lignes = list(ws.iter_rows(values_only=True))
    assert entetes == ("date", "evenement", "evenement_court", "praticien", "raison_sociale", "adresse", "commune", "distance_km",
                       "telephone", "telephone_source", "telephone_info", "telephone_ancien_cabinet",
                       "telephone_ancien_cabinet_source", "telephone_ancien_cabinet_info", "action", "votre client ?",
                       "fiabilite", "contacté le", "résultat", "id_mouvement")
    phrases = [l[1] for l in lignes]
    assert phrases[0].startswith("Départ, hors zone. Dr Bruno DE LA TOUR") and len(lignes) == 3
    assert all(p.startswith("Déménagement. ") for p in phrases[1:]) and not any("Contact" in p for p in phrases)
    assert all(l[15] is l[17] is l[18] is None for l in lignes)
    assert ws.column_dimensions["T"].hidden and not ws.column_dimensions["S"].hidden
    assert {str(dv.sqref).split(":")[0] for dv in ws.data_validations.dataValidation} == {"P2", "S2"}
    h, *d = list(wb["Détail"].iter_rows(values_only=True))
    ids = {l[h.index("id_mouvement")] for l in d}
    assert {l[-1] for l in lignes} < ids                                         # mêmes identifiants dans les deux feuilles


def test_colonnes_choisies(env):
    c = ConfigExport(**ARGENTAN, colonnes_detail=["commune", "praticien"], colonnes_a_faire=["action"], guide=False)
    wb = load_workbook(export_mouvements.exporter(c, apercu=True))
    assert wb.sheetnames == ["À faire", "Détail", "Lisez-moi"]
    # ordre du tableau, pas celui de la demande ; fiabilité et identifiant toujours livrés
    assert [x.value for x in wb["Détail"][1]] == ["praticien", "commune", "fiabilite", "id_mouvement"]
    assert [x.value for x in wb["À faire"][1]] == ["action", "votre client ?", "fiabilite", "contacté le", "résultat",
                                                   "id_mouvement"]                # suivi : obligatoire
    garde = dict(wb["Lisez-moi"].iter_rows(values_only=True))
    assert "action" in garde and "etablissement" not in garde                    # seules les colonnes livrées sont expliquées
    assert load_workbook(export_mouvements.exporter(ConfigExport(a_faire=False), apercu=True)).sheetnames == ["Détail", "Guide", "Lisez-moi"]
    # version interne : colonnes au choix aussi
    wb = load_workbook(export_mouvements.exporter(ConfigExport(version="interne", colonnes_detail=["rpps"], a_faire=False), apercu=True))
    assert [x.value for x in wb["Détail"][1]] == ["fiabilite", "opposition", "id_mouvement", "rpps"]   # opposition : interne
    for champs, message in (({"colonnes_a_faire": ["xyz"]}, "Colonne inconnue"),
                            ({"code_commune": "99999"}, "Commune inconnue"), ({"autre": 1}, "Extra")):
        with pytest.raises(ValidationError, match=message):
            ConfigExport(**champs)


def test_profil_terrain_par_defaut(env):
    """Plan export terrain, lot 1 : Terrain par défaut en version client, colonnes et libellés de la proposition, dans
    cet ordre ; identifiant masqué ; Complet par défaut en version interne."""
    infos, lignes = textes(export_mouvements.exporter(ConfigExport(**ARGENTAN), apercu=True))
    wb = infos["wb"]
    assert wb.sheetnames == ["À faire", "Détail", "Guide", "Lisez-moi"]
    entetes = next(wb["À faire"].iter_rows(values_only=True))
    assert entetes == ("Commune", "Distance (km)", "Événement", "Praticien", "Votre client ?", "Contacté le", "Résultat",
                       "Téléphone", "Info téléphone", "Tél. ancien cabinet", "Que faire", "Fiabilité", "Vu le",
                       "Source du numéro", "id_mouvement")
    assert wb["À faire"].column_dimensions["O"].hidden and not wb["À faire"].column_dimensions["N"].hidden
    assert infos["entetes"] == ("Commune", "Distance (km)", "Événement", "Précision", "Praticien", "Cabinet", "Téléphone",
                                "Info téléphone", "Tél. ancien cabinet", "Que faire", "Venait de", "Type de cabinet",
                                "Adresse", "Complément", "Fiabilité", "Vu le", "Source du numéro", "Détail complet",
                                "id_mouvement")
    # suivi : listes déroulantes sous leur libellé
    assert {str(dv.sqref).split(":")[0] for dv in wb["À faire"].data_validations.dataValidation} == {"E2", "G2"}
    garde = infos["garde"]
    assert garde["Présentation"] == "profil « Terrain »"
    assert garde["Vu le"].startswith("Date à laquelle le changement est apparu dans le registre public des professionnels")
    assert "2 semaines à 5 mois" in garde["Vu le"] and "nos registres" not in garde["Vu le"]
    assert "telephone_source" not in garde and "« Source du numéro »" in garde["Téléphone"]
    assert "« Source du numéro »" in garde["Avant de contacter"]
    assert set(entetes[:-1]) | set(infos["entetes"][:-1]) <= set(garde)         # chaque colonne visible est expliquée
    # commune inconnue : le code postal à la place
    assert [l["Commune"] for l in lignes if l["Cabinet"] == "CABINET BLANC"] == ["99999 (commune inconnue)"]
    interne, _ = textes(export_mouvements.exporter(ConfigExport(version="interne"), apercu=True))
    assert interne["entetes"][-1] == "rpps" and interne["garde"]["Présentation"] == "profil « Complet »"


def _citees(wb) -> set[str]:
    """Ce que les textes du Lisez-moi et du Guide citent entre guillemets."""
    feuilles = [ws for ws in wb if ws.title in ("Lisez-moi", "Guide")]
    return {m.strip() for ws in feuilles for l in ws.iter_rows(values_only=True) for v in l if isinstance(v, str)
            for m in re.findall(r"«\s*([^«»]+?)\s*»", v)}


MINIMAL = export_mouvements.Profil(
    nom="Minimal", a_faire=[export_mouvements.ColonneProfil(code=c) for c in
                            ("action", "votre_client", "contacte_le", "resultat", "fiabilite", "id_mouvement")],
    detail=[export_mouvements.ColonneProfil(code=c) for c in ("fiabilite", "id_mouvement")])


@pytest.mark.parametrize("config, profil", [
    ({}, None), ({"profil": "Complet"}, None), ({"version": "interne"}, None), ({}, MINIMAL),
    ({"guide": False}, MINIMAL), ({"a_faire": False}, None), ({"version": "interne", "administratif": True}, MINIMAL)])
def test_aucun_renvoi_a_une_colonne_absente(env, config, profil):
    """Lisez-moi et Guide ne citent que des colonnes livrées, sous leur libellé (renvois.py)."""
    wb = load_workbook(export_mouvements.exporter(ConfigExport(**ARGENTAN, **config), profil=profil, apercu=True))
    livrees = {v for f in ("À faire", "Détail") if f in wb.sheetnames for v in next(wb[f].iter_rows(values_only=True))}
    noms = ({c.code for t in export_mouvements.FEUILLES.values() for c in t}
            | {c.entete for t in export_mouvements.FEUILLES.values() for c in t}
            | {c.libelle for f in ("a_faire", "detail") for c in getattr(export_mouvements.TERRAIN, f) if c.libelle})
    assert not (_citees(wb) & noms) - livrees
    garde = dict(wb["Lisez-moi"].iter_rows(values_only=True))
    assert set(garde) >= {"Avant de contacter", "Source", "Justesse mesurée"}       # Lisez-moi toujours livré (D4)


def test_renvois():
    from prospection import renvois
    t = "Appeler le cabinet[ (colonne <ancien_cabinet>)]. [Voir <detail>.|Rien.] Fiabilité : <fiabilite>."
    assert renvois.resoudre(t) == "Appeler le cabinet (colonne « ancien_cabinet »). Voir « detail ». Fiabilité : « fiabilite »."
    assert renvois.resoudre(t, {"fiabilite": "Fiabilité", "detail": "Détail complet"}) == \
        "Appeler le cabinet. Voir « Détail complet ». Fiabilité : « Fiabilité »."
    with pytest.raises(ValueError, match="fiabilite"):
        renvois.resoudre(t, {})
    assert renvois.codes(t) == {"ancien_cabinet", "detail", "fiabilite"}
    # textes des catégories : rendus sans marque pour l'interface ; Guide du fichier client selon ses colonnes
    assert not any(x in c.que_faire + c.a_verifier for c in categories.CATEGORIES for x in "<>[]")
    assert "ancien_cabinet" not in str(categories.guide({"evenement": "evenement"}))


def test_validation_des_profils():
    P, C = export_mouvements.Profil, export_mouvements.ColonneProfil
    base = export_mouvements.TERRAIN.definition()
    sans = lambda f, code: {**base, f: [c for c in base[f] if c["code"] != code]}       # noqa: E731
    for definition, message in (
            (sans("a_faire", "id_mouvement"), "obligatoire absente de « À faire » : id_mouvement"),
            (sans("a_faire", "resultat"), "obligatoire absente de « À faire » : resultat"),
            (sans("detail", "fiabilite"), "obligatoire absente de « Détail » : fiabilite"),
            ({**base, "detail": [*base["detail"], {"code": "votre_client"}]}, "inconnue dans « Détail » : votre_client"),
            ({**base, "a_faire": [*base["a_faire"], {"code": "action"}]}, "en double"),
            ({**base, "a_faire": [*base["a_faire"], {"code": "adresse", "libelle": "Commune"}]}, "Libellé en double"),
            ({**base, "nom": "  "}, "nom vide")):
        with pytest.raises(ValidationError, match=re.escape(message)):
            P(**definition)
    assert P(**sans("a_faire", "telephone_source")).a_faire[-1] == C(code="id_mouvement")
    # D7 (17/12/2026) : mêmes colonnes dans les deux versions, numéro RPPS et opposition compris
    assert {"rpps", "opposition"} <= {c.code for c in export_mouvements.complet("client").detail}
    assert export_mouvements.complet("client") == export_mouvements.complet("interne")


def test_profils_enregistres(env, tmp_path):
    """Dupliquer Terrain, retirer une colonne, en déplacer une, enregistrer, relire, exporter ; intégrés intouchables."""
    from prospection import profils, store
    con = store.connect(tmp_path / "app.sqlite")
    assert [p.nom for p in profils.lister(con)] == ["Terrain", "Complet"]
    d = export_mouvements.TERRAIN.definition()
    a_faire = [c for c in d["a_faire"] if c["code"] != "telephone_source"]
    a_faire.insert(0, a_faire.pop(next(i for i, c in enumerate(a_faire) if c["code"] == "praticien")))
    mien = export_mouvements.Profil(**{**d, "nom": "Mon terrain", "a_faire": a_faire})
    profils.enregistrer(con, mien)
    relu = profils.trouver(con, "mon TERRAIN")
    assert relu.nom == "Mon terrain" and not relu.lecture_seule and relu.a_faire == mien.a_faire
    assert [p.nom for p in profils.lister(con)] == ["Terrain", "Complet", "Mon terrain"]
    wb = load_workbook(export_mouvements.exporter(ConfigExport(**ARGENTAN, profil="Mon terrain"), profil=relu, apercu=True))
    entetes = next(wb["À faire"].iter_rows(values_only=True))
    assert entetes[0] == "Praticien" and "Source du numéro" not in entetes
    assert dict(wb["Lisez-moi"].iter_rows(values_only=True))["Présentation"] == "profil « Mon terrain »"
    for f, message in ((lambda: profils.enregistrer(con, mien), "déjà"),
                       (lambda: profils.enregistrer(con, mien.model_copy(update={"nom": "terrain"})), "intégrés"),
                       (lambda: profils.enregistrer(con, mien, remplace="Complet"), "intégrés"),
                       (lambda: profils.supprimer(con, "Terrain"), "intégrés")):
        with pytest.raises(profils.ProfilRefuse, match=message):
            f()
    with pytest.raises(profils.ProfilInconnu):
        profils.trouver(con, "Personne")
    profils.enregistrer(con, mien.model_copy(update={"nom": "Terrain court"}), remplace="Mon terrain")
    assert [p.nom for p in profils.lister(con)][2:] == ["Terrain court"]
    # une colonne retirée de l'outil : ôtée à la lecture et signalée, jamais remplacée
    con.execute("UPDATE profil_export SET definition = json_insert(definition, '$.detail[#]', json('{\"code\": \"ancienne\"}'))")
    relu = profils.trouver(con, "Terrain court")
    assert "ancienne" in relu.avertissements[0] and "ancienne" not in {c.code for c in relu.detail}
    profils.supprimer(con, "terrain court")
    assert len(profils.lister(con)) == 2


def test_toutes_les_colonnes_dans_les_deux_versions(env):
    """Décision du 15/12/2026 (tester le format) : toute colonne est exportable en version client, numéro RPPS compris ;
    il n'y est pas par défaut, et les lignes opposées restent retirées."""
    toutes = {nom: [c["code"] for c in cols] for nom, cols in export_mouvements.referentiel().items()}
    assert {"rpps", "opposition", "ameli", "telephone_source"} <= set(toutes["detail"])
    infos, _ = textes(export_mouvements.exporter(ConfigExport(administratif=True), apercu=True))
    assert not any(re.search(r"\b1\d{10}\b", t) for t in infos["tout"])            # par défaut : aucun numéro RPPS
    infos, lignes = textes(export_mouvements.exporter(ConfigExport(
        administratif=True, colonnes_detail=toutes["detail"], colonnes_a_faire=toutes["a_faire"]), apercu=True))
    assert "rpps" in infos["entetes"] and any(l["rpps"] == P(1) for l in lignes)
    assert {l["opposition"] for l in lignes} == {"non"}


def test_telephone_complete_et_sa_source(tmp_path, monkeypatch):
    """C4 : sans numéro au registre, celui de la correction gratuite, avec sa source ; jamais à la place du RPPS."""
    from prospection import telephones
    sans_numero = (*C(70, "21 rue G", [6, 7])[:5], None, *C(70, "21 rue G", [6, 7])[6:])
    apres = [sans_numero if x[0] == S(70) else x for x in APRES]
    batir(tmp_path, monkeypatch, {j: v if i == 0 else apres for i, (j, v) in enumerate(suite(6).items())})
    sans = {m["id_structure"]: m for m in mouvements.lister()["mouvements"]}
    vide, plein = S(70), S(21)
    assert sans[vide]["telephone"] is None and sans[plein]["telephone"]
    source = "Annuaire santé Ameli (CNAM) – extraction du 14/12/2026"
    monkeypatch.setattr(telephones, "livres", lambda: {vide: ("02 33 11 22 33", source, "ameli"),
                                                       plein: ("06 00 00 00 00", source, "ameli")})
    avec = {m["id_structure"]: m for m in mouvements.lister()["mouvements"]}
    assert (avec[vide]["telephone"], avec[vide]["telephone_source"], avec[vide]["telephone_info"]) == (
        "02 33 11 22 33", source, None)
    assert "au 02 33 11 22 33" in avec[vide]["action"]
    assert avec[plein]["telephone"] == sans[plein]["telephone"] and avec[plein]["telephone_source"] == "RPPS"
    monkeypatch.setattr(mouvements, "TELEPHONES_COMPLETES", False)
    assert {m["id_structure"]: m for m in mouvements.lister()["mouvements"]}[vide]["telephone"] is None


def test_opposition_absente_de_a_faire_en_interne(env):
    liste = env / "base.csv"
    liste.write_text(f"rpps;id_structure;siret\n{P(1)};;\n", encoding="utf-8")
    wb = load_workbook(export_mouvements.exporter(ConfigExport(version="interne"), oppositions=[liste], apercu=True))
    assert not any("DURAND" in str(v) for l in wb["À faire"].iter_rows(values_only=True) for v in l)
    assert any("DURAND" in str(v) for l in wb["Détail"].iter_rows(values_only=True) for v in l)
    m = next(m for m in mouvements.lister(version="interne", oppositions=[liste])["mouvements"] if m["opposition"])
    assert m["action"] == categories.ACTION_OPPOSITION


def test_guide_sans_vocabulaire_interne():
    """Textes lus par un labo, dans les deux guides : ni étape de plan, ni jargon."""
    assert set(categories.ACTIONS) >= set(categories.CODES_SOUS_TYPE) - {"autre_site"}
    for entetes, lignes in (categories.guide(), categories.guide_mouvements(administratif=True)):
        texte = " ".join(str(v) for l in lignes for v in l)
        assert not re.search(r"v4\.\d|K\d|id_evenement|\bdécideur|\bANS\b|extraction", texte)
        assert all(len(l) == len(entetes) for l in lignes)


def test_numeros_et_identifiants_remplaces_dans_le_detail(env, monkeypatch):
    lire = historique.evenements
    detail = (f"dernière présence le 01/11/2026. Devenir : ANNE-LISE DURAND (RPPS {P(1)}) : toujours libéral, SELARL X, "
              f"2 rue D, 14700 ; {P(2)} venait de {S(3)} ; INCONNU TEST (RPPS {P(99)}) : plus aucune activité")
    monkeypatch.setattr(historique, "evenements", lambda **k: [
        {**e, "type": "disparu", "detail": detail} for e in lire(**k) if e["id_structure"] == S(4)])
    client = mouvements.lister()["mouvements"][0]
    assert client["detail"] == (
        "dernière présence le 01/11/2026. Devenir : Dr Anne-Lise DURAND : toujours libéral, SELARL X, 2 rue D, 14700 Falaise ; "
        "Dr Bruno DE LA TOUR venait de CABINET PETIT, 2 rue D, 14700 Falaise ; praticien (nom non trouvé) : plus aucune activité")
    interne = mouvements.lister(version="interne")["mouvements"][0]["detail"]
    assert f"Dr Anne-Lise DURAND (RPPS {P(1)}) : toujours" in interne and f"{P(99)} (nom non trouvé)" in interne


# --- lot 2 : un praticien, un déplacement, une ligne ---------------------------------------------------

def C(n: int, adresse: str, dec: list[int], autres: dict[int, str] | None = None, cp="14700") -> tuple:
    return (S(n), f"CABINET {n}", adresse, cp, "14258" if cp == "14700" else "21231", f"02330000{n:02d}", [P(d) for d in dec],
            {P(a): m for a, m in (autres or {}).items()})


AVANT = [C(20, "3 rue A", [1]), C(21, "2 rue B", [1]),                # P1 : deux cabinets, le premier ferme
         C(30, "5 rue C", [2]),                                       # P2 : n'exerce plus
         C(40, "7 rue D", [3]),                                       # P3 : devient salarié du cabinet 10
         C(50, "9 rue E", [], {4: "L"}),                              # P4 : son cabinet ferme, il rejoint le cabinet 21
         C(60, "4 B RUE F", [5]), C(70, "23 rue G", [6, 7]),
         C(80, "15 rue H", [], {8: "S", 9: "S"})]                      # sans titulaire : une seule ligne
APRES = [C(10, "11 rue Stable", [10], {3: "S", 4: "L"}), C(21, "2 rue B", [1], {4: "L"}),
         C(60, "4  BIS rue F", [5]), C(70, "21 rue G", [6, 7])]
JOURS = [f"2026-11-0{i}" for i in range(1, 7)]


def suite(n: int) -> dict[str, list[tuple]]:
    """``n`` extractions : la première avant les changements. P4 exerçait déjà au cabinet 10."""
    avant = [C(10, "11 rue Stable", [10], {4: "L"}), *AVANT]
    return {j: avant if i == 0 else APRES for i, j in enumerate(JOURS[:n])}


def par_nom(r: dict) -> dict:
    out = {}
    for m in r["mouvements"]:
        out.setdefault(m["praticien"], []).append(m)
    return out


def test_un_praticien_un_mouvement_une_ligne(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    r = mouvements.lister()
    m = par_nom(r)
    assert all(len(v) == 1 for v in m.values()), {k: [x["detail"] for x in v] for k, v in m.items()}
    vu = {k: (v[0]["sous_type"], v[0]["fiabilite"]) for k, v in m.items()}
    assert vu == {
        "Dr Anne-Lise DURAND": ("autre_site", "probable"), "Dr Bruno DE LA TOUR": ("sans_successeur", "probable"),
        "Dr Chloe PETIT": ("sans_successeur", "probable"), "Dr Denis ROUX": ("demenage", "probable"),
        "Dr Farid NOIR": ("demenage", "a_verifier"), "Dr Gaelle VERT": ("demenage", "a_verifier"),
        None: ("sans_successeur", "probable")}
    assert "ferme ce cabinet et continue à CABINET 21, 2 rue B, 14700 Falaise" in m["Dr Anne-Lise DURAND"][0]["detail"]
    assert "n'exerce plus (raison non précisée)" in m["Dr Bruno DE LA TOUR"][0]["detail"]
    assert "devient salarié (CABINET 10" in m["Dr Chloe PETIT"][0]["detail"]
    denis = m["Dr Denis ROUX"][0]
    assert denis["detail"] == ("Dr Denis ROUX : 9 rue E, 14700 Falaise → 2 rue B, 14700 Falaise ; "
                               "exerce aussi à CABINET 10, 11 rue Stable, 14700 Falaise")
    assert denis["telephone_ancien_cabinet"] == "02 33 00 00 50" and str(denis["complete_le"]) > str(denis["jour"])
    assert "même rue, autre numéro : peut-être" in m["Dr Farid NOIR"][0]["detail"]
    # départ d'un cabinet de plusieurs praticiens : devenirs groupés ; une ligne de « Détail » par praticien
    cab = m[None][0]
    assert cab["id_structure"] == S(80) and cab["detail"] == (
        "Le cabinet a quitté le RPPS (2 praticiens). N'exercent plus, raison non précisée (2) : Dr Hugo GRIS, "
        "Dr Ines ROSE. D'après le RPPS")
    assert [(x["praticien"], x["detail"]) for x in cab["_praticiens"]] == [
        (n, f"Le cabinet a quitté le RPPS (2 praticiens) ; {n} n'exerce plus (raison non précisée). D'après le RPPS")
        for n in ("Dr Hugo GRIS", "Dr Ines ROSE")]
    assert r["total"] == 7 and {x["nb_evenements_lieu"] for x in r["mouvements"]} == {7}
    assert len({x["id_mouvement"] for x in r["mouvements"]}) == 7


def test_adresse_reecrite_est_administrative(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(2))
    assert S(60) not in {m["id_structure"] for m in mouvements.lister()["mouvements"]}
    [e] = [m for m in mouvements.lister(administratif=True)["mouvements"] if m["id_structure"] == S(60)]
    assert e["categorie"] == "administratif"


def test_mouvement_complete_garde_son_identifiant(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(2))
    avant = par_nom(mouvements.lister())["Dr Denis ROUX"]
    assert [(m["sous_type"], m["complete_le"]) for m in avant] == [("arrivee", None)]     # départ pas encore confirmé
    assert avant[0]["ancien_cabinet"].startswith("CABINET 50")        # origine : le cabinet quitté, pas celui qu'il garde
    batir(tmp_path, monkeypatch, suite(6), "v2")
    apres = par_nom(mouvements.lister())["Dr Denis ROUX"]
    assert [m["id_mouvement"] for m in apres] == [avant[0]["id_mouvement"]] and apres[0]["sous_type"] == "demenage"
    # la période du départ confirmé fait revenir le mouvement complété
    assert "Dr Denis ROUX" in par_nom(mouvements.lister(du=apres[0]["complete_le"]))


def test_opposition_sur_une_autre_structure_du_mouvement(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    liste = tmp_path / "base.csv"
    liste.write_text(f"rpps;id_structure;siret\n;{S(50)};\n", encoding="utf-8")      # l'ancien cabinet de P4
    assert "Dr Denis ROUX" not in par_nom(mouvements.lister(oppositions=[liste]))


def test_adresse_reecrite_hors_fichier_client_et_zone_active(tmp_path, monkeypatch):
    """La règle vaut à la source : le fichier client et la zone active de Recrutement lisent ``evenements``."""
    batir(tmp_path, monkeypatch, suite(2))
    demenages = {e["id_structure"]: e["categorie"] for e in historique.evenements(limite=None) if e["type"] == "demenage"}
    assert demenages == {S(60): "administratif", S(70): "nouveau_lieu"}      # « 4 B » → « 4  BIS » ; « 23 » → « 21 »
    from prospection import labos
    ids = {e["id_structure"] for e in labos.uniques(historique.evenements(categories_=list(labos.TYPES_ZONE_ACTIVE), limite=None))}
    assert S(70) in ids and S(60) not in ids


@pytest.mark.parametrize("a, b, pareil", [
    ("4 B RUE F", "4 BIS rue F", True), ("19 T ROUTE G", "19 TER ROUTE G", True), ("4 B RUE F", "4 rue F", True),
    ("61A rue H", "61 A rue H", True), ("61 A rue H", "61 rue H", False), ("23 rue G", "21 rue G", False),
    ("4 C RUE F", "4 BIS RUE F", False), ("RUE F", "rue f", True)])
def test_meme_adresse_avec_indice(a, b, pareil):
    from prospection.diff import meme_adresse_sql
    sql = f"SELECT {meme_adresse_sql('x', 'y')} FROM (SELECT ? AS adresse, '1' AS code_postal) x, (SELECT ? AS adresse, '1' AS code_postal) y"
    assert duckdb.connect().execute(sql, [a, b]).fetchall() == [(pareil,)]
    x, y = ({"adresse": v, "code_postal": "1"} for v in (a, b))
    assert mouvements._meme_adresse(x, y) is pareil


def test_action_propre_a_chaque_ligne(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    m = {k: v[0]["action"] for k, v in par_nom(mouvements.lister(version="interne")).items()}
    assert m["Dr Denis ROUX"] == ("Si c'est votre client : le suivre au 2 rue B, 14700 Falaise. Sinon : appeler le Dr Denis ROUX "
                                  "au 02 33 00 00 21.")
    assert m["Dr Anne-Lise DURAND"].startswith("Si c'est votre client") and "CABINET 21, 2 rue B" in m["Dr Anne-Lise DURAND"]
    assert "CABINET 10, 11 rue Stable" in m["Dr Chloe PETIT"]                         # salarié : où le retrouver
    assert m["Dr Bruno DE LA TOUR"].endswith("Sinon : rien à faire.")
    assert m["Dr Farid NOIR"].startswith("Vérifier d'abord")                          # même rue, autre numéro
    assert not any(re.search(r"\b1\d{10}\b|[{}]", a) for a in m.values())
    tri = [x["categorie"] for x in mouvements.lister(tri="depart")["mouvements"]]
    assert tri == sorted(tri, key=mouvements.ORDRE_DEPART.index) and tri[0] == "depart"


# --- amélioration v2, C2 : règles d'adresse, départ d'un salarié ---------------------------------------

@pytest.mark.parametrize("avant, cp_avant, apres, cp_apres, decision, regle", [
    ("12 R DE LA PAIX", "1", "12 rue de la Paix", "1", "correction", "meme_adresse"),           # orthographe
    ("12 RUE DE LA PAIX", "1", "12 RUE DE LA PAIX BAT C", "1", "correction", "meme_adresse"),   # bâtiment ajouté
    ("LE BOURG", "1", "LE BOURG NORD", "1", "correction", "voie_completee"),                     # lieu-dit complété
    ("IMPASSE DES LILAS", "1", "3 impasse des Lilas", "1", "correction", "numero_ajoute"),
    ("11 RUE DES LILAS", "1", "11 bis rue des Lilas", "1", "correction", "indice_ajoute"),
    ("2 ROUTE DES LILAS", "1", "2T ROUTE DES LILAS", "1", "correction", "indice_ajoute"),
    ("23 RUE DES LILAS", "1", "21 rue des Lilas", "1", "a_verifier", "meme_voie_autre_numero"),
    ("12 RUE DES LILAS", "1", "107 rue des Lilas", "1", "a_verifier", "meme_voie_autre_numero"),  # l'écart ne décide rien
    ("25 ROUTE DE VILLEFRANCHE", "1", "25 avenue de Villefranche", "1", "a_verifier", "type_de_voie_different"),
    ("14 RUE DE LA PAIX", "1", "14 place de la Paix", "1", "a_verifier", "type_de_voie_different"),  # rue et place homonymes
    ("24 RUE DE LA PAIX", "1", "14 place de la Paix", "1", "a_verifier", "type_et_numero_differents"),
    ("5 ROUTE DE LYON", "1", "5 route de Lyon", "2", "a_verifier", "code_postal_seul"),         # route sur deux communes
    ("5 ROUTE DE LYON", "1", "8 route de Lyon", "2", "demenagement", "autre_commune"),
    ("5 RUE DE BELFORT", "1", "5 rue de Brest", "1", "demenagement", "autre_voie"),
    ("43 AVENUE DES PINS", "1", "1271 AVENUE DE PROVENCE", "1", "demenagement", "autre_voie"),
])
def test_regles_d_adresse(avant, cp_avant, apres, cp_apres, decision, regle):
    from prospection import adresses
    assert adresses.comparer(avant, cp_avant, apres, cp_apres) == (decision, regle)


def test_numero_ajoute_administratif_pour_tous_les_lecteurs(tmp_path, monkeypatch):
    avant = [C(10, "11 rue Stable", [10]), C(91, "RUE DES LILAS", [11])]
    apres = [C(10, "11 rue Stable", [10]), C(91, "3 rue des Lilas", [11])]
    batir(tmp_path, monkeypatch, {JOURS[0]: avant, JOURS[1]: apres})
    [e] = [e for e in historique.evenements(limite=None) if e["type"] == "demenage"]
    assert e["categorie"] == "administratif"
    assert "Dr Karim BLEU" not in par_nom(mouvements.lister())
    [m] = [m for m in mouvements.lister(administratif=True)["mouvements"] if m["id_structure"] == S(91)]
    assert (m["categorie"], m["regle_classement"]) == ("administratif", "numero_ajoute")


def test_titulaire_deja_salarie_ailleurs_reste_salarie(tmp_path, monkeypatch):
    """« devient salarié » seulement pour un nouveau poste ; sinon il ferme son cabinet et garde son poste."""
    avant = [C(10, "11 rue Stable", [10], {11: "S"}), C(90, "1 rue Z", [11])]
    apres = [C(10, "11 rue Stable", [10], {11: "S"})]
    batir(tmp_path, monkeypatch, {j: avant if i == 0 else apres for i, j in enumerate(JOURS)})
    [m] = par_nom(mouvements.lister())["Dr Karim BLEU"]
    assert "Dr Karim BLEU ferme son cabinet ; reste salarié à CABINET 10, 11 rue Stable" in m["detail"]
    assert "devient salarié" not in m["detail"]


def test_ameli_dans_les_deux_versions(tmp_path, monkeypatch):
    """Le second avis d'Ameli est donné en version client comme en interne (D1 levé le 15/12/2026, test du format)."""
    from prospection import recoupement
    batir(tmp_path, monkeypatch, suite(6))
    a = recoupement.Ameli({"FARIDNOIR": {"2026-11-01": {("21 RUE G", "14700")}}}, ["2026-11-01"])
    monkeypatch.setattr(recoupement, "charger", lambda: a)
    monkeypatch.setattr(recoupement, "homonymes", lambda: frozenset())
    for version in ("interne", "client"):
        m = par_nom(mouvements.lister(version=version))["Dr Farid NOIR"][0]
        assert m["ameli_avis"] == "avant_registre" and m["priorite"] == 3
        assert "Ameli : à cette adresse dans Ameli dès le 01/11" in m["detail"]
    monkeypatch.setattr(recoupement, "SECOND_AVIS", False)
    assert par_nom(mouvements.lister())["Dr Farid NOIR"][0]["ameli"] is None


@pytest.mark.parametrize("fichiers, attendu", [
    ({"2026-11-03": {("2 rue B", "14700")}}, ("equipe", "arrivee_ameli")),      # vue après le registre
    ({"2026-11-01": {("2 rue B", "14700")}}, ("equipe", "arrivee_ameli")),      # vue avant le registre
    ({"2026-11-03": {("9 rue E", "14700")}}, ("arrivee", "arrivee")),           # Ameli ne la montre pas ici
])
def test_arrivee_vue_dans_ameli_sort_du_masquage(tmp_path, monkeypatch, fichiers, attendu):
    """Décision D4 après relecture : une arrivée qu'Ameli montre à la même adresse passe dans « Équipe », à vérifier."""
    from prospection import recoupement
    batir(tmp_path, monkeypatch, suite(2))
    a = recoupement.Ameli({"DENISROUX": fichiers}, sorted(fichiers))
    monkeypatch.setattr(recoupement, "charger", lambda: a)
    monkeypatch.setattr(recoupement, "homonymes", lambda: frozenset())
    [m] = par_nom(mouvements.lister())["Dr Denis ROUX"]
    assert (m["categorie"], m["sous_type"]) == attendu and m["fiabilite"] == "a_verifier"
    if attendu[1] == "arrivee_ameli":
        assert m["action"].startswith("À confirmer d'abord (site du cabinet)")
        assert "Dr Denis ROUX" not in par_nom(mouvements.lister(categories_=["arrivee"]))


def test_export_sans_filtre_masque_les_arrivees_a_confirmer(env):
    """Décision D4 : sans événement demandé, l'export suit la page (arrivées à confirmer masquées)."""
    assert ConfigExport().arguments()["categories_"] == list(categories.CODES_PAR_DEFAUT)
    assert "arrivee" not in ConfigExport().arguments()["categories_"]
    assert ConfigExport(categorie=["arrivee"]).arguments()["categories_"] == ["arrivee"]
    assert ConfigExport(sous_type=["arrivee"]).arguments()["categories_"] is None


def test_telephone_ancien_cabinet_complete(tmp_path, monkeypatch):
    """L'ancien cabinet sans numéro au registre reçoit le numéro complété, avec sa source ; jamais pour un
    déménagement sur place (même identifiant : le numéro complété est celui de la nouvelle adresse)."""
    from prospection import telephones

    def sans_numero(c):
        return (*c[:5], None, *c[6:])
    avant = [C(10, "11 rue Stable", [10], {4: "L"}),
             *(sans_numero(x) if x[0] in (S(50), S(70)) else x for x in AVANT)]
    apres = [sans_numero(x) if x[0] == S(70) else x for x in APRES]
    batir(tmp_path, monkeypatch, {j: avant if i == 0 else apres for i, j in enumerate(JOURS)})
    source = "Annuaire santé Ameli (CNAM) – extraction du 14/12/2026"
    monkeypatch.setattr(telephones, "livres", lambda: {S(50): ("02 33 44 55 66", source, "ameli"),
                                                       S(70): ("02 33 77 88 99", source, "ameli")})
    m = par_nom(mouvements.lister())
    denis = m["Dr Denis ROUX"][0]                       # 9 rue E (cabinet 50, fermé) → 2 rue B (cabinet 21)
    assert (denis["telephone_ancien_cabinet"], denis["telephone_ancien_cabinet_source"]) == ("02 33 44 55 66", source)
    farid = m["Dr Farid NOIR"][0]                       # sur place : même cabinet 70
    assert farid["telephone"] == "02 33 77 88 99" and farid["telephone_ancien_cabinet"] is None
    assert m["Dr Anne-Lise DURAND"][0]["telephone_ancien_cabinet_source"] in (None, "RPPS")


# --- plan export terrain, lot 2 : lisibilité de « À faire » --------------------------------------------------------

def _sans_tel(c: tuple) -> tuple:
    return (*c[:5], None, *c[6:])


TERRAIN_AVANT = [C(90, "1 rue Centre", [], {11: "S", 12: "S", 14: "S"}),        # centre : P11 et P12 salariés
                 C(94, "3 rue Loin", [15]), C(95, "2 rue Dijon", [15], cp="21000"),   # P15 : ferme, garde Dijon
                 C(96, "6 rue Vieille", [16])]                                  # P16 : son cabinet quitte le registre
TERRAIN_APRES = [C(90, "1 rue Centre", [], {14: "S"}),
                 _sans_tel(C(92, "5 rue Neuve", [11])), _sans_tel(C(93, "5 rue Neuve", [12])),  # même adresse
                 C(95, "2 rue Dijon", [15], cp="21000"), _sans_tel(C(97, "9 rue Autre", [16]))]


@pytest.fixture
def terrain(tmp_path, monkeypatch):
    return batir(tmp_path, monkeypatch, {j: TERRAIN_AVANT if i == 0 else TERRAIN_APRES for i, j in enumerate(JOURS)})


def _feuilles(path) -> tuple[list[dict], list[dict], dict]:
    wb = load_workbook(path)
    def lignes(ws):
        h, *rs = list(ws.iter_rows(values_only=True))
        return [dict(zip(h, r)) for r in rs]
    return lignes(wb["À faire"]), lignes(wb["Détail"]), dict(wb["Lisez-moi"].iter_rows(values_only=True))


def test_depart_d_un_cabinet_de_groupe_lisible(tmp_path, monkeypatch):
    """Départ d'un cabinet de plusieurs praticiens : « À faire » garde une ligne pour le cabinet, « Détail » en donne une
    par praticien, sous le même identifiant, et le texte du cabinet groupe les praticiens par devenir."""
    from prospection.export_mouvements import ConfigExport

    batir(tmp_path, monkeypatch, suite(6))
    a_faire, detail, infos = _feuilles(export_mouvements.exporter(ConfigExport(profil="Complet"), apercu=True))
    cab = [x for x in a_faire if (x["evenement"] or "").startswith("Départ, sans successeur. Le cabinet a quitté")]
    assert len(cab) == 1 and "N'exercent plus, raison non précisée (2) : Dr Hugo GRIS, Dr Ines ROSE" in cab[0]["evenement"]
    lignes = [x for x in detail if x["id_mouvement"] == cab[0]["id_mouvement"]]
    assert [x["praticien"] for x in lignes] == ["Dr Hugo GRIS", "Dr Ines ROSE"]
    assert all(x["detail"].startswith("Le cabinet a quitté le RPPS (2 praticiens) ; Dr ") for x in lignes)
    assert infos["Lignes"].startswith("7 mouvements ; 8 lignes dans « Détail »")


def test_groupes_de_depart_dans_l_ordre_utile():
    dv = lambda **k: mouvements.Devenir(**{"rpps": "1", "decideur": True, "nouvelles": [], "connues": [], "salarie": [],
                                          "autre": [], "inscrit": True, **k})
    lieu = {"id_structure": "R1"}
    assert [mouvements.groupe_depart(x)[0] for x in (
        dv(nouvelles=[lieu]), dv(decideur=False, nouvelles=[lieu]), dv(connues=[lieu]), dv(salarie=[lieu]),
        dv(salarie_deja=[lieu]), dv(autre=[lieu]), dv(), dv(inscrit=False))] == [
        "installe", "ailleurs", "ailleurs", "salarie", "salarie_deja", "autre", "non_indique", "plus"]
    assert list(mouvements.GROUPES_DEPART) == ["installe", "ailleurs", "salarie", "salarie_deja", "autre", "non_indique",
                                               "plus"]


def test_terrain_regroupe_par_visite_et_trie_par_priorite(terrain):
    """Proposition § 5 et § 6 : une ligne par adresse pour un même événement, praticiens listés, action au pluriel,
    identifiants gardés ; priorité 1 d'abord ; « Détail » garde une ligne par praticien."""
    a_faire, detail, garde = _feuilles(export_mouvements.exporter(ConfigExport(code_commune="14258", rayon_km=40), apercu=True))
    neuve = [x for x in a_faire if x["Praticien"] and "BLEU" in x["Praticien"]]
    assert len(neuve) == 1 and neuve[0]["Praticien"] == "Dr Karim BLEU, Dr Lea MAUVE"
    assert a_faire[0] is not None and a_faire.index(neuve[0]) == 0                     # priorité 1 en tête
    ligne = neuve[0]
    assert ligne["Tél. ancien cabinet"] == "02 33 00 00 90" and ligne["Téléphone"] is None
    assert "leur ancien cabinet (CABINET 90) au 02 33 00 00 90 pour avoir leurs nouvelles coordonnées" in ligne["Que faire"]
    assert "demander le Dr Karim BLEU ou le Dr Lea MAUVE" in ligne["Que faire"]
    assert ligne["Source du numéro"] == "ancien cabinet : registre public des professionnels de santé"
    ids = ligne["id_mouvement"].split(" ; ")
    assert len(ids) == 2 and set(ids) <= {x["id_mouvement"] for x in detail}
    assert sum("rue Neuve" in (x["Adresse"] or "") for x in detail) == 2
    assert "regroupés" in garde["Lignes dans « À faire »"] and "par priorité" in garde["Lignes dans « À faire »"]
    assert all(len(x["Événement"]) <= mouvements.COURT_MAX for x in a_faire)
    assert all(not x["Tél. ancien cabinet"] for x in a_faire if x["Téléphone"])            # § 2 : seulement sans numéro
    # vocabulaire simple : ni sigle ni jargon dans « À faire »
    assert not any(re.search(r"\bRPPS\b|Sirene|CNAM|extraction", str(v)) for x in a_faire for v in x.values())
    # Complet : pas de regroupement, départs d'abord, noms techniques
    a_faire, _, garde = _feuilles(export_mouvements.exporter(ConfigExport(code_commune="14258", rayon_km=40,
                                                                          profil="Complet"), apercu=True))
    assert sum("BLEU" in (x["praticien"] or "") or "MAUVE" in (x["praticien"] or "") for x in a_faire) == 2
    assert a_faire[0]["evenement"].startswith("Départ") and "les départs d'abord" in garde["Lignes dans « À faire »"]


def test_action_hors_zone_et_ancien_cabinet_ferme(terrain):
    """§ 7 : pas de « le retrouver » hors du rayon ; § 2 : jamais le numéro d'un ancien cabinet qui a quitté le
    registre."""
    m = par_nom(mouvements.lister(zone=mouvements.Zone("14258", 40)))
    oscar = m["Dr Oscar BEIGE"][0]
    assert "hors de votre zone (Dijon, " in oscar["action"] and "retrouver" not in oscar["action"]
    assert "continue à Dijon" in oscar["evenement_court"]
    paul = m["Dr Paul CYAN"][0]
    assert not paul["telephone_ancien_utile"] and "02 33 00 00 96" not in paul["action"]
    sans_zone = par_nom(mouvements.lister())["Dr Oscar BEIGE"][0]
    assert "le retrouver à CABINET 95" in sans_zone["action"]                          # sans zone : rien n'est hors zone


def test_ecrire_action_regroupee_et_simple():
    p = {"oppose": False, "cas": "arrivee", "douteuse": True, "adresse": "5 rue Neuve, 14700 Falaise", "noms": ["Dr A"],
         "rs": "SELARL X", "tel": "02 33 00 00 01", "ancien": None, "destination": "", "successeur": "", "hors_zone": ""}
    assert mouvements.ecrire_action(p) == ("Vérifier d'abord : c'est peut-être une simple correction d'adresse. À confirmer "
                                           "d'abord (site du cabinet, annuaire santé Ameli). Ensuite : appeler le Dr A au "
                                           "02 33 00 00 01.")
    assert "annuaire santé de l'Assurance maladie" in mouvements.ecrire_action(p, simple=True)
    assert mouvements.ecrire_action(p, noms=["Dr A", "Dr B"]).endswith(
        "appeler SELARL X au 02 33 00 00 01, demander le Dr A ou le Dr B.")
    assert mouvements.ecrire_action({**p, "oppose": True}) == categories.ACTION_OPPOSITION


def test_vocabulaire_simple():
    from prospection import vocabulaire as v
    assert v.simple(categories.FIABILITES["sur"][1]).startswith("Lu tel quel dans le registre, sans rapprochement, ou "
                                                                 "confirmé par le répertoire officiel des entreprises")
    assert "que si le répertoire officiel des entreprises montre" in v.simple(categories.FIABILITES["sur"][1])
    assert v.source("Annuaire santé Ameli (CNAM) – extraction du 14/12/2026 – règle : seul fixe") == \
        "annuaire santé de l'Assurance maladie – liste du 14/12/2026"
    assert v.source("RPPS") == "registre public des professionnels de santé"


# --- plan export terrain, lot 3 : contrôle des numéros -------------------------------------------------------------

def _controle(**kw) -> "controle_tel.Controle":
    from prospection import controle_tel
    base = dict(prefixes={"0442": Counter({"13": 50, "06": 1}), "0487": Counter({"06": 20, "13": 15, "69": 10})},
                voisins={"06": {"06", "83", "04"}, "13": {"13", "84", "83"}}, numeros={}, ameli={})
    return controle_tel.Controle(**{**base, **kw})


def test_controle_indicatif_mesure():
    """§ 3 : un préfixe concentré ailleurs alerte ; un préfixe dispersé ou trop rare ne dit rien (D5)."""
    from prospection import controle_tel
    c = _controle()
    cannes = {"code_postal": "06400", "adresse": "1 rue A"}
    assert c.alertes("04 42 45 06 06", cannes) == [controle_tel.INDICATIF]
    assert c.alertes("04 42 45 06 06", {"code_postal": "13100", "adresse": "1 rue A"}) == []
    assert c.alertes("04 87 83 03 02", cannes) == []                              # dispersé : aucun avis
    assert c.alertes("04 93 00 00 00", cannes) == []                              # préfixe non mesuré
    assert controle_tel.Controle.court(c.alertes("04 42 45 06 06", cannes)) == "indicatif d'une autre région, à vérifier"


def test_controle_partage_portable_format_ameli():
    from prospection import controle_tel
    c = _controle(numeros={"0493000000": [("1RUEA|06400", frozenset({"P1"})), ("2RUEB|06400", frozenset({"P2"})),
                                          ("3RUEC|06400", frozenset({"P1"}))]},
                  ameli={("ANNELISEDURAND", "06400"): [("1 RUE A", "0493111111")]})
    ici = {"code_postal": "06400", "adresse": "1 rue A", "rpps_praticiens": ["P1"]}
    # 3 rue C : même praticien, pas un autre cabinet ; 1 rue A : soi-même
    assert c.alertes("04 93 00 00 00", ici) == ["numéro partagé avec 1 autre cabinet"]
    assert c.alertes("06 12 34 56 78", ici) == [controle_tel.PORTABLE]
    assert c.alertes(None, ici, brut="+33 12") == ["format invalide (+33 12)"]
    assert c.alertes(None, ici) == []
    assert c.alertes("04 93 22 22 22", ici, nom="Dr Anne-Lise DURAND", du_registre=True) == [
        "l'annuaire santé Ameli donne le 04 93 11 11 11 ; numéro utilisé : registre"]
    assert c.alertes("04 93 11 11 11", ici, nom="Dr Anne-Lise DURAND", du_registre=True) == []
    assert c.alertes("04 93 22 22 22", ici, nom="Dr Anne-Lise DURAND") == []      # numéro complété : déjà Ameli
    assert _controle(ameli=c.ameli, homonymes=frozenset({"ANNELISEDURAND"})).alertes(
        "04 93 22 22 22", ici, nom="Dr Anne-Lise DURAND", du_registre=True) == []


def test_numero_partage_signale_dans_l_export(tmp_path, monkeypatch):
    """Le numéro signalé reste livré ; l'alerte est dans « Info numéro » et, courte, dans l'action ; la fiabilité du
    mouvement ne change pas."""
    def tel(c, n):
        return (*c[:5], n, *c[6:])
    avant = [C(10, "11 rue Stable", [10], {4: "L"}), *AVANT, tel(C(85, "8 rue Z", [11]), "0233000021")]
    apres = [*APRES, tel(C(85, "8 rue Z", [11]), "0233000021")]
    batir(tmp_path, monkeypatch, {j: avant if i == 0 else apres for i, j in enumerate(JOURS)})
    monkeypatch.setattr(mouvements, "CONTROLE_TELEPHONES", False)
    sans = par_nom(mouvements.lister())
    assert not sans["Dr Denis ROUX"][0]["telephone_info"]
    monkeypatch.setattr(mouvements, "CONTROLE_TELEPHONES", True)
    denis = par_nom(mouvements.lister())["Dr Denis ROUX"][0]                       # cabinet 21 : 02 33 00 00 21
    assert denis["telephone"] == "02 33 00 00 21" and "numéro partagé avec 1 autre cabinet" in denis["telephone_info"]
    assert "au 02 33 00 00 21 (numéro partagé avec d'autres cabinets, à vérifier)" in denis["action"]
    assert denis["fiabilite"] == sans["Dr Denis ROUX"][0]["fiabilite"]
    a_faire, _, garde = _feuilles(export_mouvements.exporter(ConfigExport(code_commune="14258", rayon_km=40), apercu=True))
    ligne = next(x for x in a_faire if x["Praticien"] == "Dr Denis ROUX")
    assert ligne["Téléphone"] == "02 33 00 00 21" and "partagé" in ligne["Info téléphone"]
    assert "jamais retiré ni corrigé" in garde["Contrôle des numéros"]

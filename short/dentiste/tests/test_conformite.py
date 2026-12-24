"""R1.1 (plans/plan-conformite-rgpd-v5.md) : toute sortie destinée à un client passe par une seule règle de livraison.

Chaque entrée de ``conformite.SORTIES`` a ici sa vérification : une sortie « contrôlée » ne contient ni colonne
interdite, ni mot banni, ni nom de praticien du jeu de test ; une sortie « suspendue » refuse de produire autre chose
qu'un aperçu marqué « NE PAS ENVOYER ». Une sortie ajoutée au registre sans vérification fait échouer le test.
"""

import shutil
import subprocess
from datetime import date

import pytest

from prospection import conformite, courriel, linkedin, presentation, relances
from prospection.conformite import SortieSuspendue

from test_mouvements import PRENOMS, batir, suite

# noms et prénoms des praticiens fictifs du jeu de test : aucun ne doit sortir
NOMS = sorted({x for p in PRENOMS.values() for x in p})


# --- les règles ------------------------------------------------------------------------------------------------------

def test_colonnes_interdites():
    assert conformite.colonnes_interdites(["commune", "telephone"]) == []
    trouvees = conformite.colonnes_interdites(["rpps", "commune", "praticien_concerne", "email"])
    assert [t.split(" : ")[0] for t in trouvees] == ["rpps", "praticien_concerne", "email"]


@pytest.mark.parametrize("texte, attendu", [
    ("Fiabilité : sûr", ["sûr"]),
    ("Bien SÛR", ["sûr"]),
    ("Il n’exerce plus ici", ["n’exerce plus"]),
    ("structure détachée", ["détachée"]),
    ("Service certifié CNIL", ["certifié cnil"]),
    ("Dernière présence RPPS : 01/12/2026", ["dernière présence rpps"]),
    ("sûrement ; assurer ; mesure", []),
])
def test_vocabulaire_banni(texte, attendu):
    assert conformite.mots_bannis(texte) == attendu


@pytest.mark.parametrize("numero, mobile", [
    ("06 12 34 56 78", True), ("+33781234567", True), ("0692 12 34 56", True),
    ("03 80 12 34 56", False), ("+262262123456", False), (None, False), ("", False),
])
def test_mobile(numero, mobile):
    assert conformite.est_mobile(numero) is mobile


def test_noms_du_jeu_de_test_detectes():
    assert conformite.problemes(["Le cabinet de M. DURAND ouvre"], noms=NOMS)
    assert not conformite.problemes(["Deux cabinets ouverts à Falaise"], noms=NOMS)
    with pytest.raises(conformite.LivraisonRefusee, match="rpps"):
        conformite.controler([], colonnes=["rpps"], quoi="essai")


# --- le registre des sorties -----------------------------------------------------------------------------------------

def _sortie_premier_courriel(tmp_path, monkeypatch):
    donnees = {"prenom": "Camille", "code_postal": "14700", "date_debut": "2026-11-01", "date_fin": "2026-12-01",
               "distances_km": [3, 8, 12, 30], "source_adresse": "le site de votre labo",
               **{champ: 2 for champ, _, _ in courriel.COMPTEURS}}
    return list(courriel.premier_courriel(donnees, "Vendeur").values())


def _sortie_linkedin(tmp_path, monkeypatch):
    z = linkedin.ChiffresZone(sites=120, apparus=8, pct_telephone=72.5, praticiens=180, multi=30, centres=4,
                              communes=[("Falaise", 20)])
    p = {"prenom": "[Prénom]", "entreprise": "Labo fictif", "segment": "labo"}
    out = []
    for seg in linkedin.SEGMENTS:
        out += [linkedin.invitation(seg, p, z, "autour de Falaise"),
                linkedin.message(seg, p, z, "dans un rayon de 40 km autour de Falaise", "2026-11-01", "2026-12-01"),
                linkedin.relance(seg, p, "dans un rayon de 40 km autour de Falaise")]
    return out


def _sortie_presentation(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    d = presentation.preparer("14258", 40, out_dir=tmp_path / "presentation")
    textes = [p.read_text() for p in d.iterdir() if p.suffix == ".txt"]       # LISEZMOI : pour l'auteur seul
    pdf = d / "2-portrait-de-zone.pdf"
    assert pdf.read_bytes().startswith(b"%PDF")
    if shutil.which("pdftotext"):
        textes.append(subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True, check=True).stdout)
    return textes


def _sortie_resume_zone(tmp_path, monkeypatch):
    batir(tmp_path, monkeypatch, suite(6))
    r = presentation.resume("14258", 40)

    def textes(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for x in v.values():
                yield from textes(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                yield from textes(x)
    return list(textes(r))


def _sortie_message_test(tmp_path, monkeypatch):
    from test_message_test import preparer_essai

    rs = [preparer_essai(tmp_path, monkeypatch, etape=e) for e in ("test", "complet")]
    return [t for r in rs for t in (r["courriel"]["objet"], r["courriel"]["corps"], r["linkedin"])]


def _sortie_audit_clients(tmp_path, monkeypatch):
    """Registre aux noms du jeu de test ; le labo fournit d'autres noms : aucun nom du registre ne doit sortir (D6).
    La colonne « nom fourni » est la donnée du labo : exclue du contrôle."""
    from openpyxl import load_workbook

    from prospection import sous_traitance as st
    monkeypatch.setattr(st, "RACINE", tmp_path / "clients")
    reg = st.Registre([st.Structure(f"S{k}", "cabinet individuel", f"SELARL {nom}", None, f"{k} RUE DE LA GARE",
                                    "21000", "Dijon", f"+3338000000{k}", "RPPS", [(f"1000000000{k}", f"{prenom} {nom}")])
                       for k, (prenom, nom) in enumerate(list(PRENOMS.values())[:6])], "2026-12-20")
    liste = tmp_path / "liste.csv"
    liste.write_text("Nom;Adresse;CP\n" + "".join(f"Client {k};{k} rue de la Gare;21000\n" for k in range(6)))
    st.importer("labo-x", liste, abonnement=True)
    r = st.auditer("labo-x", registre=reg)
    ws = load_workbook(r["classeur"])["Audit"]
    i = [c.value for c in ws[1]].index("nom fourni")
    textes = [str(c) for row in ws.iter_rows(values_only=True) for k, c in enumerate(row) if k != i and c]
    textes += [r["guide"].read_text()]
    del reg.structures["S0"]
    v = st.veiller("labo-x", registre=st.Registre(list(reg.structures.values()), "2026-12-27"))
    textes += [str(x) for a in v["alertes"] for k, x in a.items() if k != "nom fourni" and x]
    return textes


def _sortie_signaux(tmp_path, monkeypatch):
    """Historique fictif (praticiens nommés dans ``detail``) ; toutes les structures livrables pour qu'il y ait des
    signaux : ni nom ni numéro RPPS ne doit en sortir, dans les deux profils."""
    from prospection import export_signaux, signaux

    batir(tmp_path, monkeypatch, suite(6))
    monkeypatch.setattr(signaux, "natures", lambda: {f"R{n:014d}": "livrable" for n in range(100)})
    r = signaux.lister()
    assert r.signaux, "aucun signal dans le jeu de test"
    textes = []
    for profil in export_signaux.PROFILS:
        p = export_signaux.exporter(export_signaux.ConfigSignaux(profil=profil, client="Labo X"),
                                    path=tmp_path / f"{profil}.xlsx", resultat=r)
        textes += conformite.textes_xlsx(p)
    return textes + [str(v) for s in r.signaux for v in s.values() if v]


def _sortie_portrait(tmp_path, monkeypatch):
    from prospection import portrait
    batir(tmp_path, monkeypatch, suite(6))
    p = portrait.calculer(portrait.ZonePortrait("14258", 40))
    pdf = portrait.ecrire_pdf(p, tmp_path / "portrait.pdf")
    assert pdf.exists()
    return [portrait.html(p)]


def _sortie_rapport_zone(tmp_path, monkeypatch):
    """Rapport de zone sur l'historique fictif, toutes les structures livrables : PDF et classeur en comptes
    seulement, sans nom de praticien ni dénomination de structure."""
    import prospection
    from prospection import portrait, rapport_zone, signaux

    batir(tmp_path, monkeypatch, suite(6))
    monkeypatch.setattr(prospection, "DATA_DIR", tmp_path)
    monkeypatch.setattr(signaux, "natures", lambda: {f"R{n:014d}": "livrable" for n in range(100)})
    o = rapport_zone.produire(portrait.ZonePortrait("14258", 40), "2026-11")
    assert o["rapport"]["signaux"]["total"] > 0 and o["pdf"].exists()
    textes = conformite.textes_xlsx(o["xlsx"]) + [rapport_zone.html(o["rapport"])]
    noms = {s["structure"] for s in signaux.lister().signaux if s["structure"]}
    assert noms and not any(n in t for n in noms for t in textes)
    return textes


def _sortie_alertes_concurrents(tmp_path, monkeypatch):
    """Alertes concurrents sur des labos fictifs : un labo en nom propre (une personne) n'est jamais nommé, et
    l'annonce BODACC n'est jamais qualifiée (D7)."""
    from datetime import date

    from test_concurrents import construire_monde

    from prospection import concurrents

    con = construire_monde(tmp_path, monkeypatch)
    try:
        cfg = concurrents.ConfigConcurrents(commune="14258", rayon_km=40, du=date(2026, 12, 1), au=date(2026, 12, 19))
        p = concurrents.exporter(cfg, con, path=tmp_path / "concurrents.xlsx", le=date(2026, 12, 19))
    finally:
        con.close()
    textes = conformite.textes_xlsx(p)
    assert any("Annonce BODACC publiée le" in t for t in textes)
    assert not any(m in t for m in ("DUPONT", "Procédures", "redressement", "liquidation") for t in textes)
    return textes


def _sortie_newsletter(tmp_path, monkeypatch):
    """Newsletter et flash : chiffres agrégés seulement ; aucun labo ni praticien nommé, aucune commune."""
    from test_concurrents import construire_monde
    from test_mouvements import batir, suite

    from prospection import newsletter

    batir(tmp_path, monkeypatch, suite(6))
    con = construire_monde(tmp_path, monkeypatch)
    try:
        o = newsletter.produire("2026-11", con=con, dossier_textes=tmp_path / "textes", sortie=tmp_path / "out")
    finally:
        con.close()
    f = newsletter.flash("Flash fictif", "Un texte.", sortie=tmp_path / "out")
    textes = [o[k].read_text(encoding="utf-8") for k in ("html", "txt")] + [f["html"].read_text(encoding="utf-8")]
    assert not any(m in t for m in ("FICTIF", "LABO DENTAIRE DU CALVADOS", "DUPONT", "Falaise", "Argentan")
                   for t in textes)
    return textes


def _sortie_offre(tmp_path, monkeypatch):
    """Fiche d'offre du dossier de démonstration : chiffres de la zone seulement."""
    from prospection import demo
    from prospection.documents import render_html

    zone = {"nom": "40 km autour de Falaise", "le": "19/12/2026", "signaux": 12, "avec_telephone": 5, "indices": 4,
            "alertes": 2}
    return [render_html("offre-abonnement.html.j2", vendeur={"nom": "Vendeur", "email": "v@exemple.invalid"},
                        prix=demo.PRIX_DEFAUT, zone=zone)]


def _sortie_relances(tmp_path, monkeypatch):
    from prospection import appels, sms

    r = {"entreprise": "Labo fictif", "interlocuteur": "Camille Test", "zone": "14", "sites_zone": "120",
         "prix_annonce": "49"}
    vendeur = {"nom": "Vendeur", "email": "vendeur@example.org", "telephone": "03 80 00 00 00"}
    out = []
    for kind in relances.TYPES:
        out += list(relances.contenu(kind, r, vendeur))
        a = appels.appel(kind, r, vendeur)
        out += [a.accroche, a.si_oui, a.si_non, a.repondeur]
        if kind in sms.TYPES:
            out.append(sms._texte(kind, r, vendeur))
    return out


def _suspendu_extrait_gratuit(tmp_path, monkeypatch):
    from prospection import fichier, vente

    with pytest.raises(SortieSuspendue):
        vente.gratuit(fichier.parse_zone("21"), network=False, out_dir=tmp_path)


def _sortie_fichier_client(tmp_path, monkeypatch):
    """R4.6 / R4.7 : fichier livré d'une commande sur l'archive fictive, toutes structures livrables ; sans
    destinataire, refusé ; hors commande (``fichier.build``), seul l'aperçu existe."""
    import prospection
    from prospection import fichier, segment, signaux

    from conftest import _ToutLivrable
    from test_v4 import construire_v4env

    env = construire_v4env(tmp_path, monkeypatch)
    monkeypatch.setattr(prospection, "DATA_DIR", env)
    monkeypatch.setattr(signaux, "natures", lambda: _ToutLivrable())
    spec = segment.charger({"zone": {"type": "departements", "codes": ["21"]}})
    with pytest.raises(ValueError, match="destinataire"):
        segment.produire(spec, out_dir=env / "x", network=False, siret=False)
    with pytest.raises(SortieSuspendue, match="commande"):
        fichier.build(fichier.parse_zone("21"), network=False, out_dir=env / "x")
    path, stats = segment.produire(spec, commande="C-1", out_dir=env / "out", network=False, siret=False,
                                   destinataire="Labo X")
    assert stats["lignes"] and not path.name.startswith("APERCU-")
    return conformite.textes_xlsx(path)


def _suspendu_export_mouvements_client(tmp_path, monkeypatch):
    from prospection import export_mouvements

    batir(tmp_path, monkeypatch, suite(6))
    with pytest.raises(SortieSuspendue, match="R4"):
        export_mouvements.exporter(export_mouvements.ConfigExport())
    apercu = export_mouvements.exporter(export_mouvements.ConfigExport(apercu=True))
    assert apercu.name.startswith("APERCU-")
    assert any("NE PAS ENVOYER" in t for t in conformite.textes_xlsx(apercu))
    # la version interne (auteur seul) reste
    assert export_mouvements.exporter(export_mouvements.ConfigExport(version="interne")).exists()


def _sortie_page_information(tmp_path, monkeypatch):
    """Page publique d'information (D18) et déclaration data.gouv.fr."""
    from prospection import information

    o = information.produire(sortie=tmp_path / "page")
    return [(o["dossier"] / f).read_text(encoding="utf-8") for f in o["fichiers"]]


def _sortie_tournees(tmp_path, monkeypatch):
    """D18.8 : tournées de visite sur l'archive fictive (règles v5.3 : aucun nom)."""
    from test_tournees import produire_essai

    o = produire_essai(tmp_path, monkeypatch, client="Labo X")
    return conformite.textes_xlsx(o["classeur"])


VERIFICATIONS = {
    "tournees": _sortie_tournees,
    "page_information": _sortie_page_information,
    "offre": _sortie_offre,
    "newsletter": _sortie_newsletter,
    "premier_courriel": _sortie_premier_courriel,
    "linkedin": _sortie_linkedin,
    "presentation": _sortie_presentation,
    "resume_zone": _sortie_resume_zone,
    "message_test": _sortie_message_test,
    "portrait": _sortie_portrait,
    "rapport_zone": _sortie_rapport_zone,
    "relances": _sortie_relances,
    "alertes_concurrents": _sortie_alertes_concurrents,
    "signaux": _sortie_signaux,
    "audit_clients": _sortie_audit_clients,
    "extrait_gratuit": _suspendu_extrait_gratuit,
    "fichier_client": _sortie_fichier_client,
    "export_mouvements_client": _suspendu_export_mouvements_client,
}


def test_chaque_sortie_client_est_verifiee():
    assert set(VERIFICATIONS) == set(conformite.SORTIES)


@pytest.mark.parametrize("nom", sorted(conformite.SORTIES))
def test_sortie_client(nom, tmp_path, monkeypatch):
    etat, _ = conformite.SORTIES[nom]
    resultat = VERIFICATIONS[nom](tmp_path, monkeypatch)
    if etat == conformite.CONTROLEE:
        assert resultat, f"{nom} : rien à contrôler"
        assert conformite.problemes(resultat, noms=NOMS) == []
    else:
        assert etat == conformite.SUSPENDUE and resultat is None


# --- R1.6 : durées ---------------------------------------------------------------------------------------------------

def test_durees_d3():
    from prospection import categories, conservation

    assert conservation.valable_jusqu_au("2026-12-01", "reprise") == "2027-05-30"          # 180 jours
    assert conservation.valable_jusqu_au("2026-12-01", "deuxieme_site") == "2027-03-31"    # 120 jours
    assert conservation.valable_jusqu_au("2026-12-01", "demenage") == "2027-03-01"         # 90 jours
    assert conservation.a_contacter_avant("2026-12-01", "nouvelle_adresse") == "2026-12-31"   # nouveau cabinet : 30
    assert conservation.a_contacter_avant("2026-12-01", "passage_titulaire") == "2027-01-30"  # nouveau titulaire : 60
    assert conservation.a_contacter_avant("2026-12-01", "deuxieme_site") == "2027-03-01"      # autres : 90
    assert conservation.valable_jusqu_au("2026-12-01", "inconnu") is None
    assert conservation.a_contacter_avant("2026-12-01", None) is None
    assert conservation.encore_valable("2026-12-01", "demenage", date(2027, 3, 1))
    assert not conservation.encore_valable("2026-12-01", "demenage", date(2027, 3, 2))
    # chaque sous-type livrable d'une catégorie a sa durée
    livrables = {s.code for c in categories.CATEGORIES if c.priorite for s in c.sous_types if s.priorite}
    assert livrables <= set(conservation.CONSERVATION)
    assert categories.SOUS_TYPES["reprise"][1].dict()["fenetre_jours"] == 60


def test_plafond_de_douze_mois(tmp_path):
    from prospection import conservation, segment

    trop = tmp_path / "c.toml"
    trop.write_text("[conservation]\nreprise = 400\n[fenetre]\ndefaut = 90\n")
    with pytest.raises(ValueError, match="de 1 à 365"):
        conservation.charger(trop)
    orphelin = tmp_path / "o.toml"
    orphelin.write_text("[conservation]\nreprise = 180\n[fenetre]\ndemenage = 30\ndefaut = 90\n")
    with pytest.raises(ValueError, match="sans durée"):
        conservation.charger(orphelin)
    with pytest.raises(ValueError, match="12 mois"):
        segment.Periode(du=date(2025, 1, 1), au=date(2026, 6, 1))
    assert segment.Periode(du=date(2026, 1, 1), au=date(2026, 12, 31))


# --- R1.7 : seuils d'anonymat ----------------------------------------------------------------------------------------

COMMUNES = {"14258": {"nom": "Falaise"}, "14001": {"nom": "A"}, "14002": {"nom": "B"}, "14003": {"nom": "C"},
            "14004": {"nom": "D"}, "61006": {"nom": "Argentan"}, "75112": {"nom": "Paris 12e"}}
EPCI = {"communes": {"14258": "E1", "14001": "E1", "14002": "E1", "14003": "E2", "14004": "E2", "61006": "E3",
                     "75056": "E4"},
        "epcis": {"E1": "CC du Pays de Falaise", "E2": "CC voisine", "E3": "CC Argentan", "E4": "Métropole"}}


@pytest.fixture
def ref_geo(monkeypatch):
    from prospection import geo

    monkeypatch.setattr(geo, "communes", lambda: COMMUNES)
    monkeypatch.setattr(geo, "epci", lambda: EPCI)


def test_compte_publiable():
    from prospection import agregats

    assert [agregats.compte_publiable(n) for n in (0, 1, 2, 3, 10)] == [0, "moins de 3", "moins de 3", 3, 10]
    assert agregats.compte_publiable(4, agregats.SEUIL_CNAM) == "moins de 5"


def test_regroupement_commune_epci_departement(ref_geo):
    from prospection import agregats

    cases = agregats.regrouper({"14258": 4, "14001": 1, "14002": 2, "14003": 1, "61006": 1, "14004": 0})
    vues = [(c.niveau, c.code, c.nombre, c.communes) for c in cases]
    assert vues == [
        ("commune", "14258", 4, ("14258",)),                 # au seuil : publiée seule
        ("epci", "E1", 3, ("14001", "14002")),               # 1 + 2 sous le seuil, réunies dans leur EPCI
        ("departement", "14", None, ("14003",)),             # EPCI sous le seuil : département, « moins de 3 »
        ("departement", "61", None, ("61006",)),
    ]
    assert cases[0].nom == "Falaise" and cases[1].nom == "CC du Pays de Falaise"
    assert cases[2].libelle == "moins de 3" and cases[2].nom == "Calvados"
    # aucune case publiée de 1 ou 2, et les cases ne se recouvrent pas
    assert all(c.nombre is None or c.nombre >= agregats.SEUIL for c in cases)
    toutes = [x for c in cases for x in c.communes]
    assert len(toutes) == len(set(toutes))


def test_arrondissement_et_commune_sans_epci(ref_geo):
    from prospection import agregats, geo

    assert geo.epci_de("75112") == "E4" and geo.epci_de("99999") is None
    cases = agregats.regrouper({"75112": 3, "dep:2A": 2, "dep:2B": 5})
    assert [(c.niveau, c.code, c.nombre) for c in cases] == [
        ("commune", "75112", 3), ("departement", "2A", None), ("departement", "2B", 5)]


# --- R1.8 : pseudonymisation et liste d'opposition -------------------------------------------------------------------

def test_pseudonyme_python_et_sql_identiques():
    import os
    import stat

    import duckdb

    from prospection import pseudonyme

    p = pseudonyme.de("10101234567")
    assert len(p) == 64 and p == pseudonyme.de(" 10101234567 ") and p != pseudonyme.de("10101234568")
    assert pseudonyme.de("") is None
    sql = duckdb.connect().execute(f"SELECT {pseudonyme.sql('x')} FROM (SELECT '10101234567' AS x)").fetchall()[0][0]
    assert sql == p
    assert stat.S_IMODE(os.stat(pseudonyme.chemin()).st_mode) == 0o600
    assert "10101234567" not in pseudonyme.chemin().read_text()


def test_liste_d_opposition_minimale(tmp_path):
    from fastapi.testclient import TestClient

    from prospection import opposition, pseudonyme, store
    from prospection.api import create_app

    db = tmp_path / "app.sqlite"
    client = TestClient(create_app(db))
    r = client.post("/v1/oppositions", json={"type": "rpps", "valeur": "10101234567", "source": "courriel"})
    assert r.status_code == 201 and r.json()["valeur"] == pseudonyme.de("10101234567")
    assert client.post("/v1/oppositions", json={"type": "rpps", "valeur": pseudonyme.de("10101234567")}
                       ).status_code == 409                                      # même pseudonyme : déjà là
    assert client.post("/v1/oppositions", json={"type": "telephone", "valeur": "03 80 12 34 56"}).status_code == 201
    con = store.connect(db)
    # un numéro en clair saisi avant la v5.3 est pseudonymisé à l'ouverture suivante
    con.execute("INSERT INTO opposition (type, valeur, source, recu_le) VALUES ('rpps', '10109999999', '', '2026-12-01')")
    con.close()
    con = store.connect(db)
    valeurs = [r[0] for r in con.execute("SELECT valeur FROM opposition WHERE type = 'rpps'")]
    assert pseudonyme.de("10109999999") in valeurs and not any(v.isdigit() for v in valeurs)
    csv = store.exporter_oppositions(con, tmp_path / "opp.csv")
    texte = csv.read_text()
    assert texte.splitlines()[0] == "rpps_pseudo;id_structure;siret;telephone"
    assert "10101234567" not in texte and ";;;0380123456" in texte
    import duckdb

    d = duckdb.connect()
    assert opposition.load(d, [csv]) == 3
    assert opposition.telephones_opposes(d) == {"380123456"}


def test_un_numero_mobile_bloque_la_livraison():
    """Filet : une cellule qui n'est qu'un numéro mobile, quelle que soit la colonne (ex. standard d'un gestionnaire)."""
    assert conformite.problemes(["+33677974218"]) == ["numéro mobile : +33677974218"]
    assert conformite.problemes(["06 77 97 42 18"])
    assert conformite.problemes(["+33380123456", "88069556400018", "Appelez le 06 77 97 42 18 demain"]) == []

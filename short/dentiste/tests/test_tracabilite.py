"""R4.7 : journal des livraisons, filigrane, propagation des oppositions (art. 19). Données fictives."""

from email import message_from_bytes

import pytest

from prospection import pseudonyme, store, tracabilite


@pytest.fixture
def con(tmp_path):
    c = store.connect(tmp_path / "app.sqlite")
    yield c
    c.close()


def _opposer(con, type_, valeur):
    con.execute("INSERT INTO opposition (type, valeur, recu_le) VALUES (?, ?, '2026-12-21')",
                (type_, store.valeur_opposition(type_, valeur)))
    return con.execute("SELECT max(id) FROM opposition").fetchone()[0]


def test_journal_et_propagation(con, tmp_path, monkeypatch):
    monkeypatch.setattr(tracabilite, "DATA_DIR", tmp_path)
    con.execute("INSERT INTO client (nom, courriel, cree_le) VALUES ('Labo A', 'a@exemple.fr', '2026-12-01')")
    a = tracabilite.enregistrer(con, "fichier", destinataire="Labo A", client_id=1, commande="C-1",
                                fichier="out/fichiers/a.xlsx", lignes=[
                                    {"id_structure": "S1", "siret": "111 222 333 00011", "telephone": "03 80 00 00 01"},
                                    {"id_structure": "S2", "siret": None, "telephone": None}])
    tracabilite.enregistrer(con, "signaux", destinataire="Labo B", fichier="out/signaux/b.xlsx", lignes=[
        {"id_ligne": "sig1", "id_structure": "S1", "siret": "11122233300011", "telephone": "+33380000001"}])
    assert con.execute("SELECT nb_lignes FROM envoi WHERE id = ?", (a,)).fetchone()[0] == 2
    assert {tuple(r) for r in con.execute("SELECT id_ligne, siret, telephone FROM envoi_ligne")} == {
        ("S1", "11122233300011", "380000001"), ("S2", None, None), ("sig1", "11122233300011", "380000001")}

    for type_, valeur in (("id_structure", "S1"), ("siret", "11122233300011"), ("siret", "111222333"),
                          ("telephone", "03.80.00.00.01")):
        d = tracabilite.destinataires(con, _opposer(con, type_, valeur))
        assert [x["destinataire"] for x in d] == ["Labo A", "Labo B"], (type_, valeur)
        assert d[0]["lignes"] == ["S1"] and d[1]["lignes"] == ["sig1"] and d[0]["courriel"] == "a@exemple.fr"
    assert tracabilite.destinataires(con, _opposer(con, "id_structure", "S9")) == []

    # par numéro RPPS (gardé sous pseudonyme) : les structures où exerce le praticien
    monkeypatch.setattr(tracabilite, "structures_du_praticien", lambda p: {"S2"} if p == pseudonyme.de("10000000001")
                        else set())
    d = tracabilite.destinataires(con, _opposer(con, "rpps", "10000000001"))
    assert [(x["destinataire"], x["lignes"]) for x in d] == [("Labo A", ["S2"])]

    oid = con.execute("SELECT id FROM opposition WHERE type = 'id_structure' AND valeur = 'S1'").fetchone()[0]
    chemins = tracabilite.brouillons(con, oid)
    assert len(chemins) == 2 and all(p.parent == tmp_path / "out" / "propagation" / f"opposition-{oid}" for p in chemins)
    msg = message_from_bytes(chemins[0].read_bytes())
    assert msg["X-Unsent"] == "1" and "a@exemple.fr" in msg["To"]
    corps = msg.get_payload(decode=True).decode()
    assert "S1" in corps and "a.xlsx" in corps and "C-1" in corps
    assert "To" not in message_from_bytes(chemins[1].read_bytes())             # Labo B : pas de courriel connu
    with pytest.raises(LookupError):
        tracabilite.destinataires(con, 999)


def test_livraison_refusee_sans_destinataire(con):
    with pytest.raises(ValueError, match="destinataire"):
        tracabilite.enregistrer(con, "fichier", destinataire=" ", fichier="x", lignes=[])
    with pytest.raises(ValueError, match="export"):
        tracabilite.enregistrer(con, "autre", destinataire="A", fichier="x", lignes=[])


def test_signaux_livres_au_journal(con, tmp_path, monkeypatch):
    from datetime import date

    from openpyxl import load_workbook

    from prospection import export_signaux, signaux

    from test_signaux import LE, M

    r = signaux.construire([M(1, "reprise", sirene_avis="cree", siret="11122233300011")], natures={}, structures={},
                           le=LE)
    monkeypatch.setattr(signaux, "lister", lambda **k: r)
    monkeypatch.setattr(export_signaux, "DATA_DIR", tmp_path)
    with pytest.raises(ValueError, match="client"):
        export_signaux.livrer(export_signaux.ConfigSignaux(), con)
    path, eid = export_signaux.livrer(export_signaux.ConfigSignaux(client="Labo C", commande="C-9"), con,
                                      le=date(2026, 12, 21))
    assert load_workbook(path).properties.description == "Licence : Labo C, commande C-9"
    e = con.execute("SELECT * FROM envoi WHERE id = ?", (eid,)).fetchone()
    assert (e["export"], e["destinataire"], e["commande"], e["nb_lignes"]) == ("signaux", "Labo C", "C-9", 1)
    ligne = con.execute("SELECT * FROM envoi_ligne").fetchone()
    assert ligne["id_ligne"] == r.signaux[0]["id_signal"] and ligne["siret"] == "11122233300011"


def test_obligations_du_lisez_moi(monkeypatch):
    """R4.8 : obligations du client, modèle de mention et lien vers la page de bon usage ; sans page, aucune
    livraison (D11)."""
    from prospection import conformite, obligations

    from conftest import URL_BON_USAGE

    lignes = dict(obligations.lignes())
    assert {"Au premier contact", "Modèle de mention", "Opposition", "Appels", "Licence",
            "Bon usage des données"} <= set(lignes)
    assert lignes["Bon usage des données"] == URL_BON_USAGE and URL_BON_USAGE in lignes["Modèle de mention"]
    assert "72 heures" in lignes["Opposition"] and "jamais le dimanche" in lignes["Appels"]
    assert not conformite.problemes(lignes.values())
    assert obligations.exiger_page() == URL_BON_USAGE

    monkeypatch.setattr(obligations, "url_page", lambda: "")
    assert dict(obligations.lignes())["Bon usage des données"] == obligations.SANS_PAGE
    with pytest.raises(conformite.LivraisonRefusee, match="bon usage"):
        obligations.exiger_page()


def test_page_lue_dans_la_configuration(tmp_path, monkeypatch):
    import importlib

    from prospection import obligations, vente

    reel = importlib.reload(obligations)          # sans le remplacement de conftest
    monkeypatch.setattr(vente, "DATA_DIR", tmp_path)
    (tmp_path / "vendeur.toml").write_text('[vendeur]\nnom = "X"\n', encoding="utf-8")
    assert reel.url_page() == ""
    (tmp_path / "vendeur.toml").write_text('[vendeur]\nnom = "X"\n[bon_usage]\nurl = " https://a.invalid/p "\n',
                                           encoding="utf-8")
    assert reel.url_page() == "https://a.invalid/p"


def test_livraisons_refusees_sans_page(con, tmp_path, monkeypatch):
    from prospection import conformite, export_signaux, obligations, segment

    monkeypatch.setattr(obligations, "url_page", lambda: "")
    with pytest.raises(conformite.LivraisonRefusee):
        export_signaux.livrer(export_signaux.ConfigSignaux(client="Labo C"), con)
    with pytest.raises(conformite.LivraisonRefusee):
        segment.produire(segment.charger({"zone": {"type": "departements", "codes": ["21"]}}), destinataire="Labo C",
                         out_dir=tmp_path, network=False)
    assert not con.execute("SELECT count(*) FROM envoi").fetchone()[0]

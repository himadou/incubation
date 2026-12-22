"""Dossier de démonstration pour un labo prospect (D17, phase de test ; données fictives)."""

from datetime import date

from openpyxl import load_workbook

from prospection import conformite, demo, obligations

from test_concurrents import construire_monde
from test_mouvements import batir, suite
from test_rapport_zone import sources  # noqa: F401  (fixture)


def test_dossier_de_demonstration(tmp_path, monkeypatch, sources, tout_livrable):  # noqa: F811
    import prospection
    from prospection import export_signaux, presentation

    batir(tmp_path, monkeypatch, suite(6))
    con = construire_monde(tmp_path, monkeypatch)
    for m in (prospection, export_signaux):
        monkeypatch.setattr(m, "DATA_DIR", tmp_path)
    monkeypatch.setattr(presentation, "MIN_LIGNES", 0)
    monkeypatch.setattr(obligations, "url_page", lambda: "")                 # pas de page : plus un préalable (D17)
    monkeypatch.setattr(obligations, "courriel_vendeur", lambda: "vendeur@exemple.invalid")
    try:
        o = demo.preparer("14258", 40, prospect="Labo Démo", con=con, le=date(2026, 12, 19), out_dir=tmp_path / "demo")
        envois = con.execute("SELECT export, destinataire, commande FROM envoi ORDER BY id").fetchall()
    finally:
        con.close()
    assert {"1-premier-message.txt", "2-portrait-de-zone.pdf", "3-rapport-de-zone.pdf", "3-rapport-de-zone.xlsx",
            "4-signaux.xlsx", "5-alertes-concurrents.xlsx", "6-offre.pdf", "LISEZMOI.html"} <= set(o["fichiers"])
    # signaux et alertes inscrits au journal sous le nom du prospect
    assert [tuple(e) for e in envois] == [("signaux", "Labo Démo", "démonstration"),
                                         ("concurrents", "Labo Démo", "démonstration")]
    textes = conformite.textes_xlsx(o["dossier"] / "4-signaux.xlsx")
    assert any("écrire à vendeur@exemple.invalid" in t for t in textes)
    assert load_workbook(o["dossier"] / "4-signaux.xlsx").properties.description.startswith("Licence : Labo Démo")
    assert o["chiffres"]["alertes"] >= 1 and o["chiffres"]["nom"] == "40 km autour de Falaise"


def test_offre_seule(tmp_path, monkeypatch):
    monkeypatch.setattr(demo, "prix", lambda: {"essentiel": 29, "pro": 49, "reduction_testeurs": 50})
    p = demo.offre(tmp_path / "offre.pdf")
    assert p.exists() and p.stat().st_size > 1000

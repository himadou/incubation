"""R7.2 : alertes concurrents (labos fictifs, flux Sirene et annonces BODACC simulés)."""

from datetime import date

import pytest
from openpyxl import load_workbook

from prospection import concurrents, conformite, mouvements, store

LE = date(2026, 12, 19)
# Falaise (14258) au centre ; Argentan (61006) à ~ 20 km ; Dijon (21231) hors zone
LIEUX = {"14258": (48.895, -0.193, "FALAISE", "14700"), "61006": (48.74, -0.02, "ARGENTAN", "61200"),
         "21231": (47.32, 5.04, "DIJON", "21000")}


def _labo(con, siren, nom, commune, *, ei=False, opposition=False, certain=True, sirets=("00011",)):
    con.execute("INSERT INTO labo (siren, nom, est_labo_certain, est_entrepreneur_individuel, "
                "opposition_diffusion_commerciale, raw_json, premier_import, fetched_at) VALUES (?,?,?,?,?,'{}','x','x')",
                (siren, nom, int(certain), int(ei), int(opposition)))
    lat, lon, ville, cp = LIEUX[commune]
    for nic in sirets:
        con.execute("INSERT INTO labo_etablissement (siret, siren, code_postal, code_commune, commune, departement, "
                    "latitude, longitude, fetched_at) VALUES (?,?,?,?,?,?,?,?,'x')",
                    (siren + nic, siren, cp, commune, ville, commune[:2], lat, lon))


def _ferme(siret, jour, *, cj="5499", cesse=True, commune="61006", diffusion="O"):
    lat, lon, ville, cp = LIEUX[commune]
    return {"siret": siret, "siren": siret[:9], "statutDiffusionEtablissement": diffusion,
            "adresseEtablissement": {"codeCommuneEtablissement": commune, "codePostalEtablissement": cp,
                                     "libelleCommuneEtablissement": ville},
            "periodesEtablissement": [{"dateFin": None, "dateDebut": jour, "etatAdministratifEtablissement": "F"}],
            "uniteLegale": {"categorieJuridiqueUniteLegale": cj, "etatAdministratifUniteLegale": "C" if cesse else "A",
                            "statutDiffusionUniteLegale": "O"}}


def _annonce(id_, siren, jour):
    return {"id": id_, "dateparution": jour, "familleavis": "collective", "familleavis_lib": "Procédures collectives",
            "typeavis": "annonce", "sirens": [siren], "url_complete": f"https://www.bodacc.fr/x?q.id=id:{id_}"}


def construire_monde(tmp_path, monkeypatch):
    """Base de labos fictifs, flux et annonces simulés ; aussi pour test_conformite."""
    from test_mouvements import REF

    monkeypatch.setattr(mouvements.geo, "communes", lambda: REF)
    monkeypatch.setattr(mouvements.ameli, "snapshots", lambda: [])
    mouvements._communes_version.cache_clear()
    con = store.connect(tmp_path / "app.sqlite")
    _labo(con, "111111111", "LABO DENTAIRE DU CALVADOS", "61006")          # cesse : labo fermé
    _labo(con, "222222222", "PROTHESE NORMANDE", "61006", sirets=("00011", "00022"))   # un établissement ferme
    _labo(con, "333333333", "DUPONT Jean", "61006", ei=True)                  # nom propre : indice seulement
    _labo(con, "444444444", "LABO OPPOSE", "61006", opposition=True)
    _labo(con, "555555555", "LABO DE DIJON", "21231")                         # hors zone
    _labo(con, "666666666", "ORTHOPEDIE X", "61006", certain=False)           # pas un labo dentaire
    _labo(con, "777777777", "MON LABO", "61006")                              # le client
    con.commit()
    flux = [_ferme("11111111100011", "2026-12-02"), _ferme("22222222200022", "2026-12-03", cesse=False),
            _ferme("33333333300011", "2026-12-04", cj="1000"), _ferme("44444444400011", "2026-12-05"),
            _ferme("55555555500011", "2026-12-05", commune="21231"), _ferme("66666666600011", "2026-12-05"),
            _ferme("77777777700011", "2026-12-06"), _ferme("11111111100099", "2026-12-07"),
            _ferme("11111111100088", "2026-08-01")]                           # avant la période
    annonces = [_annonce("B1", "222222222", "2026-12-10"), _annonce("B2", "333333333", "2026-12-10"),
                _annonce("B3", "555555555", "2026-12-10"), _annonce("B4", "444444444", "2026-12-11")]
    from prospection.ingest import bodacc, sirene_flux

    monkeypatch.setattr(sirene_flux, "lire", lambda **k: flux)
    monkeypatch.setattr(bodacc, "annonces_labos", lambda: annonces)
    return con


@pytest.fixture
def monde(tmp_path, monkeypatch):
    con = construire_monde(tmp_path, monkeypatch)
    yield con
    con.close()


def test_alertes_de_la_zone(monde):
    r = concurrents.calculer(monde, zone=mouvements.Zone("14258", 40), du=date(2026, 12, 1), au=LE, le=LE,
                             exclure_siren=["777777777"])
    par = {(a["siren"], a["type"]) for a in r.alertes}
    assert par == {("111111111", concurrents.LABO_FERME), ("222222222", concurrents.ETABLISSEMENT_FERME),
                   ("222222222", concurrents.ANNONCE_BODACC)}
    bodacc_ = next(a for a in r.alertes if a["type"] == concurrents.ANNONCE_BODACC)
    assert bodacc_["alerte"] == "Annonce BODACC publiée le 10/12/2026"          # D7 : jamais la rubrique
    assert bodacc_["lien"].endswith("id:B1") and bodacc_["distance_km"] is not None
    assert "Procédures" not in str(r.alertes) and "DUPONT" not in str(r.alertes)
    assert r.ecartes["votre labo"] == 1 and r.ecartes["diffusion Sirene partielle ou opposition commerciale"] == 2
    assert r.ecartes["même labo, autre établissement fermé"] == 1
    # le labo en nom propre : une case d'indice (« moins de 3 »), jamais une ligne
    assert list(r.indices) == ["2026-12"] and r.indices["2026-12"][0].nombre is None
    assert concurrents.resume(r) == {"par_type": {concurrents.LABO_FERME: 1, concurrents.ETABLISSEMENT_FERME: 1,
                                                  concurrents.ANNONCE_BODACC: 1}, "indices": 1, "en_nom_propre": 0}
    dijon = concurrents.calculer(monde, departements=["21"], du=date(2026, 12, 1), au=LE, le=LE)
    assert {(a["siren"], a["type"]) for a in dijon.alertes} == {("555555555", concurrents.LABO_FERME),
                                                                ("555555555", concurrents.ANNONCE_BODACC)}


def test_validite(monde):
    r = concurrents.calculer(monde, departements=["21"], le=date(2027, 3, 20))       # 90 jours plus tard
    assert r.alertes == []


def test_export_et_livraison(monde, tmp_path, monkeypatch):
    import prospection
    from prospection import obligations, tracabilite

    monkeypatch.setattr(prospection, "DATA_DIR", tmp_path)
    cfg = concurrents.ConfigConcurrents(commune="14258", rayon_km=40, du=date(2026, 12, 1), au=LE,
                                        exclure_siren="777777777", client="Labo Client", commande="C-1")
    monkeypatch.setattr(obligations, "url_page", lambda: "https://exemple.org/bon-usage")
    path, eid = concurrents.livrer(cfg, monde, le=LE, path=tmp_path / "c.xlsx")
    wb = load_workbook(path)
    assert wb.sheetnames == ["Lisez-moi", "Alertes", "Indices par commune", "Guide"]
    lignes = list(wb["Alertes"].iter_rows(values_only=True))
    assert lignes[0][0] == "Alerte" and len(lignes) == 4
    textes = conformite.textes_xlsx(path)
    assert conformite.problemes(textes) == [] and not any("DUPONT" in t or "Procédures" in t for t in textes)
    envois = monde.execute("SELECT export, destinataire, nb_lignes FROM envoi").fetchall()
    assert [tuple(e) for e in envois] == [("concurrents", "Labo Client", 3)]
    ids = {r[0] for r in monde.execute("SELECT id_structure FROM envoi_ligne WHERE envoi_id = ?", (eid,))}
    assert ids == {"labo:111111111", "labo:222222222"}
    assert tracabilite.EXPORTS


def test_livraison_sans_client(monde):
    with pytest.raises(ValueError, match="destinataire"):
        concurrents.livrer(concurrents.ConfigConcurrents(departement=["21"]), monde)

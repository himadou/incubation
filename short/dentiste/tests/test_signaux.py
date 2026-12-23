"""R4.1 à R4.4 : signaux de structures et indices par commune (lignes de mouvements fictives)."""

from datetime import date

import pytest

from prospection import conformite, signaux

from test_conformite import ref_geo  # noqa: F401  (fixture)

LE = date(2026, 12, 21)


def M(n, sous_type, type_structure="société d'exercice", fiabilite="sur", jour="2026-12-01", commune="14258", **k):
    return {"id_mouvement": f"m{n}", "id_structure": f"R{n:014d}", "jour": date.fromisoformat(jour),
            "sous_type": sous_type, "fiabilite": fiabilite, "sirene_avis": None, "opposition": False,
            "type_structure": type_structure, "raison_sociale": f"SELARL STRUCTURE {n}", "enseigne": None,
            "adresse": f"{n} rue de la Gare", "complement_adresse": None, "code_postal": "14700", "commune": "Falaise",
            "code_commune": commune, "departement": "14", "distance_km": 3, "telephone": "02 31 00 00 01",
            "telephone_source": "RPPS", "telephone_info": None, "siret": None,
            "detail": "Dr JEAN FICTIF (RPPS 10000000001) s'installe", "praticien": "JEAN FICTIF", **k}


def test_signaux_livrables_et_libelles():
    rows = [M(1, "reprise", sirene_avis="cree"), M(2, "nouvelle_adresse", "centre de santé", "probable"),
            M(3, "demenage"), M(4, "deuxieme_site"), M(5, "nouveau_praticien"),
            M(6, "adresse_occupee", "cabinet de groupe"),                      # rattaché (livrable)
            M(7, "avec_successeur"), M(8, "contact"), M(9, "arrivee"), M(10, "administratif"),
            M(11, "reprise", fiabilite="a_verifier"), M(12, "reprise", jour="2025-01-01"),
            M(13, "reprise", siret="12345678900011"), M(14, "nouvelle_adresse", telephone="06 12 34 56 78")]
    infos = {f"R{n:014d}": {"nb_praticiens": nb} for n, nb in ((5, 5), (1, 2))}
    r = signaux.construire(rows, natures={"R00000000000006": "livrable"}, structures=infos,
                           diffusion={"12345678900011": "opposition à la diffusion commerciale (Sirene)"}, le=LE)
    par = {s["id_structure"][-2:].lstrip("0"): s for s in r.signaux}
    assert set(par) == {"1", "2", "3", "4", "5", "6", "14"}
    assert par["1"]["signal"] == signaux.NOUVEAU_TITULAIRE and par["1"]["fiabilite"] == signaux.CONFIRME_SIRENE
    assert par["1"]["nb_praticiens"] == "2 à 3"
    assert par["1"]["a_contacter_avant"] == "2027-01-30" and par["1"]["valable_jusqu_au"] == "2027-05-30"
    assert par["2"]["signal"] == signaux.CENTRE_OUVERT and par["2"]["fiabilite"] == signaux.A_CONFIRMER
    assert par["3"]["signal"] == signaux.NOUVELLE_ADRESSE and par["3"]["fiabilite"] == signaux.LU_AU_REGISTRE
    assert par["4"]["signal"] == signaux.NOUVEAU_SITE
    assert par["5"]["signal"] == "La structure compte désormais 4 à 9 praticiens"
    assert par["6"]["signal"] == signaux.NOUVELLE_STRUCTURE
    assert par["14"]["telephone"] is None                                      # mobile jamais livré
    assert r.ecartes["à vérifier (jamais livré)"] == 1 and r.ecartes["durée de conservation dépassée"] == 1
    assert r.ecartes["diffusion Sirene partielle ou opposition commerciale"] == 1
    assert r.ecartes["aucun signal pour ce type d'événement"] == 4
    # R4.2 : libellé neutre, rien de « detail » ni d'un nom de praticien ; vocabulaire autorisé
    textes = [str(v) for s in r.signaux for v in s.values() if v]
    assert conformite.problemes(textes, colonnes=r.signaux[0].keys(), noms=["FICTIF", "10000000001"]) == []
    assert par["1"]["evenement"] == ("Nouveau titulaire dans la structure : SELARL STRUCTURE 1, 1 rue de la Gare, "
                                     "14700 Falaise (registre du 01/12/2026)")


def test_un_signal_par_structure_et_jour():
    a, b = M(1, "deuxieme_site"), M(1, "deuxieme_site")
    b["id_mouvement"] = "autre praticien"
    r = signaux.construire([a, b], natures={}, structures={}, le=LE)
    assert len(r.signaux) == 1 and r.ecartes["même signal pour un autre praticien de la structure"] == 1


def test_indices_par_commune(ref_geo):  # noqa: F811
    rows = ([M(k, "nouvelle_adresse", "cabinet individuel", "probable") for k in range(1, 4)]          # Falaise : 3
            + [M(10, "reprise", "cabinet de groupe", commune="14001"),                                   # sans rattachement
               M(11, "demenage", "cabinet individuel", commune="14002")]                                 # EPCI E1 : 2
            + [M(20, "deuxieme_site", "cabinet individuel", commune="14003", jour="2026-11-10")]          # mois précédent
            + [M(30, "nouveau_praticien", "cabinet individuel"), M(31, "contact", "cabinet individuel"),
               M(32, "reprise", "cabinet individuel", "a_verifier")])
    r = signaux.construire(rows, natures={}, structures={}, le=LE)
    assert r.signaux == []
    dec = [(c.niveau, c.nom, c.libelle) for c in r.indices["2026-12"]]
    assert ("commune", "Falaise", "3") in dec
    assert sorted(r.indices) == ["2026-11", "2026-12"]
    assert [c.libelle for c in r.indices["2026-11"]] == ["moins de 3"]
    assert sum(c.nombre or 0 for c in r.indices["2026-12"]) <= 5
    assert r.ecartes["équipe d'une structure en indice"] == 1


@pytest.mark.parametrize("n, attendu", [(None, None), (1, "1"), (2, "2 à 3"), (3, "2 à 3"), (4, "4 à 9"), (9, "4 à 9"),
                                        (10, "10 et plus"), (42, "10 et plus")])
def test_ordre_de_grandeur(n, attendu):
    assert signaux.ordre_de_grandeur(n) == attendu


def test_fiabilite_livree():
    assert signaux.fiabilite("a_verifier", "cree") is None
    assert signaux.fiabilite("sur", "cree") == signaux.CONFIRME_SIRENE
    assert signaux.fiabilite("sur", None) == signaux.LU_AU_REGISTRE
    assert signaux.fiabilite("probable", None) == signaux.A_CONFIRMER
    assert not any(conformite.mots_bannis(f) for f in signaux.FIABILITES)


# --- R4.5 : export client des signaux ---------------------------------------------------------------------------------

def _resultat(ref):
    rows = [M(1, "reprise", sirene_avis="cree"), M(2, "nouvelle_adresse", "centre de santé", "probable"),
            *[M(k, "nouvelle_adresse", "cabinet individuel", "probable") for k in range(10, 13)]]
    return signaux.construire(rows, natures={}, structures={"R00000000000001": {"nb_praticiens": 3, "siret": "1" * 14}},
                              le=LE)


def test_export_terrain_et_complet(tmp_path, ref_geo):  # noqa: F811
    from openpyxl import load_workbook

    from prospection import export_signaux as es

    r = _resultat(ref_geo)
    p = es.exporter(es.ConfigSignaux(), path=tmp_path / "t.xlsx", le=LE, resultat=r)
    wb = load_workbook(p)
    assert wb.sheetnames == ["Lisez-moi", "Signaux", "Indices par commune", "Guide"]
    ws = wb["Signaux"]
    entetes = [c.value for c in ws[1]]
    assert entetes == [es.PAR_CODE[c].libelle for c in es.PROFILS["Terrain"]
                       if not es.PAR_CODE[c].zone and c not in conformite.AUTORISEES_D18]   # D18 : sans page, pas de noms
    assert "SIRET" not in entetes and ws.max_row == 3
    i = entetes.index("Résultat")
    assert ws.data_validations.dataValidation and ws.cell(2, i + 1).value is None
    assert ws.column_dimensions[ws.cell(1, len(entetes)).column_letter].hidden      # id_signal masqué
    indices = list(wb["Indices par commune"].iter_rows(values_only=True))
    assert ("2026-12", "commune", "Falaise", 3) in indices
    lisez = dict(wb["Lisez-moi"].iter_rows(values_only=True))
    assert "Opposition" in lisez and "72 heures" in lisez["Opposition"] and "Licence Ouverte" in lisez["Sources"]

    c = es.exporter(es.ConfigSignaux(profil="Complet", client="Labo X", commande="C-1"), path=tmp_path / "c.xlsx",
                    le=LE, resultat=r)
    wb = load_workbook(c)
    entetes = [x.value for x in wb["Signaux"][1]]
    assert "SIRET" in entetes and "Événement détaillé" in entetes and entetes[-1] == "id_signal"
    assert wb.properties.description == "Licence : Labo X, commande C-1"
    textes = conformite.textes_xlsx(c)
    assert conformite.problemes(textes, colonnes=es.ConfigSignaux(profil="Complet").codes(), noms=["FICTIF", "10000000001"]) == []


def test_colonnes_choisies_gardent_les_obligatoires():
    from prospection import export_signaux as es

    cfg = es.ConfigSignaux(colonnes=["telephone"])
    assert set(cfg.codes()) == {"telephone", *es.OBLIGATOIRES}
    with pytest.raises(ValueError, match="inconnue"):
        es.ConfigSignaux(colonnes=["rpps"])
    assert not conformite.colonnes_interdites(c for c in es.PAR_CODE if c not in conformite.AUTORISEES_D18)                          # aucune colonne interdite au tableau


def test_export_refuse_si_le_controle_echoue(tmp_path, ref_geo):  # noqa: F811
    from prospection import export_signaux as es

    r = _resultat(ref_geo)
    r.signaux[0]["que_faire"] = "Le titulaire n'exerce plus"                        # vocabulaire banni
    with pytest.raises(conformite.LivraisonRefusee):
        es.exporter(es.ConfigSignaux(), path=tmp_path / "x.xlsx", le=LE, resultat=r)
    assert not (tmp_path / "x.xlsx").exists()


def test_historique_interne_jamais_pour_un_client(monkeypatch):
    from prospection import export_mouvements as em

    assert em.integre("Interne", "interne").nom == "Interne" and em.integre("Interne", "client") is None
    assert "rpps" in {c.code for c in em.interne().detail}
    with pytest.raises(conformite.LivraisonRefusee, match="client"):
        em.exporter(em.ConfigExport(version="interne", profil="Interne"), client="Labo X")
    monkeypatch.setenv("PROSPECTION_MODE", "production")
    with pytest.raises(conformite.LivraisonRefusee, match="production"):
        em.exporter(em.ConfigExport(version="interne"))


def test_profil_enregistre_perd_ses_colonnes_interdites(tmp_path):
    from prospection import profil_fichier, profils, store

    con = store.connect(tmp_path / "app.sqlite")
    with pytest.raises(ValueError, match="inconnue"):                # un nouveau profil ne peut plus la citer
        profil_fichier.ProfilFichier(nom="X", cabinets=[profil_fichier.ColonneProfil(code="praticien_concerne")])
    # profil enregistré avant la v5.3 (écrit directement en base)
    p = profil_fichier.ProfilFichier(nom="Ancien", cabinets=[profil_fichier.ColonneProfil(code=c) for c in
                                                             ("id_structure", "telephone")])
    profils.enregistrer(con, p, export="fichier")
    con.execute("UPDATE profil_export SET definition = json_insert(definition, '$.cabinets[#]', "
                "json('{\"code\": \"praticien_concerne\"}'))")
    relu = profils.trouver(con, "Ancien", export="fichier")
    assert [c.code for c in relu.cabinets] == ["id_structure", "telephone"]
    assert "praticien_concerne" in relu.avertissements[0]


# --- R6.3 : flux Sirene et liens de succession ----------------------------------------------------------------------

def S(siret, cree="2026-12-05", cj="5485", siege=True, ul_cree=None, etat="A", diff="O", cp="14700", code="14258"):
    return {"siret": siret, "dateCreationEtablissement": cree, "etablissementSiege": siege,
            "statutDiffusionEtablissement": diff,
            "adresseEtablissement": {"numeroVoieEtablissement": "3", "typeVoieEtablissement": "RUE",
                                     "libelleVoieEtablissement": "DE LA GARE", "codePostalEtablissement": cp,
                                     "libelleCommuneEtablissement": "FALAISE", "codeCommuneEtablissement": code},
            "periodesEtablissement": [{"dateFin": None, "etatAdministratifEtablissement": etat}],
            "uniteLegale": {"categorieJuridiqueUniteLegale": cj, "denominationUniteLegale": f"SOCIETE {siret[:3]}",
                            "dateCreationUniteLegale": ul_cree or cree, "statutDiffusionUniteLegale": "O"}}


def test_signaux_du_flux_sirene():
    etabs = [S("11111111100011"),                                    # nouvelle société
             S("22222222200022", siege=False, ul_cree="2015-01-01"),   # nouvel établissement d'une société existante
             S("33333333300033", cj="9220"),                           # association : centre de santé
             S("44444444400044", cj="1000"),                           # entrepreneur individuel : rien
             S("55555555500055", etat="F"), S("66666666600066", diff="P"),
             S("77777777700077"), S("88888888800088"),                 # opposition, déjà connu du RPPS
             S("99999999900099", cree="2027-01-04"),                   # création annoncée à venir
             S("12121212100012", cree="2026-01-10")]                   # hors période
    out, ec = signaux.depuis_sirene(etabs, le=LE, du=date(2026, 12, 1), au=LE, deja={"88888888800088"},
                                    opposes={"777777777"})
    par = {s["siret"]: s for s in out}
    assert par["11111111100011"]["signal"] == signaux.SOCIETE_CREEE
    assert par["22222222200022"]["signal"] == signaux.NOUVEAU_SITE
    assert par["33333333300033"]["signal"] == signaux.CENTRE_OUVERT
    assert set(par) == {"11111111100011", "22222222200022", "33333333300033"}
    s = par["11111111100011"]
    assert s["fiabilite"] == signaux.A_CONFIRMER and s["telephone"] is None and s["source"] == signaux.SOURCE_SIRENE
    assert s["adresse"] == "3 RUE DE LA GARE" and s["departement"] == "14" and s["id_structure"] == ""
    assert s["evenement"].endswith("(Sirene, établissement créé le 05/12/2026)")
    assert s["a_contacter_avant"] == "2027-01-04"            # nouvelle structure : 30 jours
    assert ec["Sirene : entrepreneur individuel (compté par le RPPS)"] == 1 and ec["Sirene : opposition"] == 1
    assert ec["Sirene : déjà connu du registre RPPS"] == 1 and ec["Sirene : établissement fermé"] == 1
    assert ec["Sirene : diffusion partielle ou opposition commerciale"] == 1
    assert conformite.problemes([v for x in out for v in x.values() if isinstance(v, str)]) == []


def test_lien_de_succession_confirme_un_demenagement():
    assert signaux.lien_confirme(["2026-06-01"], "2026-12-01")
    assert signaux.lien_confirme(["2026-12-20"], "2026-12-01")              # l'Insee peut suivre de peu
    assert not signaux.lien_confirme(["2025-06-01"], "2026-12-01")          # trop ancien
    assert not signaux.lien_confirme(["2027-02-01"], "2026-12-01")
    rows = [M(1, "demenage", fiabilite="probable", siret="11122233300011"),
            M(2, "demenage", fiabilite="a_verifier", siret="11122233300022"),
            M(3, "demenage", fiabilite="probable", siret="11122233300033")]
    liens = {"11122233300011": ["2026-09-01"], "11122233300022": ["2026-09-01"]}
    r = signaux.construire(rows, natures={}, structures={}, le=LE, liens=liens)
    par = {s["siret"]: s["fiabilite"] for s in r.signaux}
    assert par == {"11122233300011": signaux.CONFIRME_SIRENE, "11122233300033": signaux.A_CONFIRMER}  # « à vérifier » : jamais


def test_signaux_sirene_dans_la_zone(monkeypatch):
    from test_mouvements import REF

    from prospection import mouvements

    monkeypatch.setattr(mouvements.geo, "communes", lambda: REF)
    monkeypatch.setattr(mouvements.ameli, "snapshots", lambda: [])
    mouvements._communes_version.cache_clear()
    out, _ = signaux.depuis_sirene([S("11111111100011"), S("22222222200022", cp="21000", code="21231")], le=LE)
    monkeypatch.setattr(mouvements, "communes", lambda: _Com(REF))
    z = signaux.dans_zone(out, zone=mouvements.Zone("61006", 40))
    assert [s["siret"] for s in z] == ["11111111100011"] and z[0]["distance_km"] is not None
    assert [s["siret"] for s in signaux.dans_zone(out, departements=["21"])] == ["22222222200022"]


class _Com:
    def __init__(self, ref):
        self.ref = ref

    def point(self, code, cp):
        v = self.ref.get(code)
        return (v["lat"], v["lon"], "commune") if v else None


def test_telephone_des_signaux_sirene_a_la_meme_adresse():
    """Option B : un seul fixe Ameli au même numéro de voie et code postal ; jamais un mobile ni un numéro opposé."""
    from prospection import telephone_adresse as ta

    idx = ta.construire_index([
        ("3 RUE DE LA GARE", "14700", "02 31 90 00 01"),            # un seul fixe : livré
        ("3 R DE LA GARE", "14700", "0231900001"),                 # même numéro écrit autrement
        ("5 RUE DE LA GARE", "14700", "02 31 90 00 05"),            # autre numéro de voie
        ("8 AVENUE FOCH", "14700", "02 31 90 00 08"), ("8 AV FOCH", "14700", "02 31 90 00 09"),   # deux fixes
        ("9 RUE HAUTE", "14700", "06 12 34 56 78"),                 # mobile seul
        ("3 RUE DE LA GARE", "21000", "03 80 00 00 03"),            # autre code postal
    ])
    assert ta.trouver("3 RUE DE LA GARE", "14700", idx) == ("02 31 90 00 01", ta.TROUVE)
    assert ta.trouver("8 AVENUE FOCH", "14700", idx)[0] is None
    assert ta.trouver("9 RUE HAUTE", "14700", idx) == (None, "seulement des numéros mobiles à l'adresse")
    assert ta.trouver("4 RUE DE LA GARE", "14700", idx) == (None, "aucune fiche Ameli à l'adresse")
    assert ta.trouver("RUE DE LA GARE", "14700", idx) == (None, "adresse sans numéro de voie")
    assert ta.trouver("3 RUE DE LA GARE", "14700", idx, {"231900001"}) == (None, "numéro sous opposition")

    out, _ = signaux.depuis_sirene([S("11111111100011"), S("22222222200022", cp="21000", code="21231")], le=LE)
    rpps = {"source": signaux.SOURCE_RPPS, "adresse": "3 RUE DE LA GARE", "code_postal": "14700", "telephone": None}
    motifs = ta.completer(out + [rpps], index=idx)
    par = {s["siret"]: s for s in out}
    assert par["11111111100011"]["telephone"] == "02 31 90 00 01"
    assert par["11111111100011"]["telephone_source"] == ta.SOURCE
    assert par["22222222200022"]["telephone"] == "03 80 00 00 03"
    assert rpps["telephone"] is None                                 # seulement les signaux Sirene
    assert motifs[f"Sirene : téléphone Ameli, {ta.TROUVE} (information)"] == 2
    assert not ta.completer(out, index={})                           # sans fichier Ameli : rien
    assert conformite.problemes([v for x in out for v in x.values() if isinstance(v, str)]) == []


def test_structure_hors_zone_sans_signal():
    """Un mouvement gardé parce que l'ancienne adresse est dans la zone ne donne pas de signal : le signal décrit la
    structure à sa nouvelle adresse, hors du rayon."""
    r = signaux.construire([M(1, "nouvelle_adresse", dans_zone=False), M(2, "nouvelle_adresse", dans_zone=True),
                            M(3, "nouvelle_adresse")], natures={}, structures={}, le=LE)
    assert {s["id_structure"][-1] for s in r.signaux} == {"2", "3"}
    assert r.ecartes["structure hors de la zone (ancienne adresse seulement dans la zone)"] == 1


def test_fichier_de_zone_aligne_sur_le_signal(monkeypatch):
    """Une structure « Établi » au registre brut mais qui a un signal (doute levé par les mouvements) prend
    l'événement du signal, comme « Changements » et l'export des signaux."""
    from prospection import categories, fichier

    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    r = [None] * len(fichier.COLUMNS)
    r[i["id_structure"]], r[i["type_structure"]], r[i["statut"]], r[i["nb_praticiens"]] = \
        "R00000000000003", "société d'exercice", "existant", 1
    r[i["evenement"]], r[i["que_faire"]] = categories.ETABLI.libelle, categories.ETABLI.que_faire
    res = signaux.construire([M(3, "demenage")], natures={}, structures={}, le=LE)
    monkeypatch.setattr(fichier, "signaux_zone", lambda rows, **k: res)
    out, _, ecartes, sig = fichier.livrer(None, [r], natures=signaux.TOUT_LIVRABLE)
    s = sig[0]
    cat, st = categories.SOUS_TYPES["demenage"]
    assert out[0][i["evenement"]] == cat.libelle and out[0][i["sous_type"]] == st.libelle
    assert out[0][i["fiabilite"]] == s["fiabilite"] and out[0][i["id_evenement"]] == s["id_signal"]
    assert out[0][i["valide_jusqu_au"]] == s["valable_jusqu_au"] and out[0][i["que_faire"]] == s["que_faire"]
    assert ecartes["événement repris du signal"] == 1

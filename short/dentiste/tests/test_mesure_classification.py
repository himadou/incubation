import random

from prospection import mesure_classification as mc

# deux communes fictives à ≈ 22 km l'une de l'autre (0,2° de latitude), une troisième à ≈ 111 km
POINTS = {"A": (45.0, 5.0), "B": (45.2, 5.0), "C": (46.0, 5.0)}


def placer(e):
    lat, lon = POINTS.get(e["commune"], (None, None))
    return lat, lon, "commune" if lat is not None else None


def test_volume_par_labo_compte_par_rayon_et_ramene_a_30_jours():
    evs = [{"categorie": "installation", "code_commune": "A", "code_postal": "", "commune": "A"},
           {"categorie": "installation", "code_commune": "B", "code_postal": "", "commune": "B"},
           {"categorie": "installation", "code_commune": "C", "code_postal": "", "commune": "C"},
           {"categorie": "depart", "code_commune": "C", "code_postal": "", "commune": "C"}]
    labs = [{"siren": "1", "etablissements": [{"latitude": 45.0, "longitude": 5.0}]},     # voit A et B
            {"siren": "2", "etablissements": [{"latitude": 46.0, "longitude": 5.0}]}]     # voit C
    vol = mc.volume_par_labo(evs, labs, rayon_km=40, jours=15, placer=placer)
    assert vol["installation"]["evenements"] == 3
    assert vol["installation"]["max"] == 4          # 2 événements en 15 jours -> 4 par mois
    assert vol["installation"]["zero"] == 0
    assert vol["depart"]["zero"] == 1 and vol["depart"]["max"] == 2
    assert vol["reprise"]["evenements"] == 0 and vol["reprise"]["zero"] == 2   # catégorie vide : zéros


def test_echantillon_adresses_garde_les_differentes_au_meme_code_postal():
    paires = ([{"meme_adresse_regle": True, "cp_ancien": "21000", "cp_nouveau": "21000", "i": i} for i in range(50)]
              + [{"meme_adresse_regle": False, "cp_ancien": "21000", "cp_nouveau": "21000", "i": i} for i in range(5)]
              + [{"meme_adresse_regle": False, "cp_ancien": "21000", "cp_nouveau": "69000", "i": i} for i in range(5)])
    ech = mc.echantillon_adresses(paires, random.Random(1))
    assert sum(p["meme_adresse_regle"] for p in ech) == mc.TAILLE_ECHANTILLON
    assert [p for p in ech if not p["meme_adresse_regle"]] == [p for p in ech if not p["meme_adresse_regle"]
                                                               and p["cp_nouveau"] == "21000"]
    assert len(ech) == mc.TAILLE_ECHANTILLON + 5



def test_ecrire_echantillon_xlsx_avec_liste_deroulante(tmp_path):
    from openpyxl import load_workbook
    chemin = mc.ecrire_echantillon(tmp_path / "e.xlsx", ["adresse", "n"], [["17 ROUTE DE LAUZERVILLE, 31650", 3]],
                                   a_remplir={"verdict": mc.VERDICTS_ARRIVEE, "remarque": []})
    wb = load_workbook(chemin)
    assert wb.sheetnames == ["a_verifier"]
    ws = wb["a_verifier"]
    assert [c.value for c in ws[1]] == ["adresse", "n", "verdict", "remarque"]
    assert [c.value for c in ws[2]][:2] == ["17 ROUTE DE LAUZERVILLE, 31650", 3]
    assert [str(r) for dv in ws.data_validations.dataValidation for r in dv.sqref.ranges] == ["C2:C200"]


def test_indice_arrivee_ameli():
    js = ("2026-11-09", "2026-11-30")
    a = {"adresse": "4 rue des Grands Prés", "code_postal": "01170", "est_centre": False, "mode": "L",
         "reste_ailleurs": False}
    assert mc.indice_arrivee(a, [("4 ZA DES GRANDS PRES", "01170")], [], js)["proposition"] == "reorganisation_ans"
    i = mc.indice_arrivee({**a, "reste_ailleurs": True}, [("17 ROUTE X", "31650")],
                          [("17 ROUTE X", "31650"), ("4 GRANDS PRES", "01170")], js)
    assert i["proposition"] == "vraie_arrivee" and "second lieu" in i["indice"]
    assert i["ameli_09_11"] == "17 ROUTE X 31650"
    assert mc.indice_arrivee(a, [("5 RUE DES GRANDS PRES", "01170")], [], js)["proposition"] == ""
    assert mc.indice_arrivee({**a, "est_centre": True, "mode": "S"}, [], [], js)["proposition"] == "salarie_centre"
    assert mc.indice_arrivee({**a, "adresse": "RUE JULIEN HAPIOT", "code_postal": "62160"},
                             [("RUE JULIEN HAPIOT", "62160")], [], js)["proposition"] == "reorganisation_ans"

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

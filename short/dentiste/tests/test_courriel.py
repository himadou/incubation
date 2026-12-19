"""Premier courriel : règles de docs/simulation-labo/personas/amelioration-v4.md (signature fictive)."""

import pytest

from prospection.courriel import premier_courriel

SIGNATURE = "Camille EXEMPLE\nIngénieur\ncamille@example.org"
EXEMPLE = {"prenom": "Sophie", "code_postal": "31000", "date_debut": "2026-11-19", "date_fin": "2026-12-17",
           "rayon_zone": 40, "nb_ouvertures": 2, "nb_reprises": 1, "nb_demenagements": 4, "nb_equipes": 3,
           "nb_departs": 1, "distances_km": [1.2, 2.5, 3.1, 3.8, 4.0, 4.4, 4.9, 12.0, 18.5, 27.3, 36.0],
           "source_adresse": None}
CORPS = """Bonjour Sophie,

Du 19/11 au 17/12, le registre public des dentistes (RPPS) montre 11 changements dans un rayon de 40 km autour de 31000, dont 7 à moins de 5 km de votre labo :

- 2 nouveaux cabinets ouverts
- 1 cabinet repris
- 4 déménagements ou nouveaux lieux d'exercice
- 3 dentistes qui rejoignent une équipe
- 1 départ (retraite, fermeture ou changement de cabinet)

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour le tester.

Si ça vous intéresse, répondez simplement « exemple » : je vous envoie le détail de ces 11 changements (cabinet, type de changement, téléphone quand il existe). C'est gratuit. En échange, j'aimerais votre avis franc, y compris sur le prix. Les labos testeurs auront ensuite 50 % de réduction.

Cordialement,

""" + SIGNATURE + """

J'ai trouvé votre adresse sur {source_adresse}. Pour ne plus recevoir de message, répondez « STOP »."""


def ecrire(**champs):
    r = premier_courriel({**EXEMPLE, **champs}, SIGNATURE)
    return r["objet"], r["corps"]


def test_exemple_exact():
    assert ecrire() == ("7 changements dans les cabinets dentaires à moins de 5 km de votre labo", CORPS)


def test_compteur_a_zero_sans_ligne():
    _, corps = ecrire(nb_reprises=0)
    assert "repris" not in corps and "montre 10 changements" in corps


@pytest.mark.parametrize("champ, ligne", [
    ("nb_ouvertures", "- 1 nouveau cabinet ouvert"), ("nb_reprises", "- 1 cabinet repris"),
    ("nb_demenagements", "- 1 déménagement ou nouveau lieu d'exercice"),
    ("nb_equipes", "- 1 dentiste qui rejoint une équipe"),
    ("nb_departs", "- 1 départ (retraite, fermeture ou changement de cabinet)")])
def test_compteur_a_un_au_singulier(champ, ligne):
    assert ligne in ecrire(**{champ: 1})[1].splitlines()


def test_compteur_inconnu():
    _, corps = ecrire(nb_reprises=None)
    assert "- {nb_reprises} cabinets repris" in corps.splitlines()
    assert "montre {total_zone} changements" in corps and "ces {total_zone} changements" in corps


def test_distances_inconnues():
    objet, corps = ecrire(distances_km=None)
    assert objet == "{total_proche} changements dans les cabinets dentaires à moins de {rayon_proche} km de votre labo"
    assert ", dont {total_proche} à moins de {rayon_proche} km de votre labo :" in corps


@pytest.mark.parametrize("distances, rayon, n", [([1, 5], 5, 2), ([1, 5.1, 10], 10, 3), ([11, 15, 15.1], 15, 2)])
def test_premier_rayon_qui_contient_deux_changements(distances, rayon, n):
    objet, corps = ecrire(distances_km=distances)
    assert objet.startswith(f"{n} changements dans les cabinets dentaires") and f"moins de {rayon} km" in objet and f"dont {n} à moins de {rayon} km" in corps


@pytest.mark.parametrize("distances", [[], [3, 20, 30]])
def test_aucun_rayon_proche(distances):
    objet, corps = ecrire(distances_km=distances)
    assert objet == "11 changements dans les cabinets dentaires autour de 31000 en 4 semaines"
    assert "dont" not in corps and "autour de 31000 :" in corps
    assert ecrire(distances_km=distances, date_fin="2027-01-14")[0].endswith("en 8 semaines")   # la période réelle
    assert ecrire(distances_km=distances, nb_departs=None, code_postal=None)[0].startswith(
        "{total_zone} changements dans les cabinets dentaires autour de {code_postal}")


def test_valeurs_inconnues_gardent_leur_repere():
    assert ecrire(prenom=None)[1].startswith("Bonjour {prenom},")
    r = premier_courriel({}, SIGNATURE)
    for champ in ("date_debut", "date_fin", "code_postal", "total_zone", "nb_ouvertures", "source_adresse"):
        assert f"{{{champ}}}" in r["corps"]
    assert "rayon de 40 km" in r["corps"]


def test_un_seul_changement():
    objet, corps = ecrire(nb_ouvertures=1, nb_reprises=0, nb_demenagements=0, nb_equipes=0, nb_departs=0, distances_km=[3])
    assert objet.startswith("1 changement dans les cabinets dentaires autour") and "montre 1 changement dans" in corps
    assert "le détail de ce changement (" in corps

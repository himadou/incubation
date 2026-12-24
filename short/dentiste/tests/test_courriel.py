"""Premier courriel : règles de docs/simulation-labo/personas/amelioration-v4.md (signature fictive), avec le seuil
v5.3 (R2) : aucun compte de 1 ou 2."""

import pytest

from prospection.courriel import premier_courriel

SIGNATURE = "Camille EXEMPLE\nIngénieur\ncamille@example.org"
EXEMPLE = {"prenom": "Sophie", "commune": "Toulouse", "code_postal": "31000", "date_debut": "2026-11-19", "date_fin": "2026-12-17",
           "rayon_zone": 40, "nb_ouvertures": 3, "nb_reprises": 3, "nb_demenagements": 4, "nb_equipes": 3,
           "nb_departs": 3, "distances_km": [1.2, 2.5, 3.1, 3.8, 4.0, 4.4, 4.9, 12.0, 18.5, 27.3, 36.0],
           "source_adresse": None}
CORPS = """Bonjour Sophie,

Du 19/11 au 17/12, voici ce qui a bougé dans les cabinets dentaires à moins de 40 km de Toulouse (31000), d'après le registre public (RPPS) :

- 3 nouveaux cabinets ouverts
- 3 cabinets repris
- 4 déménagements ou nouveaux lieux d'exercice
- 3 dentistes qui rejoignent une équipe
- 3 départs (retraite, fermeture ou changement de cabinet)

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Voulez-vous voir 5 de ces changements, avec le nom et l'adresse des cabinets ? Répondez simplement « oui » et je vous les envoie.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour me donner leur avis franc, y compris sur le prix.

Cordialement,

""" + SIGNATURE + """

J'ai trouvé votre adresse sur le web. Pour ne plus recevoir de message, répondez « STOP »."""


def ecrire(**champs):
    r = premier_courriel({**EXEMPLE, **champs}, SIGNATURE)
    return r["objet"], r["corps"]


def test_exemple_exact():
    assert ecrire() == ("7 changements dans les cabinets dentaires à moins de 5 km de Toulouse (31000)", CORPS)


def test_pret_a_envoyer_a_tous_les_labos_de_la_zone():
    objet, corps = ecrire(prenom=None)
    assert corps.startswith("Bonjour,\n") and not set("{}[]") & set(objet + corps)
    assert "votre labo" not in objet + corps and "50 %" not in corps and "20 minutes" not in corps


def test_compteur_a_zero_sans_ligne():
    assert "repris" not in ecrire(nb_reprises=0)[1]


@pytest.mark.parametrize("n", [1, 2])
@pytest.mark.parametrize("champ, mots", [
    ("nb_ouvertures", "cabinets ouverts"), ("nb_reprises", "cabinets repris"), ("nb_demenagements", "déménagements"),
    ("nb_equipes", "rejoignent une équipe"), ("nb_departs", "départs (")])
def test_compteur_sous_le_seuil(champ, mots, n):
    """v5.3 : 1 ou 2 ne s'écrit jamais, et l'objet ne donne pas un total qui le laisserait deviner."""
    objet, corps = ecrire(**{champ: n}, distances_km=[])
    assert mots not in corps and corps.count("\n- ") == 4
    assert objet.startswith("4 déménagements" if champ != "nb_demenagements" else "3 nouveaux cabinets")


def test_compteur_inconnu():
    assert "- {nb_reprises} cabinets repris" in ecrire(nb_reprises=None)[1].splitlines()


@pytest.mark.parametrize("distances, rayon, n", [([1, 2, 5], 5, 3), ([1, 5.1, 10], 10, 3),
                                               ([11, 15, 15, 15, 15.1], 15, 4)])
def test_premier_rayon_qui_contient_trois_changements(distances, rayon, n):
    assert ecrire(distances_km=distances)[0] == \
        f"{n} changements dans les cabinets dentaires à moins de {rayon} km de Toulouse (31000)"


@pytest.mark.parametrize("distances", [None, [], [3, 20, 30], [1, 2, 20]])     # 2 proches : sous le seuil
def test_aucun_rayon_proche(distances):
    assert ecrire(distances_km=distances)[0] == \
        "16 changements dans les cabinets dentaires à moins de 40 km de Toulouse (31000)"


def test_valeurs_inconnues_gardent_leur_repere():
    r = premier_courriel({}, SIGNATURE)
    for champ in ("date_debut", "date_fin", "code_postal", "nb_ouvertures"):
        assert f"{{{champ}}}" in r["corps"]
    assert "{total_zone}" in r["objet"] and "moins de 40 km" in r["corps"]


def test_un_seul_changement():
    objet, corps = ecrire(nb_ouvertures=1, nb_reprises=0, nb_demenagements=0, nb_equipes=0, nb_departs=0, distances_km=[3])
    assert objet == "Cabinets dentaires : ce qui a bougé à moins de 40 km de Toulouse (31000)"
    assert "- moins de 3 nouveaux cabinets ouverts" in corps and "« oui »" in corps

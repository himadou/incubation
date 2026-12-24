"""Premier courriel à un labo (modèle et règles de l'auteur, ``docs/simulation-labo/personas/amelioration-v4.md``).

``premier_courriel`` est une fonction pure : des comptes et des distances, jamais de nom, de ville ni de date
d'événement. Une valeur inconnue garde son repère (« {prenom} »), à remplir à la main avant l'envoi.

Écart avec le modèle (auteur, 18/12/2026) : l'objet dit « N changements dans les cabinets dentaires » et non « N cabinets
dentaires ont bougé », car on compte une ligne par praticien (Argentan : 5 lignes, un seul cabinet).

Écart v5.3 (R0.2, 21/12/2026) : le modèle proposait de répondre « exemple » pour recevoir le détail des changements
(cabinet, téléphone). Ce détail nomme des praticiens et ne sort plus de l'outil : le labo répond « oui » pour un échange
de 20 minutes.

Écart du 24/12/2026 (auteur, ``plans/plan-prospection-labos.md``) : le message est prêt à envoyer à tous les labos d'une
zone. Il situe les changements autour de la commune de la zone et non « de votre labo » (le même texte sert à plusieurs
labos), « Bonjour, » sans prénom, adresse trouvée « sur le web » ; « oui » fait envoyer 5 changements
(``message_test.py``) au lieu de fixer un appel ; les 50 % de réduction ne sont plus annoncés ici.

Seuil v5.3 (R2) : un compte de 1 ou 2 (``agregats.SEUIL``) n'a pas de ligne (sauf si aucune autre ne peut s'écrire :
« moins de 3 »), et aucun total n'en laisse deviner un ; « à moins de N km » demande au moins 3 changements
(``MIN_PROCHE``)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import date

from . import agregats, geo

RAYON_ZONE = 40
SOURCE_ADRESSE = "le web"
RAYONS_PROCHES = (5, 10, 15)    # le premier qui contient au moins ``MIN_PROCHE`` changements
MIN_PROCHE = agregats.SEUIL
COMPTEURS = (                   # champ, singulier, pluriel ; dans l'ordre de la liste
    ("nb_ouvertures", "nouveau cabinet ouvert", "nouveaux cabinets ouverts"),
    ("nb_reprises", "cabinet repris", "cabinets repris"),
    ("nb_demenagements", "déménagement ou nouveau lieu d'exercice", "déménagements ou nouveaux lieux d'exercice"),
    ("nb_equipes", "dentiste qui rejoint une équipe", "dentistes qui rejoignent une équipe"),
    ("nb_departs", "départ (retraite, fermeture ou changement de cabinet)",
     "départs (retraite, fermeture ou changement de cabinet)"))


def _jour(x: date | str | None) -> date | None:
    return date.fromisoformat(x[:10]) if isinstance(x, str) and x else x or None


def _ou_repere(champ: str, valeur) -> str:
    return f"{{{champ}}}" if valeur is None or valeur == "" else str(valeur)


def _proches(distances: Iterable[float] | None, rayon_zone: float) -> tuple[int, int] | None:
    """(rayon, nombre de changements) ; None si aucun rayon n'en contient assez."""
    distances = list(distances or ())
    for rayon in RAYONS_PROCHES:
        if rayon <= rayon_zone and (n := sum(d <= rayon for d in distances)) >= MIN_PROCHE:
            return rayon, n
    return None


def _nombre(n: int | None) -> int | str | None:
    """Le compte, ou « moins de 3 » sous le seuil ; None reste None (repère à remplir)."""
    return None if n is None else agregats.compte_publiable(n)


def _changements(n: int | str | None, repere: str) -> str:
    return f"{_ou_repere(repere, n)} changements dans les cabinets dentaires"


def ou_zone(donnees: dict) -> str:
    """« de Cagnes-sur-Mer (06800) » ; à défaut de commune, le code postal ou son repère."""
    cp, commune = donnees.get("code_postal"), donnees.get("commune")
    if commune:
        return geo.de_lieu(commune) + (f" ({cp})" if cp else "")
    return f"de {_ou_repere('code_postal', cp)}"


def lignes_publiables(donnees: dict) -> list[str]:
    """« 8 nouveaux cabinets ouverts »… : les comptes d'au moins 3, un compte inconnu gardant son repère ; à défaut,
    les petits comptes en « moins de 3 »."""
    comptes = [(champ, donnees.get(champ), plusieurs) for champ, _un, plusieurs in COMPTEURS]
    out = [f"{_ou_repere(champ, n)} {plusieurs}" for champ, n, plusieurs in comptes
           if n is None or agregats.publiable(n) and n]
    return out or [f"{_nombre(n)} {plusieurs}" for _, n, plusieurs in comptes if n]


def objet(donnees: dict) -> str:
    """Le plus parlant qu'on puisse écrire : changements proches, sinon total de la zone, sinon la plus forte ligne."""
    d = donnees.get
    rayon_zone = RAYON_ZONE if d("rayon_zone") is None else d("rayon_zone")
    ou = ou_zone(donnees)
    if proches := _proches(d("distances_km"), rayon_zone):
        return f"{_changements(proches[1], '')} à moins de {proches[0]} km {ou}"
    nombres = [d(champ) for champ, _, _ in COMPTEURS]
    if None in nombres:
        return f"{_changements(None, 'total_zone')} à moins de {rayon_zone:g} km {ou}"
    if all(agregats.publiable(n) for n in nombres):
        return f"{_changements(sum(nombres), '')} à moins de {rayon_zone:g} km {ou}"
    forts = [(n, plusieurs) for n, (_, _un, plusieurs) in zip(nombres, COMPTEURS) if n and agregats.publiable(n)]
    if forts:
        n, plusieurs = max(forts, key=lambda x: x[0])
        return f"{n} {re.sub(r' [(].*[)]$', '', plusieurs)} à moins de {rayon_zone:g} km {ou}"
    return f"Cabinets dentaires : ce qui a bougé à moins de {rayon_zone:g} km {ou}"


def resume_zone(donnees: dict) -> str:
    """Le cœur du premier contact, commun au courriel et à LinkedIn : les chiffres, puis l'offre de voir 5 changements."""
    d = donnees.get
    du, au = _jour(d("date_debut")), _jour(d("date_fin"))
    rayon_zone = RAYON_ZONE if d("rayon_zone") is None else d("rayon_zone")
    liste = "\n".join(f"- {x}" for x in lignes_publiables(donnees))
    return f"""Du {_ou_repere("date_debut", du and f"{du:%d/%m}")} au {_ou_repere("date_fin", au and f"{au:%d/%m}")}, voici ce qui a bougé dans les cabinets dentaires à moins de {rayon_zone:g} km {ou_zone(donnees)}, d'après le registre public (RPPS) :

{liste}

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Voulez-vous voir 5 de ces changements, avec le nom et l'adresse des cabinets ? Répondez simplement « oui » et je vous les envoie.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour me donner leur avis franc, y compris sur le prix."""


def bonjour(prenom: str | None) -> str:
    return f"Bonjour {prenom}," if prenom else "Bonjour,"


def pied(source_adresse: str | None = None) -> str:
    return (f"J'ai trouvé votre adresse sur {source_adresse or SOURCE_ADRESSE}. Pour ne plus recevoir de message, "
            "répondez « STOP ».")


def premier_courriel(donnees: dict, signature: str) -> dict[str, str]:
    """{objet, corps} en texte brut. Champs de ``donnees``, tous facultatifs : prenom, commune, code_postal, date_debut,
    date_fin, rayon_zone, les cinq compteurs de ``COMPTEURS``, distances_km, source_adresse."""
    corps = (f"{bonjour(donnees.get('prenom'))}\n\n{resume_zone(donnees)}\n\nCordialement,\n\n{signature.strip()}\n\n"
             f"{pied(donnees.get('source_adresse'))}")
    return {"objet": objet(donnees), "corps": corps}

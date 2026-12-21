"""Premier courriel à un labo (modèle et règles de l'auteur, ``docs/simulation-labo/personas/amelioration-v4.md``).

``premier_courriel`` est une fonction pure : des comptes et des distances, jamais de nom, de ville ni de date
d'événement. Une valeur inconnue garde son repère (« {prenom} »), à remplir à la main avant l'envoi.

Écart avec le modèle (auteur, 18/12/2026) : l'objet dit « N changements dans les cabinets dentaires » et non « N cabinets
dentaires ont bougé », car on compte une ligne par praticien (Argentan : 5 lignes, un seul cabinet).

Écart v5.3 (R0.2, 21/12/2026) : le modèle proposait de répondre « exemple » pour recevoir le détail des changements
(cabinet, téléphone). Ce détail nomme des praticiens et ne sort plus de l'outil : le labo répond « oui » pour un échange
de 20 minutes.

Seuil v5.3 (R2, 21/12/2026) : un compte de 1 ou 2 s'écrit « moins de 3 » (``agregats.SEUIL``) ; le total ne s'écrit en
chiffres que si chaque compte de la liste est publiable, sinon « plusieurs » (« moins de 3 » s'il est lui-même
sous le seuil) (pas de soustraction possible) ; « à moins
de N km » demande au moins 3 changements (``MIN_PROCHE``)."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date

from . import agregats

RAYON_ZONE = 40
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
    return f"{_ou_repere(repere, n)} changement{'' if n == 1 else 's'} dans les cabinets dentaires"


def _duree(du: date | None, au: date | None) -> str:
    """« 4 semaines » : calculé sur la période, pour rester vrai quand elle s'allonge."""
    if not du or not au:
        return "{nb_semaines} semaines"
    n = max(1, round((au - du).days / 7))
    return f"{n} semaine{'s' if n > 1 else ''}"


def premier_courriel(donnees: dict, signature: str) -> dict[str, str]:
    """{objet, corps} en texte brut. Champs de ``donnees``, tous facultatifs : prenom, code_postal, date_debut,
    date_fin, rayon_zone, les cinq compteurs de ``COMPTEURS``, distances_km, source_adresse."""
    d = donnees.get
    du, au = _jour(d("date_debut")), _jour(d("date_fin"))
    rayon_zone = RAYON_ZONE if d("rayon_zone") is None else d("rayon_zone")
    cp = _ou_repere("code_postal", d("code_postal"))
    nombres = [d(champ) for champ, _, _ in COMPTEURS]
    total = None if None in nombres else sum(nombres)
    if total is not None and not agregats.publiable(total):
        total = agregats.MOINS.format(seuil=agregats.SEUIL)
    elif total is not None and not all(agregats.publiable(n) for n in nombres):
        total = "plusieurs"
    total_zone = _ou_repere("total_zone", total)

    if d("distances_km") is None:
        rayon_proche, total_proche = "{rayon_proche}", None
    elif proches := _proches(d("distances_km"), rayon_zone):
        rayon_proche, total_proche = str(proches[0]), proches[1]
    else:
        rayon_proche = total_proche = None
    if rayon_proche:
        objet = f"{_changements(total_proche, 'total_proche')} à moins de {rayon_proche} km de votre labo"
        dont = f", dont {_ou_repere('total_proche', total_proche)} à moins de {rayon_proche} km de votre labo"
    else:
        objet, dont = f"{_changements(total, 'total_zone')} autour de {cp} en {_duree(du, au)}", ""

    liste = "\n".join(f"- {_ou_repere(champ, _nombre(n))} {plusieurs}"  # 1 n'est jamais publié
                      for (champ, _un, plusieurs), n in zip(COMPTEURS, nombres) if n != 0)
    corps = f"""Bonjour {_ou_repere("prenom", d("prenom"))},

Du {_ou_repere("date_debut", du and f"{du:%d/%m}")} au {_ou_repere("date_fin", au and f"{au:%d/%m}")}, le registre public des dentistes (RPPS) montre {total_zone} changement{"" if total == 1 else "s"} dans un rayon de {rayon_zone:g} km autour de {cp}{dont} :

{liste}

C'est souvent à ces moments-là qu'un dentiste choisit ou change de labo.

Je prépare un service qui repère ces changements chaque mois pour les labos de prothèse. Avant de le lancer, je cherche 3 labos dans votre zone pour le tester.

Si ça vous intéresse, répondez simplement « oui » : je vous appelle 20 minutes, au moment qui vous arrange, pour vous présenter le service. En échange, j'aimerais votre avis franc, y compris sur le prix. Les labos testeurs auront ensuite 50 % de réduction.

Cordialement,

{signature.strip()}

J'ai trouvé votre adresse sur {_ou_repere("source_adresse", d("source_adresse"))}. Pour ne plus recevoir de message, répondez « STOP »."""
    return {"objet": objet, "corps": corps}

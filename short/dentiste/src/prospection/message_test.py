"""Message de test d'une zone (24/12/2026, ``plans/plan-prospection-labos.md``, section 4) : 5 vrais changements à juger,
envoyés au labo qui a répondu « oui » au résumé de zone, avec le classeur des signaux (profil Terrain) en pièce jointe.

Les lignes viennent de ``signaux.lister``, comme le classeur : mêmes règles de livraison (jamais « à vérifier », ni
opposition, ni mobile), et chaque ligne du message est dans le fichier joint. Le message cite la structure, jamais le champ
``praticiens``, ni la fiabilité (elle influencerait la réponse) : celle-ci est rendue à part, pour l'auteur.

Choix : les plus sûrs d'abord (confirmé par Sirene, lu au registre, à confirmer), puis les plus proches ; ``MAX_PAR_TYPE``
du même type au plus. Présentation : le signal et sa définition en quelques mots, puis les cabinets concernés ; les groupes
suivent l'ordre du plus sûr. Rien n'est envoyé par l'outil."""

from __future__ import annotations

import re
from datetime import date

from . import conformite, courriel, geo, presentation, signaux

NB_LIGNES = 5
MIN_LIGNES = 3              # en dessous, pas de message : élargir le rayon ou changer de zone (hypothèse)
MAX_PAR_TYPE = 3
NB_RAPPELS = 2              # chiffres du résumé rappelés en tête

# libellé du signal -> (titre, rappel en quelques mots)
RAPPELS = {
    signaux.NOUVELLE_STRUCTURE: ("NOUVEAU CABINET", "un cabinet vient d'apparaître à cette adresse"),
    signaux.SOCIETE_CREEE: ("NOUVELLE SOCIÉTÉ", "des dentistes viennent de créer une société"),
    signaux.CENTRE_OUVERT: ("NOUVEAU CENTRE DENTAIRE", "un centre de santé dentaire vient d'ouvrir"),
    signaux.NOUVEAU_TITULAIRE: ("NOUVEAU TITULAIRE", "un dentiste reprend le cabinet ou en devient titulaire"),
    signaux.NOUVELLE_ADRESSE: ("DÉMÉNAGEMENT", "le cabinet s'est installé à une nouvelle adresse"),
    signaux.NOUVEAU_SITE: ("DEUXIÈME ADRESSE", "un cabinet ouvre un lieu de plus"),
    signaux.AGRANDIE: ("ÉQUIPE QUI S'AGRANDIT", "un dentiste de plus rejoint le cabinet"),
}


def _type(s: dict) -> str:
    return s["signal"] if s["signal"] in RAPPELS else signaux.AGRANDIE      # « … désormais 2 à 3 praticiens »


def choisir(lignes: list[dict]) -> list[dict]:
    """Les ``NB_LIGNES`` signaux à juger, du plus sûr au moins sûr ; un cabinet (ou une adresse) n'y est qu'une fois."""
    rang = {f: k for k, f in enumerate(signaux.FIABILITES)}
    out, vus, par_type = [], set(), {}
    for s in sorted(lignes, key=lambda s: (rang[s["fiabilite"]], s["distance_km"] is None, s["distance_km"] or 0,
                                           s["id_signal"])):
        if not s.get("adresse") or not s.get("commune"):
            continue
        cles = {("adresse", s["adresse"].upper(), s.get("code_postal"))}
        if s.get("id_structure"):
            cles.add(("structure", s["id_structure"]))
        t = _type(s)
        if cles & vus or par_type.get(t, 0) >= MAX_PAR_TYPE:
            continue
        vus |= cles
        par_type[t] = par_type.get(t, 0) + 1
        out.append(s)
        if len(out) == NB_LIGNES:
            break
    return out


PETITS_MOTS = {"de", "du", "des", "la", "le", "les", "et", "a", "au", "aux", "sur", "sous", "en"}


def _lisible(texte: str) -> str:
    """« 4 PLACE DE LA REPUBLIQUE » → « 4 Place de la Republique » ; un texte déjà en minuscules reste tel quel."""
    if texte != texte.upper():
        return texte
    mots = re.split(r"([ '-])", texte.lower())
    return "".join(m if (m in PETITS_MOTS and k) or m in ("d", "l") else m[:1].upper() + m[1:]
                   for k, m in enumerate(mots))


def _commune(s: dict) -> str:
    return presentation._commune(geo.communes().get(s.get("code_commune") or "", {}).get("nom") or _lisible(s["commune"]))


def _cabinet(s: dict) -> str:
    nom = s.get("structure") or (s.get("type_structure") or "cabinet").capitalize()
    km = f" ({s['distance_km']:.0f} km)" if (s.get("distance_km") or 0) >= 0.5 else ""
    return f"{nom}, {_lisible(s['adresse'])} à {_commune(s)}{km}"


def _groupes(choisis: list[dict]) -> list[tuple[str, list[dict]]]:
    out: dict[str, list[dict]] = {}
    for s in choisis:
        out.setdefault(_type(s), []).append(s)
    return list(out.items())


def _et(x: list[str]) -> str:
    return " et ".join(x)


def corps(p: dict, choisis: list[dict]) -> tuple[str, list[dict]]:
    """(texte commun au courriel et à LinkedIn, lignes avec leur lettre)."""
    d = presentation.donnees_courriel(p)
    ou = courriel.ou_zone(d)
    comptes = [re.sub(r" \(.*\)$", "", x) for x in courriel.lignes_publiables(d) if x[:1].isdigit()][:NB_RAPPELS]
    rappel = (f" Depuis le {date.fromisoformat(str(p['du'])[:10]):%d/%m}, le registre public montre notamment {_et(comptes)} "
              f"à moins de {p['config'].rayon_km:g} km {ou}." if comptes else "")
    blocs, lignes = [], []
    for t, ss in _groupes(choisis):
        titre, sens = RAPPELS[t]
        bloc = [f"{titre} : {sens}"]
        for s in ss:
            lettre = "ABCDE"[len(lignes)]
            lignes.append({"lettre": lettre, "signal": titre, "cabinet": _cabinet(s), "fiabilite": s["fiabilite"],
                           "id_signal": s["id_signal"]})
            bloc.append(f"{lettre}. {_cabinet(s)}")
        blocs.append("\n".join(bloc))
    source = "RPPS – Annuaire Santé" + (
        " et Sirene (Insee)" if any(s["source"] == signaux.SOURCE_SIRENE for s in choisis) else "")
    texte = f"""Comme convenu, voici {len(lignes)} changements dans les cabinets dentaires de votre zone.{rappel}

{chr(10).join(b + chr(10) for b in blocs)}
Les distances partent {ou}.

Quatre réponses courtes me suffisent :

1) Lesquels auriez-vous envie de contacter ?
2) Lesquels connaissiez-vous déjà ?
3) Recevoir ces changements chaque mois pour votre zone : quel prix vous semblerait normal ?
4) Le fichier Excel joint reprend tous les changements de la zone : est-il clair, et que lui manque-t-il ?

Par exemple :
1) A et C
2) B
3) ... € par mois
4) Clair, ou pas clair : il manque ...

« Aucun » ou « je ne sais pas » me vont aussi. Si un changement vous semble faux, dites-le-moi : le registre se trompe parfois."""
    return texte + f"\n\n{{fin}}\n\nSource : {source}, registre du {date.fromisoformat(str(p['au'])[:10]):%d/%m/%Y}.", lignes


def objet(choisis: list[dict]) -> str:
    """« Nouveau cabinet à Antibes, déménagement à Nice… le saviez-vous ? » : deux changements du message."""
    cites = []
    for t, ss in _groupes(choisis):
        cites.append(f"{RAPPELS[t][0].lower()} à {_commune(ss[0])}")
    if len(cites) == 1 and len(choisis) > 1:
        cites.append(f"{RAPPELS[_type(choisis[1])][0].lower()} à {_commune(choisis[1])}")
    texte = ", ".join(cites[:2])
    return f"{texte[:1].upper()}{texte[1:]}… le saviez-vous ?"


def preparer(code_commune: str, rayon_km: float, code_postal: str | None = None, *, oppositions=(),
             le: date | None = None) -> dict:
    """{courriel, linkedin, lignes, nb_signaux, complet} ; textes à None sous ``MIN_LIGNES`` changements à juger."""
    from . import mouvements

    p = presentation.portrait(code_commune, rayon_km, code_postal)
    tous = signaux.lister(zone=mouvements.Zone(code_commune, rayon_km), oppositions=oppositions, le=le).signaux
    choisis = choisir(tous)
    r = {"courriel": None, "linkedin": None, "lignes": [], "nb_signaux": len(tous),
         "complet": len(choisis) == NB_LIGNES, "min_lignes": MIN_LIGNES}
    if len(choisis) < MIN_LIGNES or not p["du"]:
        return r
    texte, r["lignes"] = corps(p, choisis)
    r["courriel"] = {"objet": objet(choisis),
                     "corps": f"Bonjour,\n\n{texte.replace('{fin}', 'Cordialement,' + chr(10) * 2 + presentation.signature().strip())}"
                              "\nPour ne plus recevoir de message, répondez « STOP »."}
    r["linkedin"] = f"Bonjour,\n\n{texte.replace('{fin}', 'Merci !')}\n{presentation.REFUS}"
    conformite.controler([r["courriel"]["objet"], r["courriel"]["corps"], r["linkedin"]], quoi="message de test")
    return r

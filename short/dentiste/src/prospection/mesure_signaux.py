"""Mesure du nombre de signaux par mois en France (dossier v5.3, plan R6.6) → ``plans/mesure-signaux.md``.

Comptes seulement, jamais une dénomination ni une adresse. Compare, sur le même mois :
- la base v4 (« 164 signaux positifs fiables ») : mouvements positifs (installation, reprise, nouveau lieu, équipe)
  de tous les cabinets, hors « à vérifier », version client de ``mouvements.lister`` ;
- ce que la v5.3 livre : signaux de structures du RPPS (R4) et du flux Sirene (R6.3), par fiabilité livrée, plus les
  indices par commune (cabinets individuels).
Les signaux Sirene du mois sont ceux du flux traité pendant le mois (créations antérieures comprises tant que leur
durée de conservation court) : l'Insee enregistre une création avec retard, compter par date de création sous-
estimerait le mois.
"""

from __future__ import annotations

import statistics
from collections import Counter
from datetime import date
from pathlib import Path

from . import mouvements, signaux

POSITIFS = ("installation", "reprise", "nouveau_lieu", "equipe")
ESTIMATION = (164, 280)
SORTIE = Path(__file__).resolve().parents[2] / "plans" / "mesure-signaux.md"
# créations d'établissements 86.23Z par une personne morale, par mois (API Sirene, mesure du 21/12/2026, R6)
CREATIONS_SOCIETES = {"2025-12": 97, "2026-01": 137, "2026-02": 93, "2026-03": 87, "2026-04": 100, "2026-05": 78,
                      "2026-06": 131, "2026-07": 108, "2026-08": 63, "2026-09": 87, "2026-10": 79, "2026-11": 69}


def calculer(du: date, au: date) -> dict:
    rows = mouvements.lister(du=du, au=au, version="client")["mouvements"]
    base = Counter((m["categorie"], m["fiabilite"]) for m in rows if m["categorie"] in POSITIFS)
    base_fiables = sum(n for (c, f), n in base.items() if f != "a_verifier")
    r = signaux.lister(du=du, au=au, le=au)
    rpps = [s for s in r.signaux if s["source"] == signaux.SOURCE_RPPS]
    # flux Sirene : traité pendant le mois, quelle que soit la date de création (voir le module)
    r_sirene = signaux.lister(le=au)
    sirene = [s for s in r_sirene.signaux if s["source"] == signaux.SOURCE_SIRENE]
    tous = rpps + sirene
    cases = [c for mois in r.indices.values() for c in mois]
    deps = Counter(s["departement"] for s in tous if s["departement"])
    par_dep = [deps.get(d, 0) for d in DEPARTEMENTS]
    return {
        "du": du.isoformat(), "au": au.isoformat(),
        "base": {"fiables": base_fiables, "a_verifier": sum(n for (c, f), n in base.items() if f == "a_verifier"),
                 "par_categorie": {c: sum(n for (k, f), n in base.items() if k == c and f != "a_verifier")
                                   for c in POSITIFS}},
        "rpps": Counter(s["fiabilite"] for s in rpps), "rpps_libelles": Counter(s["signal"] for s in rpps),
        "sirene": Counter(s["signal"] for s in sirene), "nb_sirene": len(sirene),
        "total": len(tous), "fiables": sum(1 for s in tous if s["fiabilite"] != signaux.A_CONFIRMER),
        "indices": {"publies": sum(1 for c in cases if c.nombre), "evenements": sum(c.nombre or 0 for c in cases),
                    "non_publies": sum(1 for c in cases if not c.nombre)},
        "ecartes": {k: v for k, v in r.ecartes.items() if not k.startswith("Sirene")},
        "ecartes_sirene": {k: v for k, v in r_sirene.ecartes.items() if k.startswith("Sirene")},
        "departements": {"mediane": statistics.median(par_dep), "sans_signal": sum(1 for n in par_dep if n == 0),
                         "nombre": len(par_dep)},
        "creations_societes": CREATIONS_SOCIETES,
    }


DEPARTEMENTS = [f"{i:02d}" for i in range(1, 96) if i != 20] + ["2A", "2B", "971", "972", "973", "974", "976"]


def ecrire(m: dict, chemin: Path = SORTIE) -> Path:
    cs = sorted(m["creations_societes"].values())
    med = statistics.median(cs)
    mois_mesure = m["creations_societes"].get(m["au"][:7]) or m["creations_societes"].get(m["du"][:7])
    projete = round(m["nb_sirene"] * med / mois_mesure) if mois_mesure else None
    L = [
        "# Mesure des signaux par mois (R6.6)", "",
        f"France, du {m['du']} au {m['au']} (un mois : le premier de l'historique RPPS et du flux Sirene archivés). "
        "Comptes seulement. Écrit par `uv run prospection mesure-signaux`.", "",
        "## Base de la v4 et estimation du dossier", "",
        f"- Mouvements positifs hors « à vérifier », tous cabinets (base des « {ESTIMATION[0]} signaux positifs "
        f"fiables ») : **{m['base']['fiables']}** ("
        + ", ".join(f"{c} {n}" for c, n in m["base"]["par_categorie"].items()) + f") ; « à vérifier » : "
        f"{m['base']['a_verifier']}. Cette base nomme des praticiens : la v5.3 ne la livre plus telle quelle.",
        f"- Estimation du dossier avec Sirene, le RNE, FINESS et les marchés publics : environ {ESTIMATION[1]} "
        "signaux fiables par mois (**estimation**).", "",
        "## Ce que la v5.3 livre sur le même mois", "",
        "| Source | Confirmé par Sirene | Lu au registre | À confirmer | Total |", "|---|---:|---:|---:|---:|",
        f"| Registre RPPS (structures livrables) | {m['rpps'].get(signaux.CONFIRME_SIRENE, 0)} | "
        f"{m['rpps'].get(signaux.LU_AU_REGISTRE, 0)} | {m['rpps'].get(signaux.A_CONFIRMER, 0)} | "
        f"{sum(m['rpps'].values())} |",
        f"| Flux Sirene (sociétés inconnues du registre) | 0 | 0 | {m['nb_sirene']} | {m['nb_sirene']} |",
        f"| **Total** | | | | **{m['total']}** (dont {m['fiables']} confirmés ou lus au registre) |", "",
        "Signaux Sirene : " + ", ".join(f"{k} {v}" for k, v in m["sirene"].most_common()) + ".",
        "Signaux RPPS : " + ", ".join(f"{k} {v}" for k, v in m["rpps_libelles"].most_common()) + ".", "",
        f"Indices par commune (cabinets individuels et de groupe sans société) : {m['indices']['publies']} cases "
        f"publiées ({m['indices']['evenements']} événements), {m['indices']['non_publies']} cases non publiées "
        "(moins de 3 événements dans le département).", "",
        f"Par département : médiane de **{m['departements']['mediane']:g}** signal par mois ; "
        f"{m['departements']['sans_signal']} départements sur {m['departements']['nombre']} sans aucun signal.", "",
        "Écartés du registre (motif : nombre) : " + "; ".join(f"{k} : {v}" for k, v in sorted(m["ecartes"].items()))
        + ".", "",
        "Écartés du flux Sirene (motif : nombre) : "
        + "; ".join(f"{k.removeprefix('Sirene : ')} : {v}" for k, v in sorted(m["ecartes_sirene"].items())) + ".", "",
        "## Lecture", "",
        f"- En unités livrées par la v5.3, le mois compte **{m['total']} signaux de structures**, dont "
        f"**{m['fiables']}** confirmés par Sirene ou lus au registre, contre {m['base']['fiables']} mouvements positifs "
        "de la base v4. Les deux ne se comparent pas directement : la v4 comptait chaque praticien, la v5.3 ne livre "
        "que des structures, les cabinets individuels allant en indices par commune.",
        f"- L'estimation de {ESTIMATION[1]} signaux fiables par mois n'est **pas atteinte** dans l'unité de la "
        f"v5.3 : Sirene ajoute {m['nb_sirene']} signaux, tous « à confirmer » ; le RNE (pas de compte INPI), FINESS "
        "(rien de plus mesuré en v4.6) et les marchés publics (R10) ne sont pas branchés.",
        f"- Créations d'établissements par une société, 12 derniers mois (API Sirene) : {cs[0]} à {cs[-1]} par mois, "
        f"médiane {med:g} ; le mois mesuré en compte {mois_mesure}. **Hypothèse** : signaux Sirene proportionnels, "
        f"soit environ {projete} par mois en moyenne annuelle (janvier au plus haut)." if projete else "",
        "- Limites : un seul mois, en fin d'année ; le flux Sirene démarre le 20/11/2026 (des créations de novembre "
        "arrivent encore) ; la fiabilité « à confirmer » des signaux Sirene est une **hypothèse** prudente, à mesurer "
        "quand ces sociétés apparaîtront au registre ; refaire cette mesure chaque mois (`mesure-signaux --du --au`).",
        "",
    ]
    chemin.write_text("\n".join(x for x in L if x is not None))
    return chemin

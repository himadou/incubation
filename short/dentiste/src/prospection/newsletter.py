"""Newsletter mensuelle et flashs (dossier v5.3, ``plans/plan-conformite-rgpd-v5.md``, R8).

Un **brouillon** par mois, relu par l'auteur avant tout envoi ; rien n'est envoyé d'ici. L'envoi se fait par un outil
hébergé dans l'UE, où se font aussi l'inscription volontaire et la double confirmation (D11) ; les labos de la page
Recrutement y sont invités, jamais inscrits d'office.

Contenu, en chiffres seulement (aucun nom, ni de praticien ni de labo, aucune commune) :
- **baromètre régional** des cabinets : signaux de structures (registre RPPS et Sirene) et installations, reprises et
  nouveaux lieux des cabinets individuels, par région, avec le mois précédent ;
- **labos** : créations et fermetures d'établissements de labos de prothèse (flux Sirene des labos, R7.1), par
  région : labos certains ou probables de la table ``labo``, plus les sociétés pas encore importées dont la
  dénomination est dentaire (``labos.classer``) ; un entrepreneur individuel pas encore importé n'est pas compté (son
  nom n'est pas archivé) ;
- **par département** : signaux de structures et labos, pour que chaque labo lise sa zone. Les cabinets individuels
  n'y figurent pas : publiés au département sous le seuil, ils rendraient le total régional « non publié » dans
  7 régions sur 18 (mesure de décembre 2026) ; le baromètre les donne donc à la région seulement ;
- **veille réglementaire**, **conseil pratique**, **édito** : textes de l'auteur dans ``data/newsletter/<mois>.toml``
  (``edito``, ``conseil``, ``[[veille]]`` titre / texte / source) ; à défaut, un emplacement « À rédiger » ;
- marchés publics : avec R13, plus tard.

Les cabinets individuels suivent le seuil de 3 (``agregats``) : une région sous le seuil s'écrit « moins de 3 », et
le total France n'est publié que si toutes les régions le sont (``agregats.total_sur``). Les signaux de structures et les labos
sont des comptes de personnes morales et d'établissements, publiés tels quels ; une région ou un département sous 3
labos s'écrit quand même « moins de 3 », par prudence (les labos en nom propre y sont comptés). Le HTML est fait pour
un courriel : mise en page par tableaux, styles en ligne, ni image, ni pixel, ni lien suivi.
"""

from __future__ import annotations

import tomllib
from collections import Counter
from datetime import date
from pathlib import Path

from . import DATA_DIR, agregats, geo, historique, rapport_zone, signaux

TEXTES_DIR = DATA_DIR / "newsletter"
SORTIE_DIR = DATA_DIR / "out" / "newsletter"
A_REDIGER = "[À rédiger avant l'envoi]"
MOIS_LONGS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
              "novembre", "décembre")
REG_DE_DEP = {d: code for code, (_, deps) in geo.REGIONS.items() for d in deps}


def nom_mois(m: str) -> str:
    return f"{MOIS_LONGS[int(m[5:7]) - 1]} {m[:4]}"


def _region(dep: str | None) -> str | None:
    if not dep:
        return None
    return REG_DE_DEP.get(dep) or REG_DE_DEP.get(dep[:2])


def _dep_de(code: str) -> str | None:
    return code[4:] if code.startswith("dep:") else geo.departement(code)


def _seuil(n: int) -> dict:
    return {"nombre": n, "libelle": f"{n:,}".replace(",", " ")} if agregats.publiable(n) else \
        {"nombre": None, "libelle": agregats.MOINS.format(seuil=agregats.SEUIL)}


def _mois_cabinets(r: signaux.Resultat, mois: str) -> tuple[Counter, Counter]:
    """(signaux de structures par département, installations individuelles brutes par département)."""
    sig = Counter(s["departement"] for s in r.signaux if s.get("departement"))
    ind = Counter()
    for code, n in r.comptes_indices.get(mois, Counter()).items():
        ind[_dep_de(code)] += n
    return sig, ind


def _labos(mois: str, con=None) -> tuple[Counter, Counter]:
    """(créations, fermetures) d'établissements de labos dentaires du mois, par département (flux Sirene des labos ;
    labos certains ou probables de la table ``labo`` quand la base est fournie)."""
    from .ingest import sirene_flux

    from . import labos

    connus = tous = None
    if con is not None:
        connus = {r[0] for r in con.execute("SELECT siren FROM labo WHERE est_labo_certain OR est_labo_probable")}
        tous = {r[0] for r in con.execute("SELECT siren FROM labo")}
    crees, fermes = Counter(), Counter()
    for e in sirene_flux.lire(flux="sirene-flux-labos"):
        if e.get("statutDiffusionEtablissement") == "P":
            continue                           # diffusion partielle : jamais compté, même en agrégat (prudence)
        if connus is not None and e.get("siren") not in connus:
            ul = e.get("uniteLegale") or {}
            nom = ul.get("denominationUniteLegale") or ul.get("denominationUsuelle1UniteLegale")
            if e.get("siren") in tous or not nom or not any(labos.classer(
                    {"nom_complet": nom, "activite_principale": labos.NAF}, [])[:2]):
                continue                       # labo écarté à l'import, ou pas un labo dentaire, ou sans nom
        a = e.get("adresseEtablissement") or {}
        dep = geo.departement(a.get("codeCommuneEtablissement"), a.get("codePostalEtablissement"))
        if (e.get("dateCreationEtablissement") or "")[:7] == mois:
            crees[dep] += 1
        ps = e.get("periodesEtablissement") or [{}]
        p = next((x for x in ps if not x.get("dateFin")), ps[0])
        if p.get("etatAdministratifEtablissement") == "F" and (p.get("dateDebut") or "")[:7] == mois:
            fermes[dep] += 1
    return crees, fermes


def textes(mois: str, dossier: Path | None = None) -> dict:
    """Textes de l'auteur du mois (édito, conseil, veille) ; « À rédiger » s'ils manquent."""
    f = (dossier or TEXTES_DIR) / f"{mois}.toml"
    d = tomllib.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    veille = [v for v in d.get("veille", []) if v.get("titre")]
    return {"edito": d.get("edito") or A_REDIGER, "conseil": d.get("conseil") or A_REDIGER,
            "veille": veille, "veille_a_rediger": not veille, "fichier": str(f), "complet": f.exists()
            and bool(d.get("edito")) and bool(d.get("conseil")) and bool(veille)}


def calculer(mois: str | None = None, *, con=None, oppositions=(), dossier_textes: Path | None = None) -> dict:
    """Chiffres et textes de la newsletter du mois ``AAAA-MM`` (défaut : ``rapport_zone.mois_par_defaut``)."""
    couvert = historique.couverture()
    if not couvert:
        raise ValueError("aucun historique publié")
    mois = mois or rapport_zone.mois_par_defaut(couvert)
    du, au, complet = rapport_zone.bornes(mois, couvert)
    debut = max(rapport_zone._mois_avant(du, 1), date.fromisoformat(couvert[0]))
    par_mois = rapport_zone._par_mois(rapport_zone._lignes(None, debut, au, oppositions), debut, au, None, oppositions)
    precedent = next((k for k in sorted(par_mois) if k < mois), None)
    sig, ind = _mois_cabinets(par_mois[mois], mois)
    sig_p, ind_p = _mois_cabinets(par_mois[precedent], precedent) if precedent else (Counter(), Counter())
    crees, fermes = _labos(mois, con)

    deps = sorted({d for d in (*sig, *ind, *crees, *fermes) if d}, key=lambda d: (len(d) > 2, d))
    par_dep = [{"code": d, "nom": geo.nom_departement(d), "signaux": sig.get(d, 0),
                "labos_crees": _seuil(crees.get(d, 0)), "labos_fermes": _seuil(fermes.get(d, 0))}
               for d in deps if sig.get(d) or crees.get(d) or fermes.get(d)]
    regions = []
    import unicodedata

    def sans_accent(t: str) -> str:
        return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()

    for code, (nom, ds) in sorted(geo.REGIONS.items(), key=lambda x: sans_accent(x[1][0])):
        dd = [d for d in deps if _region(d) == code]
        regions.append({
            "code": code, "nom": nom,
            "signaux": sum(sig.get(d, 0) for d in dd), "signaux_avant": sum(sig_p.get(d, 0) for d in dd) if precedent else None,
            "installations": _seuil(sum(ind.get(d, 0) for d in dd)),
            "installations_avant": _seuil(sum(ind_p.get(d, 0) for d in dd)) if precedent else None,
            "labos_crees": _seuil(sum(crees.get(d, 0) for d in dd)),
            "labos_fermes": _seuil(sum(fermes.get(d, 0) for d in dd)),
        })
    france = {"signaux": sum(sig.values()), "signaux_avant": sum(sig_p.values()) if precedent else None,
              "installations": None, "labos_crees": _seuil(sum(crees.values())),
              "labos_fermes": _seuil(sum(fermes.values())),
              "signaux_sirene": sum(1 for s in par_mois[mois].signaux if s.get("source") == signaux.SOURCE_SIRENE)}
    # total France publié seulement si chaque région l'est (sinon une région sous le seuil se retrouverait)
    france["installations"] = agregats.total_sur(
        [sum(ind.get(d, 0) for d in deps if _region(d) == code) for code in geo.REGIONS])
    return {"mois": mois, "nom_mois": nom_mois(mois), "du": du.isoformat(), "au": au.isoformat(),
            "mois_complet": complet, "precedent": precedent,
            "nom_precedent": nom_mois(precedent) if precedent else None, "seuil": agregats.SEUIL,
            "france": france, "regions": regions, "departements": par_dep, "textes": textes(mois, dossier_textes),
            "sources": "Registre RPPS (ANS), Sirene (Insee), Licence Ouverte 2.0"}


def _env(echapper: bool):
    from jinja2 import Environment, FileSystemLoader, StrictUndefined

    env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parents[2] / "templates"),
                      autoescape=echapper, undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    env.filters["date_fr"] = lambda d: date.fromisoformat(d).strftime("%d/%m/%Y")
    return env


def html(n: dict, *, flash: dict | None = None) -> str:
    return _env(True).get_template("newsletter.html.j2").render(n=n, flash=flash, a_rediger=A_REDIGER)


def texte(n: dict, *, flash: dict | None = None) -> str:
    return _env(False).get_template("newsletter.txt.j2").render(n=n, flash=flash, a_rediger=A_REDIGER)


def produire(mois: str | None = None, *, con=None, oppositions=(), dossier_textes: Path | None = None,
             sortie: Path | None = None) -> dict:
    """Brouillon du mois : ``newsletter-<mois>.html`` (à coller dans l'outil d'envoi), ``.txt`` (version texte) et
    ``LISEZMOI.html`` (ce qui reste à faire avant l'envoi). Contrôlé par ``conformite.controler``."""
    from . import conformite

    n = calculer(mois, con=con, oppositions=oppositions, dossier_textes=dossier_textes)
    dossier = (sortie or SORTIE_DIR) / n["mois"]
    dossier.mkdir(parents=True, exist_ok=True)
    h, t = html(n), texte(n)
    conformite.controler([h, t], quoi=f"newsletter {n['mois']}")
    fichiers = {"html": dossier / f"newsletter-{n['mois']}.html", "txt": dossier / f"newsletter-{n['mois']}.txt",
                "lisezmoi": dossier / "LISEZMOI.html"}
    fichiers["html"].write_text(h, encoding="utf-8")
    fichiers["txt"].write_text(t, encoding="utf-8")
    fichiers["lisezmoi"].write_text(lisezmoi(n), encoding="utf-8")
    return {"newsletter": n, **fichiers}


def flash(titre: str, corps: str, *, sortie: Path | None = None, le: date | None = None) -> dict:
    """Brouillon d'un flash (2 à 3 par trimestre) : un titre et un texte de l'auteur, même mise en page, sans chiffre
    calculé. Contrôlé comme la newsletter."""
    from . import conformite

    if not titre.strip() or not corps.strip():
        raise ValueError("un flash a un titre et un texte")
    le = le or date.today()
    f = {"titre": titre.strip(), "paragraphes": [p.strip() for p in corps.split("\n\n") if p.strip()],
         "date": le.strftime("%d/%m/%Y")}
    h, t = html({}, flash=f), texte({}, flash=f)
    conformite.controler([h, t], quoi=f"flash {titre}")
    dossier = (sortie or SORTIE_DIR) / "flashs"
    dossier.mkdir(parents=True, exist_ok=True)
    nom = f"flash-{le.isoformat()}"
    (dossier / f"{nom}.html").write_text(h, encoding="utf-8")
    (dossier / f"{nom}.txt").write_text(t, encoding="utf-8")
    return {"html": dossier / f"{nom}.html", "txt": dossier / f"{nom}.txt"}


def lisezmoi(n: dict) -> str:
    t = n["textes"]
    restes = [x for x, manque in (("l'édito", t["edito"] == A_REDIGER), ("le conseil pratique", t["conseil"] == A_REDIGER),
                                  ("la veille réglementaire", t["veille_a_rediger"])) if manque]
    lignes = [
        f"<h1>Newsletter de {n['nom_mois']} : brouillon</h1>",
        "<p><strong>Rien n'est envoyé par l'outil.</strong> Ce dossier prépare l'envoi ; vous relisez avant.</p>",
        "<ol>",
        (f"<li>Compléter {', '.join(restes)} dans <code>{t['fichier']}</code> (clés <code>edito</code>, "
         "<code>conseil</code>, <code>[[veille]]</code> avec <code>titre</code>, <code>texte</code>, <code>source</code>), "
         "puis relancer <code>uv run prospection newsletter</code>.</li>") if restes else
        "<li>Textes de l'auteur présents : les relire dans le brouillon.</li>",
        "<li>Relire les chiffres : aucun nom, aucune commune ; « moins de 3 » là où le seuil l'impose.</li>",
        "<li>Dans l'outil d'envoi (hébergé dans l'UE) : coller le HTML et la version texte, <strong>désactiver le suivi "
        "des ouvertures et des clics</strong> (pixel et liens redirigés), vérifier le lien de désinscription.</li>",
        "<li>Liste : seulement les inscrits par double confirmation ; jamais un labo de la page Recrutement ajouté "
        "à la main.</li>",
        "</ol>",
        f"<p>Période : du {n['du']} au {n['au']}{'' if n['mois_complet'] else ' (mois partiel)'}.</p>",
    ]
    return "<!DOCTYPE html><html lang=\"fr\"><meta charset=\"utf-8\"><title>Lisez-moi</title><body>" + \
        "\n".join(lignes) + "</body></html>"

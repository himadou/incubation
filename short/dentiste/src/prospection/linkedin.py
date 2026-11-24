"""Messages LinkedIn personnalisés par segment (docs/script-conversations.md, §1 et §3).

Segments : ``labo`` (défaut), ``agent``, ``freelance``, ``prestataire RDV``, ``agence``. Entrée : une
liste tenue à la main (``templates/prospects-linkedin.example.csv``), jamais moissonnée. Les chiffres
de la zone de chaque prospect (sites distincts, apparus depuis le début de l'archive, part de sites
avec téléphone) sont calculés sur l'extraction RPPS courante. Zone : colonne ``zone`` (départements
« 21,71 » ou rayon « 21000:40 ») ; à défaut, rayon autour de ``code_postal``.

Sortie : une invitation (≤ 300 caractères, limite de la note d'invitation LinkedIn), un message
après acceptation et une relance unique. Les messages sont **copiés à la main** : aucun envoi
automatique. Discours recadré (v4.2) : la liste fraîche et complète d'abord, sans mettre en avant
les contacts ; aucune promesse de résultat ; un moyen simple de refuser.

Valeur d'abord (v4.3) : le message après acceptation donne un **portrait chiffré de la zone** du
prospect (sites, praticiens, répartition par département, cabinets à plusieurs praticiens, centres
de santé, communes les plus denses, cabinets apparus) avant de demander quoi que ce soit. Aucune
donnée personnelle : que des comptes et des noms de communes. L'extrait de 20 lignes, qui contient
des noms de praticiens, est envoyé **seulement sur réponse** (« extrait »), jamais à froid (prudence,
à faire valider par un avocat). Les 20 minutes d'échange viennent après.
"""

from __future__ import annotations

import csv
import logging
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import DATA_DIR
from .dedup import group_sites
from .export import date_courte
from .fichier import Zone, parse_zone, select_zone
from .geo import dans_departements, de_lieu
from .perimetre import Perimetre, prepare

log = logging.getLogger(__name__)

LIMITE_INVITATION = 300
RAYON_DEFAUT = 40.0
SEGMENTS = ("labo", "agent", "freelance", "prestataire RDV", "agence")
COLONNES_ENTREE = ["segment", "prenom", "nom", "entreprise", "code_postal", "commune", "zone", "rayon_km",
                   "profil_linkedin", "opposition"]
COLONNES_SORTIE = ["segment", "prenom", "nom", "entreprise", "zone", "profil_linkedin", "sites",
                   "apparus_depuis_archive", "pct_sites_telephone", "invitation", "nb_caracteres_invitation",
                   "message", "relance", "remarque"]
REFUS = "Si vous ne souhaitez pas être recontacté(e), dites-le-moi simplement : je n'insisterai pas."
SOURCE = "J'ai trouvé votre profil professionnel sur LinkedIn."


@dataclass
class ChiffresZone:
    sites: int
    apparus: int
    pct_telephone: float | None
    praticiens: int = 0
    par_departement: list[tuple[str, int]] | None = None   # (code, sites), du plus grand au plus petit
    multi: int = 0                                          # sites à 2 praticiens ou plus
    centres: int = 0                                        # sites avec un centre de santé
    communes: list[tuple[str, int]] | None = None           # communes les plus denses (nom, sites)


def chiffres(pr: Perimetre, zone: Zone) -> ChiffresZone:
    select_zone(pr, zone)
    sites, apparus, tel = pr.con.execute(f"""
        WITH z AS (
            SELECT g.groupe_id, s.telephone_rpps, a.apparu_le
            FROM zone JOIN structures s USING (id_structure) JOIN groupes g USING (id_structure)
            LEFT JOIN apparitions a USING (id_structure)
        ), site AS (
            SELECT groupe_id, bool_or(telephone_rpps IS NOT NULL) AS tel,
                   bool_or(apparu_le > DATE '{pr.archive_start}') AS apparu
            FROM z GROUP BY groupe_id
        )
        SELECT count(*), count(*) FILTER (WHERE apparu), count(*) FILTER (WHERE tel) FROM site
    """).fetchall()[0]
    base = "FROM zone JOIN structures s USING (id_structure) JOIN groupes g USING (id_structure)"
    praticiens = pr.con.execute(
        f"SELECT count(DISTINCT r) FROM (SELECT unnest(s.rpps_praticiens) AS r {base})").fetchall()[0][0]
    multi, centres = pr.con.execute(f"""
        SELECT count(*) FILTER (WHERE n >= 2), count(*) FILTER (WHERE centre) FROM (
            SELECT g.groupe_id, count(DISTINCT r) AS n, bool_or(centre) AS centre FROM (
                SELECT g.groupe_id, unnest(s.rpps_praticiens) AS r, s.est_centre AS centre {base}
            ) g GROUP BY g.groupe_id)
    """).fetchall()[0]
    # Département et commune d'un site : ceux de sa première structure (un site n'est compté qu'une fois)
    site = f"""SELECT g.groupe_id, min(s.departement) AS dept, min(s.commune) AS commune {base}
               GROUP BY g.groupe_id"""
    par_dept = pr.con.execute(
        f"SELECT dept, count(*) FROM ({site}) WHERE dept IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1").fetchall()
    communes = pr.con.execute(
        f"SELECT commune, count(*) FROM ({site}) WHERE commune IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 3"
    ).fetchall()
    return ChiffresZone(sites, apparus, round(100 * tel / sites, 1) if sites else None, praticiens,
                        par_dept, multi, centres, communes)


def _n(v: int) -> str:
    return f"{v:,}".replace(",", "\u00a0")


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.1f} %".replace(".", ",")


def zone_de(p: dict, rayon_km: float) -> tuple[Zone, str, str]:
    """(zone, libellé court pour l'invitation, libellé pour le message)."""
    z = (p.get("zone") or "").strip()
    if z and ":" not in z:
        zone = parse_zone(depts=z)
        d = zone.departements
        long = dans_departements(d)
        court = long if len(d) == 1 else f"dans vos {len(d)} départements"
        return zone, court, long
    if z:
        zone = parse_zone(rayon=z)
    else:
        km = float((p.get("rayon_km") or "").replace(",", ".") or rayon_km)
        zone = parse_zone(rayon=f"{p.get('code_postal', '')}:{km:g}")
    lieu = p.get("commune") or zone.code_postal
    return zone, f"à {zone.rayon_km:g} km {de_lieu(lieu)}", f"dans un rayon de {zone.rayon_km:g} km autour {de_lieu(lieu)}"


# --- textes par segment -------------------------------------------------------------------------
# Chaque segment : (invitations, de la plus précise à la plus courte), question du message, relance.

def _invitations(seg: str, p: dict, n: str, court: str) -> list[str]:
    prenom = p["prenom"]
    debut = f"Bonjour {prenom}, je prépare un fichier des cabinets dentaires mis à jour chaque jour"
    if seg == "labo":
        return [f"{debut} (données officielles RPPS) : {n} cabinets {court}. J'aimerais comprendre comment votre "
                "laboratoire trouve ses nouveaux cabinets. 20 minutes d'échange ?",
                f"{debut} (RPPS) : {n} cabinets {court}. J'aimerais comprendre comment les labos trouvent leurs "
                "nouveaux cabinets. 20 minutes d'échange ?"]
    if seg == "agent":
        return [f"{debut} (données officielles RPPS) : {n} cabinets {court}. J'aimerais comprendre comment vous "
                "préparez vos tournées et vos listes de cabinets. 20 minutes d'échange ?",
                f"{debut} (RPPS) : {n} cabinets {court}. Comment préparez-vous vos tournées ? 20 minutes d'échange ?"]
    if seg in ("freelance", "prestataire RDV"):
        return [f"{debut} (données officielles RPPS) : {n} cabinets {court}. J'aimerais comprendre comment vous "
                "constituez vos listes de cabinets pour vos missions. 20 minutes d'échange ?",
                f"{debut} (RPPS) : {n} cabinets {court}. Comment constituez-vous vos listes pour vos missions ? "
                "20 minutes ?"]
    return [f"{debut} (données officielles RPPS). J'aimerais comprendre comment votre agence constitue ses "
            "listes de cabinets pour ses clients du dentaire, et voir si un partenariat aurait du sens. 20 minutes ?",
            f"{debut} (RPPS). J'aimerais comprendre comment vous constituez vos listes de cabinets pour vos clients. "
            "20 minutes d'échange ?"]



def invitation(seg: str, p: dict, z: ChiffresZone, court: str) -> str:
    variantes = _invitations(seg, p, _n(z.sites), court)
    for v in variantes:
        if len(v) <= LIMITE_INVITATION:
            return v
    return variantes[-1][:LIMITE_INVITATION]


MIN_PART_DEPARTEMENT = 0.10     # un département n'est cité que s'il pèse au moins 10 % des sites
EXTRAIT = ("Si la liste vous intéresse, répondez simplement « extrait » : je vous envoie 20 lignes de votre "
           "zone (adresse, type de cabinet, praticiens, SIRET, téléphone et e-mail quand ils existent, avec leur "
           "source), sans engagement.")


def _commune(nom: str) -> str:
    """« Paris 16e  Arrondissement » → « Paris 16e »."""
    return re.sub(r"\s+Arrondissement$", "", re.sub(r"\s+", " ", nom.strip()), flags=re.I)


def portrait(z: ChiffresZone, long: str, archive_start: str, snapshot: str, *, rayon: bool = True) -> str:
    """Le portrait chiffré de la zone : des comptes et des noms de communes, aucune donnée personnelle."""
    lignes = [f"{_n(z.sites)} cabinets distincts et {_n(z.praticiens)} chirurgiens-dentistes ;"]
    depts = [(c, n) for c, n in (z.par_departement or []) if n >= MIN_PART_DEPARTEMENT * z.sites]
    if len(depts) >= 2:
        parts = [f"{_n(n)} {dans_departements([c])}" for c, n in depts]
        fin = " : votre zone dépasse les limites d'un département ;" if rayon else " ;"
        lignes.append(f"{', '.join(parts[:-1])} et {parts[-1]}{fin}")
    if z.multi:
        centres = f", dont {_n(z.centres)} centre{'s' if z.centres > 1 else ''} de santé" if z.centres else ""
        lignes.append(f"{_n(z.multi)} cabinets réunissent 2 praticiens ou plus{centres} ;")
    if z.apparus:
        s_ = "s" if z.apparus > 1 else ""
        lignes.append(f"{_n(z.apparus)} cabinet{s_} apparu{s_} dans les données officielles depuis le "
                      f"{date_courte(archive_start)} ;")
    if z.communes and len(z.communes) >= 2:
        c = [f"{_commune(nom)} ({_n(n)} cabinets)" if i == 0 else f"{_commune(nom)} ({_n(n)})" for i, (nom, n) in enumerate(z.communes)]
        lignes.append(f"les communes les plus denses : {', '.join(c)}.")
    lignes[-1] = lignes[-1].rstrip(" ;") + ("" if lignes[-1].endswith(".") else ".")
    return (f"Avant toute question, voici ce qu'elles montrent {long} (RPPS – Annuaire Santé, extraction du "
            f"{date_courte(snapshot)}) :\n\n" + "\n".join(f"- {x}" for x in lignes))


def _demande(seg: str) -> str:
    """La question, posée après l'extrait : 20 minutes seulement si l'extrait leur a paru utile."""
    sujet = {
        "labo": "comment vous trouvez vos nouveaux cabinets",
        "agent": "comment vous repérez les nouveaux cabinets et préparez vos tournées",
        "freelance": "comment vous constituez vos listes de cabinets pour vos missions",
        "prestataire RDV": "comment vous constituez vos listes de cabinets pour vos missions",
        "agence": "comment votre agence constitue ses listes de cabinets pour ses clients du dentaire, et si un "
                  "fichier utilisable pour plusieurs clients aurait sa place chez vous",
    }[seg]
    return f"Et si, après l'avoir regardée, 20 minutes d'échange vous semblent utiles, j'aimerais comprendre {sujet}."


def message(seg: str, p: dict, z: ChiffresZone, long: str, archive_start: str, snapshot: str = "", *,
            rayon: bool = True) -> str:
    return (f"Merci {p['prenom']} d'avoir accepté. Je prépare un fichier des cabinets dentaires mis à jour "
            "chaque jour à partir des données officielles. "
            f"{portrait(z, long, archive_start, snapshot or archive_start, rayon=rayon)}\n\n{EXTRAIT}\n\n{_demande(seg)}\n\n"
            f"{SOURCE} {REFUS}")


def relance(seg: str, p: dict, long: str) -> str:
    return (f"Bonjour {p['prenom']}, une seule relance de ma part : si vous voulez voir la liste des cabinets "
            f"dentaires {long}, répondez « extrait » et je vous envoie 20 lignes, sans engagement. Sinon, pas de "
            "souci, je ne vous recontacterai pas.")


# --- lecture, génération ------------------------------------------------------------------------

def lire_prospects(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    cols = set(rows[0]) if rows else set(COLONNES_ENTREE)
    manquantes = {"prenom"} - cols
    if manquantes or not ({"zone", "code_postal"} & cols):
        raise ValueError(f"{path} : colonnes « prenom » et « zone » ou « code_postal » obligatoires")
    out = []
    for r in rows:
        p = {k: (v or "").strip() for k, v in r.items() if k}
        p["entreprise"] = p.get("entreprise") or p.get("laboratoire", "")   # ancien modèle « laboratoire »
        p["segment"] = p.get("segment") or "labo"
        out.append(p)
    return out


def messages_prospect(p: dict, pr: Perimetre, *, rayon_km: float = RAYON_DEFAUT) -> dict:
    """Invitation, message après acceptation et relance d'un prospect, avec les chiffres de sa zone.
    ``remarque`` explique un prospect non traité (segment inconnu, zone invalide)."""
    p = {k: ("" if v is None else str(v)) for k, v in p.items()}
    p["segment"] = p.get("segment") or "labo"
    seg = p["segment"]
    base = {k: p.get(k, "") for k in ("segment", "prenom", "nom", "entreprise", "profil_linkedin")}
    if seg not in SEGMENTS:
        return {**base, "remarque": f"non traité : segment inconnu ({', '.join(SEGMENTS)})"}
    if not p.get("prenom"):
        p["prenom"] = "[Prénom]"
    try:
        zone, court, long = zone_de(p, rayon_km)
        z = chiffres(pr, zone)
    except (KeyError, ValueError) as exc:
        return {**base, "zone": p.get("zone") or p.get("code_postal"), "remarque": f"non traité : {exc}"}
    inv = invitation(seg, p, z, court)
    return {**base, "zone": zone.libelle, "sites": z.sites, "apparus_depuis_archive": z.apparus,
            "pct_sites_telephone": _pct(z.pct_telephone), "invitation": inv,
            "nb_caracteres_invitation": len(inv),
            "message": message(seg, p, z, long, pr.archive_start, pr.snapshot, rayon=zone.est_rayon),
            "relance": relance(seg, p, long), "extraction": pr.snapshot,
            "remarque": "zone sans cabinet : vérifier la zone" if not z.sites else "",
            "_zone": zone}


def build(prospects: Path, *, rayon_km: float = RAYON_DEFAUT, pr: Perimetre | None = None,
          out_dir: Path | None = None) -> Path:
    pr = pr or prepare()
    group_sites(pr.con)
    out = out_dir or DATA_DIR / "out" / "linkedin" / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    lignes, blocs = [], []
    for p in lire_prospects(prospects):
        if p.get("opposition", "").lower() in ("oui", "o", "x", "1"):
            log.info("Ignoré (opposition) : %s", p.get("entreprise") or p.get("prenom"))
            continue
        row = messages_prospect(p, pr, rayon_km=rayon_km)
        lignes.append(row)
        if "invitation" not in row:
            continue
        seg, zone, inv = row["segment"], row.pop("_zone"), row["invitation"]
        licence = ("\n\nÀ poser en conversation : utiliserait-il le fichier pour plusieurs clients ? "
                   "(licence multi-clients, sur devis)" if seg in ("prestataire RDV", "agence", "freelance") else "")
        blocs.append(
            f"## [{seg}] {p.get('entreprise') or '—'} — {p['prenom']} {p.get('nom', '')}\n\n"
            f"Profil : {p.get('profil_linkedin') or '—'} · zone : {zone.libelle} · {row['sites']} sites · "
            f"{row['apparus_depuis_archive']} apparus depuis le {date_courte(pr.archive_start)} · téléphone sur "
            f"{row['pct_sites_telephone']} des sites (préparation, ne pas annoncer en premier){licence}\n\n"
            "Quand le prospect répond « extrait » : `uv run prospection gratuit` sur sa zone, envoyer les 20 "
            "lignes, puis noter `prochaine_action` = envoyer extrait dans le suivi.\n\n"
            f"**Invitation ({len(inv)} caractères)**\n\n{inv}\n\n"
            f"**Après acceptation**\n\n{row['message']}\n\n**Relance (J+7, une seule)**\n\n{row['relance']}\n"
        )
    with (out / "messages-linkedin.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES_SORTIE, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)
    (out / "messages-linkedin.md").write_text(
        f"# Messages LinkedIn\n\nExtraction RPPS du {date_courte(pr.snapshot)}. "
        "À copier à la main ; noter chaque envoi et chaque refus dans le suivi des conversations.\n\n"
        + "\n---\n\n".join(blocs), encoding="utf-8")
    log.info("%d prospect(s) traité(s) -> %s", len(lignes), out)
    return out

"""Messages LinkedIn personnalisés pour les laboratoires (docs/script-conversations.md, §3).

Entrée : une liste de labos tenue à la main (``templates/labos-linkedin.example.csv``), jamais
moissonnée. Pour chaque labo, les chiffres de sa zone (sites distincts dans le rayon, apparus depuis
le début de l'archive, part de sites avec téléphone) sont calculés sur l'extraction RPPS courante.

Sortie : une invitation (≤ 300 caractères, limite de la note d'invitation LinkedIn), un message
après acceptation et une relance unique. Les messages sont **copiés à la main** : aucun envoi
automatique (les conditions d'utilisation de LinkedIn interdisent l'automatisation).
Discours recadré (v4.2) : la liste fraîche et complète d'abord, les contacts ne sont pas mis en avant.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import DATA_DIR
from .dedup import group_sites
from .export import date_courte
from .fichier import parse_zone, select_zone
from .perimetre import Perimetre, prepare

log = logging.getLogger(__name__)

LIMITE_INVITATION = 300
RAYON_DEFAUT = 40.0
COLONNES_ENTREE = ["prenom", "nom", "laboratoire", "code_postal", "commune", "profil_linkedin", "rayon_km",
                   "opposition"]
COLONNES_SORTIE = ["prenom", "nom", "laboratoire", "commune", "profil_linkedin", "rayon_km", "sites",
                   "apparus_depuis_archive", "pct_sites_telephone", "invitation", "nb_caracteres_invitation",
                   "message", "relance", "remarque"]


@dataclass
class ChiffresZone:
    sites: int
    apparus: int
    pct_telephone: float | None


def chiffres(pr: Perimetre, code_postal: str, rayon_km: float) -> ChiffresZone:
    select_zone(pr, parse_zone(rayon=f"{code_postal}:{rayon_km:g}"))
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
    return ChiffresZone(sites, apparus, round(100 * tel / sites, 1) if sites else None)


def _pct(v: float | None) -> str:
    return "—" if v is None else f"{v:.1f} %".replace(".", ",")


def invitation(lab: dict, z: ChiffresZone, km: float) -> str:
    variantes = [
        f"Bonjour {lab['prenom']}, je prépare un fichier des cabinets dentaires mis à jour chaque jour "
        f"(données officielles RPPS) : {z.sites} cabinets à {km:g} km de {lab['commune']}. J'aimerais comprendre "
        f"comment {lab['laboratoire']} trouve ses nouveaux cabinets. 20 minutes d'échange ?",
        f"Bonjour {lab['prenom']}, je prépare un fichier des cabinets dentaires mis à jour chaque jour "
        f"(RPPS) : {z.sites} cabinets à {km:g} km de chez vous. J'aimerais comprendre comment les labos "
        f"trouvent leurs nouveaux cabinets. 20 minutes d'échange ?",
    ]
    for v in variantes:
        if len(v) <= LIMITE_INVITATION:
            return v
    return variantes[-1][:LIMITE_INVITATION]


def message(lab: dict, z: ChiffresZone, km: float, archive_start: str) -> str:
    apparus = (f", dont {z.apparus} apparus dans nos données depuis le {date_courte(archive_start)}"
               if z.apparus else "")
    return (
        f"Merci {lab['prenom']} d'avoir accepté.\n\n"
        "Je construis un fichier des cabinets dentaires à partir des données officielles (RPPS – Annuaire "
        "Santé), archivées chaque jour : on voit quels cabinets apparaissent ou déménagent, avec leur adresse, "
        "leur type (individuel, groupe, société, centre de santé) et leur SIRET.\n\n"
        f"Dans un rayon de {km:g} km autour de {lab['commune']}, je compte {z.sites} cabinets distincts{apparus}.\n\n"
        f"Avant de le lancer, je cherche à comprendre comment les laboratoires comme {lab['laboratoire']} "
        "gagnent leurs nouveaux cabinets. Auriez-vous 20 minutes cette semaine ? En échange, je vous envoie "
        "un extrait de la liste de votre zone, sans engagement.\n\n"
        "J'ai trouvé votre profil professionnel sur LinkedIn. Si vous ne souhaitez pas être recontacté(e), "
        "dites-le-moi simplement : je n'insisterai pas."
    )


def relance(lab: dict) -> str:
    return (
        f"Bonjour {lab['prenom']}, une seule relance de ma part : je peux vous envoyer l'extrait des cabinets "
        f"dentaires autour de {lab['commune']} si cela vous intéresse, avec 20 minutes d'échange quand vous "
        "voulez. Sinon, pas de souci, je ne vous recontacterai pas."
    )


def lire_labos(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    manquantes = {"prenom", "laboratoire", "code_postal", "commune"} - set(rows[0] if rows else COLONNES_ENTREE)
    if manquantes:
        raise ValueError(f"Colonnes manquantes dans {path} : {', '.join(sorted(manquantes))}")
    return [{k: (v or "").strip() for k, v in r.items() if k} for r in rows]


def build(labos: Path, *, rayon_km: float = RAYON_DEFAUT, pr: Perimetre | None = None,
          out_dir: Path | None = None) -> Path:
    pr = pr or prepare()
    group_sites(pr.con)
    out = out_dir or DATA_DIR / "out" / "linkedin" / date.today().isoformat()
    out.mkdir(parents=True, exist_ok=True)
    lignes, blocs = [], []
    for lab in lire_labos(labos):
        if lab.get("opposition", "").lower() in ("oui", "o", "x", "1"):
            log.info("Ignoré (opposition) : %s", lab.get("laboratoire"))
            continue
        km = float((lab.get("rayon_km") or "").replace(",", ".") or rayon_km)
        base = {k: lab.get(k, "") for k in ("prenom", "nom", "laboratoire", "commune", "profil_linkedin")}
        try:
            z = chiffres(pr, lab["code_postal"], km)
        except (KeyError, ValueError) as exc:
            lignes.append({**base, "rayon_km": km, "remarque": f"non traité : {exc}"})
            continue
        inv = invitation(lab, z, km)
        row = {**base, "rayon_km": f"{km:g}", "sites": z.sites, "apparus_depuis_archive": z.apparus,
               "pct_sites_telephone": _pct(z.pct_telephone), "invitation": inv, "nb_caracteres_invitation": len(inv),
               "message": message(lab, z, km, pr.archive_start), "relance": relance(lab),
               "remarque": "zone sans cabinet : vérifier le code postal" if not z.sites else ""}
        lignes.append(row)
        blocs.append(
            f"## {lab['laboratoire']} — {lab['prenom']} {lab.get('nom', '')} ({lab['commune']})\n\n"
            f"Profil : {lab.get('profil_linkedin') or '—'} · {z.sites} sites à {km:g} km · "
            f"{z.apparus} apparus depuis le {date_courte(pr.archive_start)} · "
            f"téléphone sur {_pct(z.pct_telephone)} des sites (préparation, ne pas annoncer en premier)\n\n"
            f"**Invitation ({len(inv)} caractères)**\n\n{inv}\n\n"
            f"**Après acceptation**\n\n{row['message']}\n\n**Relance (J+7, une seule)**\n\n{row['relance']}\n"
        )
    with (out / "messages-linkedin.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, COLONNES_SORTIE, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(lignes)
    (out / "messages-linkedin.md").write_text(
        f"# Messages LinkedIn — laboratoires\n\nExtraction RPPS du {date_courte(pr.snapshot)}. "
        "À copier à la main ; noter chaque envoi et chaque refus dans le suivi des conversations.\n\n"
        + "\n---\n\n".join(blocs), encoding="utf-8")
    log.info("%d labo(s) traité(s) -> %s", len(lignes), out)
    return out

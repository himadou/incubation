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
from .fichier import Zone, parse_zone, select_zone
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
PRESENTATION = ("Je construis un fichier des cabinets dentaires à partir des données officielles (RPPS – Annuaire "
                "Santé), archivées chaque jour : on voit quels cabinets apparaissent ou déménagent, avec leur "
                "adresse, leur type (individuel, groupe, société, centre de santé) et leur SIRET.")


@dataclass
class ChiffresZone:
    sites: int
    apparus: int
    pct_telephone: float | None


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
    return ChiffresZone(sites, apparus, round(100 * tel / sites, 1) if sites else None)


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
        court = f"dans le {d[0]}" if len(d) == 1 else f"dans vos {len(d)} départements"
        long = (f"dans le département {d[0]}" if len(d) == 1
                else f"dans les départements {', '.join(d[:-1])} et {d[-1]}")
        return zone, court, long
    if z:
        zone = parse_zone(rayon=z)
    else:
        km = float((p.get("rayon_km") or "").replace(",", ".") or rayon_km)
        zone = parse_zone(rayon=f"{p.get('code_postal', '')}:{km:g}")
    lieu = p.get("commune") or zone.code_postal
    return zone, f"à {zone.rayon_km:g} km de {lieu}", f"dans un rayon de {zone.rayon_km:g} km autour de {lieu}"


# --- textes par segment -------------------------------------------------------------------------
# Chaque segment : (invitations, de la plus précise à la plus courte), question du message, relance.

def _invitations(seg: str, p: dict, n: str, court: str) -> list[str]:
    prenom, org = p["prenom"], p.get("entreprise") or ""
    debut = f"Bonjour {prenom}, je prépare un fichier des cabinets dentaires mis à jour chaque jour"
    if seg == "labo":
        return [f"{debut} (données officielles RPPS) : {n} cabinets {court}. J'aimerais comprendre comment {org} "
                "trouve ses nouveaux cabinets. 20 minutes d'échange ?",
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
    return [f"{debut} (données officielles RPPS). J'aimerais comprendre comment {org} constitue ses listes de "
            "cabinets pour ses clients du dentaire, et voir si un partenariat aurait du sens. 20 minutes ?",
            f"{debut} (RPPS). J'aimerais comprendre comment vous constituez vos listes de cabinets pour vos clients. "
            "20 minutes d'échange ?"]


def _question(seg: str, p: dict) -> str:
    org = p.get("entreprise") or "votre structure"
    if seg == "labo":
        return (f"Avant de le lancer, je cherche à comprendre comment les laboratoires comme {org} gagnent leurs "
                "nouveaux cabinets. Auriez-vous 20 minutes cette semaine ? En échange, je vous envoie un extrait "
                "de la liste de votre zone, sans engagement.")
    if seg == "agent":
        return ("Avant de le lancer, je cherche à comprendre comment les commerciaux du dentaire repèrent les "
                "nouveaux cabinets et préparent leurs tournées : avec quelles listes, en combien de temps, et qui "
                "les paie. Auriez-vous 20 minutes cette semaine ? En échange, je vous envoie un extrait de la "
                "liste de votre secteur, sans engagement.")
    if seg in ("freelance", "prestataire RDV"):
        return ("Avant de le lancer, je cherche à comprendre comment vous constituez la liste des cabinets à "
                "contacter pour une mission : vos sources, le temps que cela vous prend, et si la liste est "
                "facturée à votre client. Auriez-vous 20 minutes cette semaine ? En échange, je vous envoie un "
                "extrait de la liste de la zone de votre choix, sans engagement.")
    return (f"Je cherche à comprendre comment {org} constitue les listes de cabinets pour ses clients du dentaire "
            "(laboratoires, fabricants, prestataires), et si un fichier mis à jour chaque jour, utilisable pour "
            "plusieurs clients, aurait sa place chez vous. Auriez-vous 20 minutes pour en parler ? Je peux vous "
            "envoyer un extrait de la zone de votre choix, sans engagement.")


def invitation(seg: str, p: dict, z: ChiffresZone, court: str) -> str:
    variantes = _invitations(seg, p, _n(z.sites), court)
    for v in variantes:
        if len(v) <= LIMITE_INVITATION:
            return v
    return variantes[-1][:LIMITE_INVITATION]


def message(seg: str, p: dict, z: ChiffresZone, long: str, archive_start: str) -> str:
    s_ = "s" if z.apparus > 1 else ""
    apparus = (f", dont {_n(z.apparus)} apparu{s_} dans nos données depuis le {date_courte(archive_start)}"
               if z.apparus else "")
    chiffre = f"{long[:1].upper()}{long[1:]}, je compte {_n(z.sites)} cabinets distincts{apparus}."
    return (f"Merci {p['prenom']} d'avoir accepté.\n\n{PRESENTATION}\n\n{chiffre}\n\n{_question(seg, p)}\n\n"
            f"{SOURCE} {REFUS}")


def relance(seg: str, p: dict, long: str) -> str:
    quoi = "un partenariat" if seg == "agence" else "20 minutes d'échange"
    return (f"Bonjour {p['prenom']}, une seule relance de ma part : je peux vous envoyer l'extrait des cabinets "
            f"dentaires {long} si cela vous intéresse, et {quoi} quand vous voulez. Sinon, pas de souci, je ne "
            "vous recontacterai pas.")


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
        seg = p["segment"]
        base = {k: p.get(k, "") for k in ("segment", "prenom", "nom", "entreprise", "profil_linkedin")}
        if seg not in SEGMENTS:
            lignes.append({**base, "remarque": f"non traité : segment inconnu ({', '.join(SEGMENTS)})"})
            continue
        try:
            zone, court, long = zone_de(p, rayon_km)
            z = chiffres(pr, zone)
        except (KeyError, ValueError) as exc:
            lignes.append({**base, "zone": p.get("zone") or p.get("code_postal"), "remarque": f"non traité : {exc}"})
            continue
        inv = invitation(seg, p, z, court)
        row = {**base, "zone": zone.libelle, "sites": z.sites, "apparus_depuis_archive": z.apparus,
               "pct_sites_telephone": _pct(z.pct_telephone), "invitation": inv,
               "nb_caracteres_invitation": len(inv), "message": message(seg, p, z, long, pr.archive_start),
               "relance": relance(seg, p, long),
               "remarque": "zone sans cabinet : vérifier la zone" if not z.sites else ""}
        lignes.append(row)
        licence = ("\n\nÀ poser en conversation : utiliserait-il le fichier pour plusieurs clients ? "
                   "(licence multi-clients, sur devis)" if seg in ("prestataire RDV", "agence", "freelance") else "")
        blocs.append(
            f"## [{seg}] {p.get('entreprise') or '—'} — {p['prenom']} {p.get('nom', '')}\n\n"
            f"Profil : {p.get('profil_linkedin') or '—'} · zone : {zone.libelle} · {z.sites} sites · "
            f"{z.apparus} apparus depuis le {date_courte(pr.archive_start)} · téléphone sur "
            f"{_pct(z.pct_telephone)} des sites (préparation, ne pas annoncer en premier){licence}\n\n"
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

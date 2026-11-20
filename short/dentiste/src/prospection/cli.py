"""Point d'entrée : ``prospection archive [--source ...]``."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import RAW_DIR
from .archive import disk_free_gb
from .ingest import bodacc, finess, rpps

log = logging.getLogger("prospection")
MIN_FREE_GB = 5.0


def cmd_archive(args: argparse.Namespace) -> int:
    free = disk_free_gb(RAW_DIR)
    if free < MIN_FREE_GB:
        log.error("Espace disque insuffisant : %.1f Go libres (minimum %.0f)", free, MIN_FREE_GB)
        return 1

    jobs = {
        "rpps": lambda: rpps.archive(
            rpps.DEFAULT_FILES + (("dipl-autexerc.txt",) if args.with_diplomes else ()),
            force=args.force,
        ),
        "finess": lambda: finess.archive(force=args.force),
        "bodacc": lambda: bodacc.archive(args.bodacc_days, force=args.force)
        + bodacc.archive_months(args.bodacc_months, force=args.force),
    }
    sources = list(jobs) if args.source == "all" else [args.source]
    failed = False
    for source in sources:
        try:
            records = jobs[source]()
        except Exception:
            log.exception("%s : échec de l'archivage", source)
            failed = True
            continue
        if not records:
            log.info("%s : déjà à jour", source)
        for r in records:
            log.info("%s : %s archivé (%.1f Mo, amont %s)", source, r.name, r.bytes / 1e6, r.upstream_modified)
    return 1 if failed else 0


def cmd_phase1(args: argparse.Namespace) -> int:
    from . import phase1

    r = phase1.run([d.strip().upper() for d in args.depts.split(",")], months=args.months)
    log.info("Fichiers : %s", r["out"])
    log.info("Note : plans/phase1-results.md")
    return 0


def cmd_pack(args: argparse.Namespace) -> int:
    from . import pack

    out = pack.build(Path(args.labo), docx=not args.no_docx)
    log.info("Pack : %s", out)
    return 0


def cmd_gratuit(args: argparse.Namespace) -> int:
    from . import vente

    out = vente.gratuit(args.dept.upper(), demo=args.demo)
    log.info("Offre gratuite : %s", out)
    return 0


def cmd_devis(args: argparse.Namespace) -> int:
    from . import vente

    out = vente.devis(Path(args.labo), args.numero, ouverture=args.ouverture, suivi=not args.sans_suivi)
    log.info("Devis : %s", out)
    return 0


def cmd_fiche_offre(args: argparse.Namespace) -> int:
    from . import vente

    log.info("Fiche d'offre : %s", vente.fiche_offre())
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prospection")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("archive", help="Archiver les extractions RPPS, FINESS et BODACC")
    p.add_argument("--source", choices=["all", "rpps", "finess", "bodacc"], default="all")
    p.add_argument("--bodacc-days", type=int, default=7, help="jours de parution BODACC à couvrir")
    p.add_argument("--bodacc-months", type=int, default=24, help="mois d'historique BODACC à couvrir")
    p.add_argument("--with-diplomes", action="store_true", help="archiver aussi le fichier diplômes (280 Mo)")
    p.add_argument("--force", action="store_true", help="retélécharger même si déjà archivé")
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("phase1", help="Test des données sur les départements test (stock, flux, nouveaux)")
    p.add_argument("--depts", default="69,21,23", help="départements séparés par des virgules")
    p.add_argument("--months", type=int, default=24, help="fenêtre BODACC en mois complets")
    p.set_defaults(func=cmd_phase1)

    p = sub.add_parser("pack", help="Pack de lancement d'un laboratoire (P1 à P5)")
    p.add_argument("labo", help="chemin du labo.toml (ex. data/clients/<slug>/labo.toml)")
    p.add_argument("--no-docx", action="store_true", help="ne pas générer les versions DOCX (LibreOffice)")
    p.set_defaults(func=cmd_pack)

    p = sub.add_parser("gratuit", help="Offre gratuite : nouveaux praticiens d'un département + kit modèle")
    p.add_argument("--dept", required=True)
    p.add_argument("--demo", action="store_true", help="autoriser sans comparaison (liste qualifiée complète)")
    p.set_defaults(func=cmd_gratuit)

    p = sub.add_parser("devis", help="Devis (P6) pour un laboratoire")
    p.add_argument("labo", help="chemin du labo.toml")
    p.add_argument("--numero", required=True, help="ex. D2026-001")
    p.add_argument("--ouverture", action="store_true", help="prix d'ouverture (10 premiers labos)")
    p.add_argument("--sans-suivi", action="store_true", help="ne pas inclure l'option de suivi mensuel")
    p.set_defaults(func=cmd_devis)

    p = sub.add_parser("fiche-offre", help="Fiche d'offre d'une page (PDF)")
    p.set_defaults(func=cmd_fiche_offre)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    for noisy in ("httpx", "weasyprint", "fontTools"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    try:
        return args.func(args)
    except (RuntimeError, FileNotFoundError, KeyError, ValueError) as exc:
        log.error("%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())

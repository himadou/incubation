"""Point d'entrée en ligne de commande : ``prospection <commande>`` (voir README)."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from . import PROJECT_ROOT, RAW_DIR
from .archive import disk_free_gb
from .ingest import ameli, bodacc, contexte, finess, rpps, sirene_flux, sirene_stock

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
            force=args.force, subset=args.subset,
        ),
        "finess": lambda: finess.archive(force=args.force),
        "finess-structures": lambda: finess.archive_structures(force=args.force),
        "ameli": lambda: ameli.archive(force=args.force),
        "sirene-stock": lambda: sirene_stock.archive(force=args.force),
        "contexte": lambda: contexte.archive(force=args.force),
        "sirene-flux": lambda: sirene_flux.archive(force=args.force),
        "bodacc-labos": lambda: bodacc.archive_labos(_sirens_labos()),
        "sirene-flux-labos": lambda: sirene_flux.archive(force=args.force, flux="sirene-flux-labos"),
        "bodacc": lambda: bodacc.archive(args.bodacc_days, force=args.force)
        + bodacc.archive_months(args.bodacc_months, force=args.force),
    }
    # le stock Sirene (≈ 3 Go à télécharger chaque mois) ne part que sur demande explicite ; l'ancienne extraction
    # FINESS (semestrielle) aussi : plus rien ne la lit depuis R6.5
    sources = [s for s in jobs if s not in ("sirene-stock", "finess")] if args.source == "all" else [args.source]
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


def cmd_mesure_signaux(args: argparse.Namespace) -> int:
    from datetime import date

    from . import mesure_signaux

    du = date.fromisoformat(args.du) if args.du else date(2026, 11, 20)
    au = date.fromisoformat(args.au) if args.au else date(2026, 12, 19)
    log.info("Mesure des signaux : %s", mesure_signaux.ecrire(mesure_signaux.calculer(du, au)))
    return 0


def cmd_fraicheur(args: argparse.Namespace) -> int:
    from . import fraicheur

    lignes = fraicheur.etat()
    for x in lignes:
        quand = f"{x['derniere']} ({x['age_jours']} j)" if x["derniere"] else "aucune copie"
        drapeau = {"a_jour": "ok", "en_retard": "EN RETARD", "absente": "ABSENTE"}[x["statut"]]
        print(f"{drapeau:10} {x['libelle']:55} {quand:20} alerte au-delà de {x['alerte_jours']} j")
    return 1 if args.strict and any(x["statut"] != "a_jour" and x["automatique"] for x in lignes) else 0


def _sirens_labos() -> list[str]:
    from . import labos, store

    con = store.connect()
    try:
        return labos.sirens_societes(con)
    finally:
        con.close()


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


def cmd_apercu_extraits(args: argparse.Namespace) -> int:
    """Aperçu de l'extrait de chaque prospect (base SQLite), pour vérifier avant tout envoi."""
    from . import store, taches

    con = store.connect()
    lignes = [dict(r) for r in con.execute("SELECT * FROM prospect ORDER BY id")]
    if args.prospect:
        lignes = [p for p in lignes if p["id"] in args.prospect]
    erreurs = 0
    for p in lignes:
        nom = p["entreprise"] or f"{p['prenom'] or ''} {p['nom'] or ''}".strip() or f"prospect {p['id']}"
        if p["opposition"]:
            log.info("Prospect %s (%s) : refus d'être recontacté, ignoré", p["id"], nom)
            continue
        params = {**taches.zone_prospect(p), "apercu": True, "prospect_id": p["id"], "docx": False,
                  "reseau": not args.sans_reseau, "siret": not args.sans_siret}
        try:
            r = taches.extrait(params, lambda _t: None)
        except (taches.ParametreInvalide, ValueError) as exc:
            erreurs += 1
            log.error("Prospect %s (%s) : zone invalide (%s)", p["id"], nom, exc)
            continue
        log.info("Prospect %s (%s) : %s", p["id"], nom, r["dossier"])
    return 1 if erreurs else 0


def cmd_gratuit(args: argparse.Namespace) -> int:
    from . import conformite, fichier, vente

    if not args.apercu:
        log.error("Extrait gratuit %s. Pour vérifier le contenu sans l'envoyer : --apercu", conformite.SUSPENDU)
        return 2
    zone = fichier.parse_zone(args.dept or args.depts, args.rayon)
    out = vente.gratuit(zone, network=not args.sans_reseau, siret=not args.sans_siret, docx=not args.no_docx,
                        apercu=True)
    log.info("Aperçu de l'extrait (ne pas envoyer) : %s", out)
    return 0


def cmd_devis_fichier(args: argparse.Namespace) -> int:
    from . import fichier, vente

    zone = fichier.parse_zone(args.depts, args.rayon)
    out = vente.devis_fichier(Path(args.client), args.numero, zone, abonnement=args.abonnement,
                              alerte_rapide=args.alerte_rapide, sites=args.sites)
    log.info("Devis : %s", out)
    return 0


def cmd_suivi_conversations(args: argparse.Namespace) -> int:
    from . import conversations

    if args.vierge:
        try:
            out = conversations.build(Path(args.sortie) if args.sortie else None, force=args.force)
        except FileExistsError as exc:
            log.error("%s", exc)
            return 1
    else:
        out = conversations.exporter(path=Path(args.sortie) if args.sortie else None)
    log.info("Suivi des conversations : %s", out)
    return 0


def cmd_messages_linkedin(args: argparse.Namespace) -> int:
    from . import linkedin

    out = linkedin.build(Path(args.labos), rayon_km=args.rayon)
    log.info("Messages LinkedIn : %s", out)
    return 0


def cmd_relances_courriel(args: argparse.Namespace) -> int:
    from . import relances

    try:
        out = relances.build(Path(args.suivi) if args.suivi else None)
    except FileNotFoundError as exc:
        log.error("%s", exc)
        return 1
    log.info("Relances par courriel : %s", out)
    return 0


def cmd_relances_telephone(args: argparse.Namespace) -> int:
    from . import appels

    try:
        out = appels.build(Path(args.suivi) if args.suivi else None)
    except FileNotFoundError as exc:
        log.error("%s", exc)
        return 1
    log.info("Relances par téléphone : %s", out)
    return 0


def cmd_relances_sms(args: argparse.Namespace) -> int:
    from . import sms

    try:
        out = sms.build(Path(args.suivi) if args.suivi else None)
    except FileNotFoundError as exc:
        log.error("%s", exc)
        return 1
    log.info("Relances par SMS : %s", out)
    return 0


def cmd_contenus(args: argparse.Namespace) -> int:
    from . import contenus

    log.info("Contenus C1–C3 : %s", contenus.build(docx=not args.no_docx))
    return 0


def cmd_devis(args: argparse.Namespace) -> int:
    from . import vente

    out = vente.devis(Path(args.labo), args.numero, ouverture=args.ouverture, suivi=not args.sans_suivi)
    log.info("Devis : %s", out)
    return 0


def cmd_fichier(args: argparse.Namespace) -> int:
    from . import conformite, fichier

    if not args.apercu:
        log.error("Fichier client %s. Pour vérifier le contenu sans l'envoyer : --apercu", conformite.PAR_COMMANDE)
        return 2
    zone = fichier.parse_zone(args.depts, args.rayon)
    out, stats = fichier.build(
        zone, periode=fichier.parse_periode(args.periode), commande=args.commande,
        opposition=Path(args.opposition) if args.opposition else None,
        network=not args.sans_reseau, siret=not args.sans_siret, apercu=True,
    )
    from . import vente

    palier, prix = vente.palier(stats["sites"])
    log.info("%d structures, %d sites distincts (palier %s : %s € HT) ; %d retirée(s) par opposition",
             stats["structures"], stats["sites"], palier, prix, stats["retirees_opposition"])
    log.info("Fichier : %s", out)
    return 0


def cmd_mesure(args: argparse.Namespace) -> int:
    from . import mesure

    depts = [d.strip().upper() for d in args.depts.split(",") if d.strip()]
    note = mesure.run_mesure(depts, network=not args.sans_reseau, siret=not args.sans_siret)
    log.info("Note : %s", note)
    return 0


def cmd_mesure_classification(args: argparse.Namespace) -> int:
    from . import mesure_classification

    log.info("Note : %s", mesure_classification.run())
    return 0


def cmd_evaluer_mouvements(args: argparse.Namespace) -> int:
    from . import evaluation

    try:
        for p in evaluation.run(prepare=args.preparer, fige=args.figer, bilan_=args.bilan, departs=args.departs, neufs=args.neufs):
            log.info("Écrit : %s", p)
    except (ValueError, FileExistsError) as e:
        log.error("%s", e)
        return 1
    return 0


def cmd_mesure_ameli(args: argparse.Namespace) -> int:
    from . import evaluation, recoupement

    ms = evaluation.lire_mouvements()
    try:
        log.info("Écrit : %s", recoupement.mesurer(ms))
        if args.arrivees:
            log.info("Écrit : %s", recoupement.preparer_arrivees(ms))
    except (FileNotFoundError, FileExistsError) as e:
        log.error("%s", e)
        return 1
    return 0


def cmd_ban(args: argparse.Namespace) -> int:
    from . import ban, taches

    n = taches.ban({}, lambda texte: log.info("%s", texte))
    log.info("BAN : %d adresse(s) géocodée(s) (%d trouvée(s), %d introuvable(s)), %d déjà en cache -> %s",
             n["demandees"], n["trouvees"], n["introuvables"], n["deja"], ban.fichier())
    return 0


def cmd_rattachement(args: argparse.Namespace) -> int:
    from . import rattachement

    r = rattachement.executer(args.jour, reseau=args.reseau)
    log.info("Rattachement (RPPS %s, Sirene %s) : %s cabinets de groupe, A %s, B %s (douteux %s), C %s, N %s ; "
             "méthode stricte %s", r["jour"], r["stock"], r["groupes"], r["A"], r["B"], r["douteux"], r["C"], r["N"],
             r["strict"])
    log.info("Rapport : %s", r["rapport"])
    if r["verification"]:
        log.info("À vérifier à la main : %s", " + ".join(r["verification"]))
    return 0


def cmd_sirene(args: argparse.Namespace) -> int:
    from . import sirene, taches

    n = taches.sirene({}, lambda texte: log.info("%s", texte))
    log.info("Sirene : %d SIRET cherché(s) (%d trouvé(s), %d introuvable(s)), %d déjà en cache -> %s",
             n["demandes"], n["trouves"], n["introuvables"], n["deja"], sirene.dossier())
    return 0


def cmd_a_completer(args: argparse.Namespace) -> int:
    from . import completer, fichier

    if args.importer:
        n, refus = completer.importer(Path(args.importer), auteur=args.auteur)
        log.info("%d ligne(s) ajoutée(s) à data/contacts-manuels.csv ; %d refusée(s)", n, len(refus))
        return 1 if refus else 0
    if args.mouvements:
        path, stats = completer.ecrire_mouvements()
        log.info("Lignes de « À faire » sans téléphone : %s", stats)
        log.info("À vérifier à la main : %s (+ guide HTML)", path)
        return 0
    elif args.national:
        path = completer.ecrire(None, centres=args.centres, network=args.reseau)
    elif args.depts or args.rayon:
        path = completer.ecrire(fichier.parse_zone(args.depts, args.rayon), centres=args.centres,
                                network=not args.sans_reseau)
    else:
        log.error("Indiquer --national, --depts, --rayon ou --importer")
        return 2
    log.info("Sites à vérifier à la main : %s (+ CSV)", path)
    return 0


def cmd_presentation(args: argparse.Namespace) -> int:
    from . import presentation

    try:
        commune = args.commune or presentation.commune_du_code_postal(args.code_postal)
        dossier = presentation.preparer(commune, args.rayon, code_postal=args.code_postal)
    except ValueError as e:
        log.error("%s", e)
        return 2
    log.info("Dossier de présentation (rien n'est envoyé) : %s", dossier)
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    from . import conformite, demo, presentation

    try:
        commune = args.commune or presentation.commune_du_code_postal(args.code_postal)
        o = demo.preparer(commune, args.rayon, prospect=args.prospect, code_postal=args.code_postal)
    except (ValueError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    c = o["chiffres"]
    log.info("Dossier de démonstration (rien n'est envoyé) : %s", o["dossier"])
    log.info("%s : %d signaux (%d avec téléphone), %d alertes concurrents, %s structures au fichier de zone", c["nom"],
             c["signaux"], c["avec_telephone"], c["alertes"], c["cabinets"] if c["cabinets"] is not None else "—")
    return 0


def cmd_signaux(args: argparse.Namespace) -> int:
    from datetime import date as _date

    from . import conformite, export_signaux

    try:
        cfg = export_signaux.ConfigSignaux(
            commune=args.commune, rayon_km=args.rayon, departement=args.depts.split(",") if args.depts else None,
            du=_date.fromisoformat(args.du) if args.du else None, au=_date.fromisoformat(args.au) if args.au else None,
            profil=args.profil, client=args.client, commande=args.commande, sans_nom=args.sans_nom)
        if cfg.client:          # R4.7 : livraison à un client inscrite au journal
            from . import store

            con = store.connect()
            try:
                p, eid = export_signaux.livrer(cfg, con)
            finally:
                con.close()
            log.info("Livraison %s inscrite au journal (une ligne par signal)", eid)
        else:
            p = export_signaux.exporter(cfg)
    except (ValueError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    log.info("Signaux (profil %s) : %s", cfg.profil, p)
    return 0


def cmd_tournees(args: argparse.Namespace) -> int:
    from . import conformite, presentation, store, tournees

    try:
        commune = args.commune or presentation.commune_du_code_postal(args.code_postal)
        cfg = tournees.ConfigTournees(commune, args.rayon, visites_par_tournee=args.visites,
                                      cible="tous" if args.tous else "prioritaires", client=args.client,
                                      commande=args.commande)
        con = store.connect() if args.client else None
        try:
            o = tournees.produire(cfg, con=con)
        finally:
            if con is not None:
                con.close()
    except (ValueError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    log.info("%s : %d visites en %d tournée(s) (%d autres cabinets) -> %s", o["zone"], o["visites"], o["tournees"],
             o["hors_plan"], o["classeur"])
    return 0


def cmd_page_information(args: argparse.Namespace) -> int:
    from . import conformite, information, obligations

    try:
        o = information.produire()
    except (OSError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    log.info("Page d'information et déclaration data.gouv.fr (rien n'est publié) : %s", o["dossier"])
    if not obligations.url_page():
        log.info("Après publication, mettre l'adresse dans data/vendeur.toml [bon_usage] url : cela active D18 "
                 "(cabinets individuels et de groupe livrés avec le nom d'exercice de leurs praticiens)")
    return 0


def cmd_newsletter(args: argparse.Namespace) -> int:
    from contextlib import closing
    from pathlib import Path

    from . import conformite, newsletter, store

    try:
        if args.flash:
            if not args.texte:
                log.error("un flash a un texte : --texte FICHIER")
                return 2
            o = newsletter.flash(args.flash, Path(args.texte).read_text(encoding="utf-8"))
            log.info("Flash (brouillon, rien n'est envoyé) : %s", o["html"])
            return 0
        with closing(store.connect()) as con:
            o = newsletter.produire(args.mois, con=con)
    except (ValueError, OSError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    n = o["newsletter"]
    log.info("Newsletter de %s (brouillon, rien n'est envoyé) : %s", n["nom_mois"], o["html"])
    if not n["textes"]["complet"]:
        log.info("Textes à rédiger dans %s : voir %s", n["textes"]["fichier"], o["lisezmoi"])
    return 0


def cmd_concurrents(args: argparse.Namespace) -> int:
    from datetime import date as _date

    from . import concurrents, conformite, store

    con = store.connect()
    try:
        cfg = concurrents.ConfigConcurrents(
            commune=args.commune, rayon_km=args.rayon, departement=args.depts.split(",") if args.depts else None,
            du=_date.fromisoformat(args.du) if args.du else None, au=_date.fromisoformat(args.au) if args.au else None,
            exclure_siren=args.exclure_siren, client=args.client, commande=args.commande)
        if cfg.client:
            p, eid = concurrents.livrer(cfg, con)
            log.info("Livraison %s inscrite au journal (une ligne par alerte)", eid)
        else:
            p = concurrents.exporter(cfg, con)
    except (ValueError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    finally:
        con.close()
    log.info("Alertes concurrents : %s", p)
    return 0


def cmd_portrait(args: argparse.Namespace) -> int:
    from . import fichier, portrait, presentation

    try:
        if args.depts:
            z = portrait.ZonePortrait(departements=tuple(fichier.parse_zone(args.depts).departements))
        else:
            z = portrait.ZonePortrait(args.commune or presentation.commune_du_code_postal(args.code_postal), args.rayon)
        p = portrait.calculer(z)
    except ValueError as e:
        log.error("%s", e)
        return 2
    log.info("Portrait de zone (comptes seulement, seuil %d) : %s", p["seuil"], portrait.ecrire_pdf(p))
    return 0


def cmd_rapport_zone(args: argparse.Namespace) -> int:
    from contextlib import closing

    from . import DATA_DIR, conformite, rapport_zone, store

    try:
        z = rapport_zone.zone_de(commune=args.commune, code_postal=args.code_postal, rayon_km=args.rayon,
                                 departements=args.depts.split(",") if args.depts else None)
        if args.client:
            with closing(store.connect()) as con:
                opp = store.exporter_oppositions(con, DATA_DIR / "cache" / "opposition-base-cli.csv")
                o = rapport_zone.produire(z, args.mois, client=args.client, commande=args.commande, con=con,
                                          oppositions=[opp])
        else:
            with closing(store.connect()) as con:
                o = rapport_zone.produire(z, args.mois, labos=con)
    except (ValueError, conformite.LivraisonRefusee) as e:
        log.error("%s", e)
        return 2
    r = o["rapport"]
    log.info("Rapport de zone %s, %s : %d signal(s) de structure", r["zone"], r["nom_mois"], r["signaux"]["total"])
    for f in (o["pdf"], o["xlsx"], o["signaux"]):
        if f:
            log.info("  %s", f)
    if o["envoi_id"]:
        log.info("Signaux inscrits au journal des livraisons (envoi %s)", o["envoi_id"])
    return 0


def cmd_sous_traitance(args: argparse.Namespace) -> int:
    from . import sous_traitance as st

    try:
        if args.action == "purger":
            log.info("Espaces supprimés : %s", ", ".join(st.purger()) or "aucun")
            return 0
        if not args.client:
            log.error("--client est obligatoire")
            return 2
        if args.action == "importer":
            if not args.fichier:
                log.error("indiquer le fichier de la liste du labo")
                return 2
            e = st.importer(args.client, Path(args.fichier), conservation_jours=args.conservation_jours,
                            abonnement=args.abonnement)
            log.info("Liste importée dans %s (suppression le %s)", e.dossier, e.supprimer_le)
        elif args.action == "auditer":
            r = st.auditer(args.client)
            log.info("Audit : %s lignes, %s retrouvées (%s) ; %s + %s", r["lignes"], r["retrouves"],
                     ", ".join(f"{k} {v}" for k, v in r["par_statut"].items() if v), r["classeur"], r["guide"])
        elif args.action == "veiller":
            r = st.veiller(args.client)
            log.info("Veille : %s clients suivis, %s alerte(s)%s", r["suivis"], len(r["alertes"]),
                     f" : {r['classeur']}" if r["classeur"] else "")
        elif args.action == "clore":
            e = st.clore(args.client)
            log.info("Espace clos%s", " (abonnement : liste et suivi gardés)" if e.abonnement else " : liste supprimée")
        elif args.action == "contrat":
            p = st.contrat(args.client, labo={"nom": args.labo_nom or "[Nom du laboratoire]", "siret": args.labo_siret,
                                              "adresse": None}, formule=args.formule)
            log.info("Modèle de contrat art. 28 (non relu par un avocat, à relire avant signature) : %s", p)
    except (ValueError, FileNotFoundError, PermissionError) as e:
        log.error("%s", e)
        return 2
    return 0


def cmd_fiche_offre(args: argparse.Namespace) -> int:
    from . import vente

    log.info("Fiche d'offre : %s", vente.fiche_offre())
    return 0


def cmd_api(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run("prospection.api.app:app", host=args.host, port=args.port, reload=args.reload)
    return 0


def cmd_worker(args: argparse.Namespace) -> int:
    from . import worker

    worker.run(intervalle_h=args.intervalle_h, une_fois=args.une_fois, archiver=not args.sans_archive)
    return 0


def cmd_openapi(args: argparse.Namespace) -> int:
    import json

    from .api import create_app

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(create_app().openapi(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    log.info("Contrat OpenAPI : %s", args.out)
    return 0


def cmd_historique_export(args: argparse.Namespace) -> int:
    from pydantic import ValidationError

    from . import DATA_DIR, export_mouvements, profils, store

    def liste(x: str | None) -> list[str] | None:
        return [v.strip() for v in x.split(",") if v.strip()] if x is not None else None

    try:
        config = export_mouvements.ConfigExport(
            version=args.version, code_commune=None if args.france else args.commune, rayon_km=args.rayon, du=args.du,
            au=args.au, departement=liste(args.depts), categorie=liste(args.evenements), sous_type=liste(args.sous_types),
            administratif=args.administratif, a_faire=not args.sans_a_faire, guide=not args.sans_guide,
            profil=args.profil, colonnes_a_faire=liste(args.colonnes_a_faire), colonnes_detail=liste(args.colonnes_detail),
            apercu=args.apercu)
    except ValidationError as exc:
        raise ValueError(" ; ".join(f"{'.'.join(map(str, e['loc']))} {e['msg']}".strip() for e in exc.errors())) from exc
    # les oppositions saisies dans l'interface sont dans la base : sans elles, une personne opposée serait livrée
    con = store.connect()
    try:
        base = store.exporter_oppositions(con, DATA_DIR / "cache" / "opposition-base-cli.csv")
        profil = profils.trouver(con, config.nom_profil, version=config.version)
    except profils.ProfilInconnu as exc:
        raise ValueError(str(exc)) from exc
    finally:
        con.close()
    from . import conformite

    if config.version == "client" and not args.apercu:
        log.error("Version client de l'export %s. Version interne (auteur seul) : --version interne ; pour vérifier la "
                  "version client sans l'envoyer : --apercu", conformite.SUSPENDU_R4)
        return 2
    log.info("Export de l'historique : %s", export_mouvements.exporter(config, profil=profil, oppositions=[base]))
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    from . import importer

    b = importer.run(suivi=Path(args.suivi) if args.suivi else None)
    log.info("Prospects : %d créés, %d mis à jour ; conversations : %d créées, %d mises à jour",
             b.prospects_crees, b.prospects_maj, b.conversations_creees, b.conversations_maj)
    return 0


def _afficher_stats(st: dict) -> None:
    log.info("Labos présents : %d (certains IDCC 0993 : %d ; probables NAF + nom : %d ; à revoir : %d ; "
             "groupes écartés : %d)", st["labos"], st["certains"], st["probables"], st["a_revoir"], st["groupes"])
    log.info("Opposition à la diffusion commerciale : %d (exclus de la page) ; cœur de cible (certains, 3 à 9 "
             "salariés, diffusibles) : %d ; certains créés depuis 2022 : %d",
             st["opposition"], st["coeur_de_cible"], st["crees_depuis_2022"])
    log.info("Tranches d'effectif des labos certains : %s", st["tranches_certains"])
    log.info("Établissements présents : %d, dont %d placés par Sirene et %d sans coordonnées",
             st["etablissements"], st["coordonnees_sirene"], st["sans_coordonnees"])


def cmd_labos(args: argparse.Namespace) -> int:
    from . import labos, store

    con = store.connect()
    depts = [d.strip().upper() for d in args.departements.split(",")] if args.departements else None
    if args.action == "import":
        if not depts and not args.tout_france:
            raise ValueError("préciser --departements 21,69 ou --tout-france")
        bilan = labos.importer(con, departements=None if args.tout_france else depts, progres=log.info)
        log.info("Import n° %d : %d entreprises, %d requêtes ; changements %s", bilan["import_id"],
                 bilan["entreprises"], bilan["requetes"], bilan["changements"])
        for k, v in bilan["verifications"].items():
            log.info("Vérification %s : %s", k, v)
    st = labos.stats(con, departements=depts)
    _afficher_stats(st)
    d = labos.dernier_import(con)
    if d:
        log.info("Source : %s, données du %s (import n° %d, %s)", labos.SOURCE_LIBELLE, d["fin"][:10], d["id"],
                 d["perimetre"])
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="prospection")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("archive", help="Archiver les extractions RPPS, FINESS, BODACC, Ameli et "
                       "les sources de contexte du rapport de zone (zonage ARS, CNAM, DREES)")
    p.add_argument("--source", choices=["all", "rpps", "finess", "finess-structures", "bodacc", "ameli", "sirene-stock",
                                        "contexte", "sirene-flux", "bodacc-labos",
                                        "sirene-flux-labos"],
                   default="all")
    p.add_argument("--bodacc-days", type=int, default=7, help="jours de parution BODACC à couvrir")
    p.add_argument("--bodacc-months", type=int, default=24, help="mois d'historique BODACC à couvrir")
    p.add_argument("--with-diplomes", action="store_true", help="archiver aussi le fichier diplômes (280 Mo)")
    p.add_argument("--subset", choices=["dentistes"], default=None,
                   help="RPPS : ne garder que les chirurgiens-dentistes (sauf 1re extraction du mois, complète)")
    p.add_argument("--force", action="store_true", help="retélécharger même si déjà archivé")
    p.set_defaults(func=cmd_archive)

    p = sub.add_parser("mesure-signaux", help="Signaux par mois en France, par source et fiabilité (R6.6) -> "
                                              "plans/mesure-signaux.md")
    p.add_argument("--du", help="début du mois mesuré (AAAA-MM-JJ, défaut 2026-11-20)")
    p.add_argument("--au", help="fin du mois mesuré (AAAA-MM-JJ, défaut 2026-12-19)")
    p.set_defaults(func=cmd_mesure_signaux)

    p = sub.add_parser("fraicheur", help="Fraîcheur des sources archivées : dernière copie et retard (R6.5)")
    p.add_argument("--strict", action="store_true", help="code de sortie 1 si une source archivée par le worker est "
                                                         "en retard ou absente")
    p.set_defaults(func=cmd_fraicheur)

    p = sub.add_parser("phase1", help="(legacy v2) Test des données sur les départements test (stock, flux, nouveaux)")
    p.add_argument("--depts", default="69,21,23", help="départements séparés par des virgules")
    p.add_argument("--months", type=int, default=24, help="fenêtre BODACC en mois complets")
    p.set_defaults(func=cmd_phase1)

    p = sub.add_parser("pack", help="(legacy v2) Pack de lancement d'un laboratoire (P1 à P5)")
    p.add_argument("labo", help="chemin du labo.toml (ex. data/clients/<slug>/labo.toml)")
    p.add_argument("--no-docx", action="store_true", help="ne pas générer les versions DOCX (LibreOffice)")
    p.set_defaults(func=cmd_pack)

    p = sub.add_parser("gratuit", help="Extrait gratuit de 20 lignes : suspendu (v5.3), seul --apercu reste")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--dept", help="un département (ex. 21)")
    g.add_argument("--depts", help="départements séparés par des virgules")
    g.add_argument("--rayon", help="CODE_POSTAL:KM (ex. 21000:40)")
    p.add_argument("--sans-reseau", action="store_true", help="aucun appel réseau (caches seulement)")
    p.add_argument("--sans-siret", action="store_true", help="ne pas chercher les SIRET manquants")
    p.add_argument("--no-docx", action="store_true", help="ne pas générer la version DOCX du courrier")
    p.add_argument("--apercu", action="store_true", help="aperçu de vérification, marqué « NE PAS ENVOYER »")
    p.set_defaults(func=cmd_gratuit)

    p = sub.add_parser("apercu-extraits",
                       help="Aperçu de l'extrait de chaque prospect, pour vérification (NE PAS ENVOYER)")
    p.add_argument("--prospect", type=int, action="append", help="identifiant de prospect (répétable) ; défaut : tous")
    p.add_argument("--sans-reseau", action="store_true", help="aucun appel réseau (caches seulement)")
    p.add_argument("--sans-siret", action="store_true", help="ne pas chercher les SIRET manquants")
    p.set_defaults(func=cmd_apercu_extraits)

    p = sub.add_parser("devis-fichier", help="Devis v4.1 : fichier d'une zone (+ abonnement en option)")
    p.add_argument("client", help="fiche client TOML (section [client] ou [labo])")
    p.add_argument("--numero", required=True, help="ex. D2026-001")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--depts", help="départements séparés par des virgules")
    g.add_argument("--rayon", help="CODE_POSTAL:KM")
    p.add_argument("--sites", type=int, help="nombre de sites distincts (sinon calculé)")
    p.add_argument("--abonnement", action="store_true", help="ajouter l'abonnement ou alerte mensuelle")
    p.add_argument("--alerte-rapide", action="store_true", help="ajouter l'alerte quotidienne ou hebdomadaire")
    p.set_defaults(func=cmd_devis_fichier)

    p = sub.add_parser("contenus", help="Contenus C1–C3 : 3 courriers modèles, tableau de suivi, kit")
    p.add_argument("--no-docx", action="store_true", help="ne pas générer les versions DOCX")
    p.set_defaults(func=cmd_contenus)

    p = sub.add_parser("suivi-conversations",
                       help="Export XLSX du suivi des conversations depuis la base locale (la base reste la source)")
    p.add_argument("--sortie", help="chemin du fichier (défaut : data/out/conversations/suivi-conversations-<date>.xlsx)")
    p.add_argument("--vierge", action="store_true", help="tableur vierge de 30 lignes (ancien usage)")
    p.add_argument("--force", action="store_true", help="avec --vierge : remplacer un fichier existant")
    p.set_defaults(func=cmd_suivi_conversations)

    p = sub.add_parser("messages-linkedin", help="Messages LinkedIn personnalisés (labos, agents, prestataires…)")
    p.add_argument("labos", help="CSV ; des prospects (modèle : templates/prospects-linkedin.example.csv)")
    p.add_argument("--rayon", type=float, default=40.0, help="rayon par défaut en km (colonne rayon_km sinon)")
    p.set_defaults(func=cmd_messages_linkedin)

    p = sub.add_parser("relances-courriel", help="Brouillons de relance par courriel d'après le suivi des conversations")
    p.add_argument("--suivi", help="lire un tableur XLSX au lieu de la base locale (défaut : la base)")
    p.set_defaults(func=cmd_relances_courriel)

    p = sub.add_parser("relances-telephone", help="Fiche d'appels de relance d'après le suivi des conversations")
    p.add_argument("--suivi", help="lire un tableur XLSX au lieu de la base locale (défaut : la base)")
    p.set_defaults(func=cmd_relances_telephone)

    p = sub.add_parser("relances-sms", help="SMS de relance (après conversation seulement) d'après le suivi")
    p.add_argument("--suivi", help="lire un tableur XLSX au lieu de la base locale (défaut : la base)")
    p.set_defaults(func=cmd_relances_sms)

    p = sub.add_parser("devis", help="(legacy v2) Devis du pack P1–P5 pour un laboratoire")
    p.add_argument("labo", help="chemin du labo.toml")
    p.add_argument("--numero", required=True, help="ex. D2026-001")
    p.add_argument("--ouverture", action="store_true", help="prix d'ouverture (10 premiers labos)")
    p.add_argument("--sans-suivi", action="store_true", help="ne pas inclure l'option de suivi mensuel")
    p.set_defaults(func=cmd_devis)

    p = sub.add_parser("fichier", help="Fichier de cabinets d'une zone (v4.1) : CSV + XLSX avec remplissage")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--depts", help="départements séparés par des virgules (ex. 21,71)")
    g.add_argument("--rayon", help="CODE_POSTAL:KM (ex. 21000:40)")
    p.add_argument("--periode", help="apparus dans nos données entre AAAA-MM-JJ:AAAA-MM-JJ")
    p.add_argument("--commande", help="identifiant de commande (dossier de sortie et feuille de garde)")
    p.add_argument("--opposition", help="liste d'opposition propre au client (s'ajoute à data/opposition.csv)")
    p.add_argument("--sans-reseau", action="store_true", help="aucun appel réseau (caches seulement)")
    p.add_argument("--sans-siret", action="store_true", help="ne pas chercher les SIRET manquants")
    p.add_argument("--apercu", action="store_true", help="aperçu de vérification, marqué « NE PAS ENVOYER » (le "
                   "fichier client est suspendu depuis la v5.3, jusqu'à R4)")
    p.set_defaults(func=cmd_fichier)

    p = sub.add_parser("historique-export", help="Mouvements de cabinets autour d'un labo, en classeur XLSX")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--commune", default="61006", help="code INSEE de la commune du labo (défaut : 61006, Argentan)")
    g.add_argument("--france", action="store_true", help="France entière, sans zone")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km à vol d'oiseau (défaut : 40)")
    p.add_argument("--du", help="AAAA-MM-JJ : seulement depuis cette date (défaut : tout)")
    p.add_argument("--au", help="AAAA-MM-JJ")
    p.add_argument("--version", choices=("client", "interne"), default="client")
    p.add_argument("--depts", help="départements séparés par des virgules")
    p.add_argument("--evenements", help="catégories séparées par des virgules (ex. depart,nouveau_lieu)")
    p.add_argument("--sous-types", help="sous-types séparés par des virgules (ex. demenage,hors_zone)")
    p.add_argument("--administratif", action="store_true", help="garder les changements d'écriture du RPPS")
    p.add_argument("--sans-a-faire", action="store_true", help="sans la feuille « À faire »")
    p.add_argument("--sans-guide", action="store_true", help="sans la feuille « Guide »")
    p.add_argument("--apercu", action="store_true", help="version client en aperçu de vérification, marqué « NE PAS "
                   "ENVOYER » (version client suspendue depuis la v5.3, jusqu'à R4)")
    p.add_argument("--profil", help="profil d'export : Terrain, Complet ou un profil enregistré (défaut : Terrain en "
                                    "version client, Complet en version interne)")
    p.add_argument("--colonnes-a-faire", help="colonnes de « À faire » à la place de celles du profil, séparées par des "
                                              "virgules (noms techniques)")
    p.add_argument("--colonnes-detail", help="idem pour « Détail »")
    p.set_defaults(func=cmd_historique_export)

    p = sub.add_parser("presentation", help="dossier de présentation pour un labo : premier contact et portrait de zone")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--commune", help="code INSEE de la commune du labo (ex. 92050)")
    g.add_argument("--code-postal", help="code postal du labo (une seule commune ; sinon --commune)")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km (défaut 40)")
    p.set_defaults(func=cmd_presentation)

    p = sub.add_parser("portrait", help="portrait chiffré d'une zone en PDF (v5.3, R2) : comptes seulement, seuil 3")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--commune", help="code INSEE de la commune du labo (ex. 92050)")
    g.add_argument("--code-postal", help="code postal du labo (une seule commune ; sinon --commune)")
    g.add_argument("--depts", help="départements, ex. 21,71")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km autour de la commune (défaut 40)")
    p.set_defaults(func=cmd_portrait)

    p = sub.add_parser("rapport-zone", help="rapport de zone mensuel en PDF et XLSX (v5.3, R5) : comptes seulement ; "
                                            "avec --client, les signaux du mois livrés à côté et inscrits au journal")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--commune", help="code INSEE du centre de la zone (ex. 06027)")
    g.add_argument("--code-postal", help="code postal (une seule commune ; sinon --commune)")
    g.add_argument("--depts", help="départements, ex. 21,71")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km autour de la commune (défaut 40)")
    p.add_argument("--mois", help="mois AAAA-MM (défaut : le dernier mois terminé que l'historique couvre)")
    p.add_argument("--client", help="client destinataire : livraison (page de bon usage exigée, journal)")
    p.add_argument("--commande", help="identifiant de la commande ou de l'abonnement")
    p.set_defaults(func=cmd_rapport_zone)

    p = sub.add_parser("signaux", help="export client des signaux de structures et des indices par commune (v5.3, R4)")
    p.add_argument("--commune", help="code INSEE du centre de la zone")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km (avec --commune)")
    p.add_argument("--depts", help="départements, séparés par des virgules (sans --commune)")
    p.add_argument("--du", help="AAAA-MM-JJ")
    p.add_argument("--au", help="AAAA-MM-JJ")
    p.add_argument("--profil", choices=["Terrain", "Complet"], default="Terrain")
    p.add_argument("--sans-nom", action="store_true", help="phase de test : ni nom de cabinet ni nom de praticien")
    p.add_argument("--client", help="destinataire (filigrane) : la livraison est inscrite au journal")
    p.add_argument("--commande", help="identifiant de commande")
    p.set_defaults(func=cmd_signaux)

    p = sub.add_parser("demo", help="dossier de démonstration pour un labo prospect (portrait, rapport, signaux, "
                                    "concurrents, offre) -> data/out/demo/ ; rien n'est envoyé")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--commune", help="code INSEE du centre de la zone")
    g.add_argument("--code-postal", help="code postal du labo")
    p.add_argument("--rayon", type=float, default=40)
    p.add_argument("--prospect", help="nom du labo (journal des livraisons ; défaut : « Démonstration <zone> »)")
    p.set_defaults(func=cmd_demo)

    p = sub.add_parser("tournees", help="tournées de visite d'une zone (D18.8, Pro) -> data/out/tournees/")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--commune", help="code INSEE de la commune de départ")
    g.add_argument("--code-postal")
    p.add_argument("--rayon", type=float, default=20)
    p.add_argument("--visites", type=int, default=8, help="visites par tournée (défaut 8, hypothèse)")
    p.add_argument("--tous", action="store_true", help="tous les cabinets de la zone (défaut : ceux qui ont un événement)")
    p.add_argument("--client", help="destinataire : livraison inscrite au journal")
    p.add_argument("--commande")
    p.set_defaults(func=cmd_tournees)

    p = sub.add_parser("page-information", help="page publique « Réglementation et bon usage des données » et "
                                                "déclaration data.gouv.fr (D18) -> data/out/page-information/")
    p.set_defaults(func=cmd_page_information)

    p = sub.add_parser("newsletter", help="brouillon de la newsletter mensuelle ou d'un flash (v5.3, R8) -> "
                                          "data/out/newsletter/ ; rien n'est envoyé")
    p.add_argument("--mois", help="AAAA-MM (défaut : dernier mois couvert par l'historique)")
    p.add_argument("--flash", metavar="TITRE", help="un flash au lieu de la newsletter")
    p.add_argument("--texte", metavar="FICHIER", help="texte du flash (paragraphes séparés par une ligne vide)")
    p.set_defaults(func=cmd_newsletter)

    p = sub.add_parser("concurrents", help="alertes concurrents d'une zone : labos en société fermés, annonces BODACC, "
                                           "labos en nom propre en indices (v5.3, R7)")
    p.add_argument("--commune", help="code INSEE du centre de la zone")
    p.add_argument("--rayon", type=float, default=40, help="rayon en km (avec --commune)")
    p.add_argument("--depts", help="départements, séparés par des virgules (sans --commune)")
    p.add_argument("--du", help="AAAA-MM-JJ (défaut : alertes encore valables)")
    p.add_argument("--au", help="AAAA-MM-JJ")
    p.add_argument("--exclure-siren", help="SIREN du labo client, jamais listé")
    p.add_argument("--client", help="destinataire (filigrane) : la livraison est inscrite au journal")
    p.add_argument("--commande", help="identifiant de commande")
    p.set_defaults(func=cmd_concurrents)

    p = sub.add_parser("sous-traitance", help="audit du fichier clients d'un labo et veille (art. 28, v5.3 R3) ; "
                       "tout reste dans data/clients/<client>/sous-traitance/")
    p.add_argument("action", choices=["importer", "auditer", "veiller", "clore", "purger", "contrat"])
    p.add_argument("fichier", nargs="?", help="importer : liste du labo (XLSX ou CSV)")
    p.add_argument("--client", help="identifiant du labo (minuscules, chiffres, tirets)")
    p.add_argument("--conservation-jours", type=int, default=30, help="suppression de l'espace (défaut 30 jours)")
    p.add_argument("--abonnement", action="store_true", help="veille clients : liste et suivi gardés après l'audit")
    p.add_argument("--formule", choices=["gratuit", "abonnement"], default="gratuit", help="contrat")
    p.add_argument("--labo-nom", help="contrat : nom du laboratoire")
    p.add_argument("--labo-siret", help="contrat : SIRET du laboratoire")
    p.set_defaults(func=cmd_sous_traitance)

    p = sub.add_parser("a-completer", help="Sites encore sans téléphone, à vérifier à la main (contacts-manuels.csv)")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--national", action="store_true", help="France entière (caches seulement, sauf --reseau)")
    g.add_argument("--depts", help="départements séparés par des virgules (ex. 21,71)")
    g.add_argument("--rayon", help="CODE_POSTAL:KM (ex. 21000:40)")
    g.add_argument("--importer", metavar="XLSX", help="ajouter à contacts-manuels.csv les lignes remplies d'une liste")
    g.add_argument("--mouvements", action="store_true",
                   help="cabinets des lignes de « À faire » de l'export de l'historique sans téléphone (+ guide HTML)")
    p.add_argument("--centres", action="store_true", help="centres de santé seulement, regroupés par gestionnaire")
    p.add_argument("--sans-reseau", action="store_true", help="aucun appel réseau (caches seulement)")
    p.add_argument("--reseau", action="store_true", help="--national : interroger l'API SIRET et les MX (long)")
    p.add_argument("--auteur", help="--importer : auteur des lignes dont la colonne auteur est vide")
    p.set_defaults(func=cmd_a_completer)

    p = sub.add_parser("mesure", help="Phase A : remplissage avant/après chaque correction + repère BODACC")
    p.add_argument("--depts", default="21,23,69", help="départements mesurés (petit, moyen, grand)")
    p.add_argument("--sans-reseau", action="store_true", help="aucun appel réseau (caches seulement)")
    p.add_argument("--sans-siret", action="store_true", help="ne pas chercher les SIRET manquants")
    p.set_defaults(func=cmd_mesure)

    p = sub.add_parser("mesure-classification",
                       help="Classification (plan K0) : adresses, volume par labo, arrivées, Ameli -> plans/mesure-classification.md")
    p.set_defaults(func=cmd_mesure_classification)

    p = sub.add_parser("evaluer-mouvements",
                       help="Justesse des mouvements face au jeu vérifié à la main -> plans/mesure-mouvements.md")
    p.add_argument("--preparer", action="store_true", help="écrire le jeu à vérifier (data/eval/), s'il n'existe pas")
    p.add_argument("--figer", metavar="NOM", help="garder le classement actuel sous ce nom, pour comparer plus tard")
    p.add_argument("--bilan", action="store_true", help="aussi le bilan du plan v2 -> plans/bilan-classement-v2.md")
    p.add_argument("--departs", action="store_true",
                   help="écrire le second jeu (départs et reprises) dans data/eval/, s'il n'existe pas")
    p.add_argument("--neufs", action="store_true",
                   help="écrire le troisième jeu (cas jamais vus, sans hypothèse) dans data/eval/, s'il n'existe pas")
    p.set_defaults(func=cmd_evaluer_mouvements)

    p = sub.add_parser("mesure-ameli",
                       help="Ameli face au RPPS et avis donnés aux mouvements -> plans/mesure-ameli.md")
    p.add_argument("--arrivees", action="store_true", help="écrire les arrivées à relire (data/eval/), s'il n'existe pas")
    p.set_defaults(func=cmd_mesure_ameli)

    p = sub.add_parser("ban", help="géocode (BAN) les adresses utiles aux mouvements ; adresses seules envoyées")
    p.set_defaults(func=cmd_ban)

    p = sub.add_parser("rattachement", help="nature des structures, cabinets de groupe rattachés à une société Sirene "
                       "(stock archivé) ; rapport (comptes) et classeur de vérification")
    p.add_argument("--jour", help="jour de l'historique (défaut : le dernier)")
    p.add_argument("--reseau", action="store_true", help="complète d'abord le cache BAN (adresses seulement)")
    p.set_defaults(func=cmd_rattachement)

    p = sub.add_parser("sirene", help="cherche dans Sirene les établissements des mouvements ; SIRET seul envoyé")
    p.set_defaults(func=cmd_sirene)

    p = sub.add_parser("fiche-offre", help="Fiche d'offre d'une page (PDF)")
    p.set_defaults(func=cmd_fiche_offre)

    p = sub.add_parser("api", help="API locale /v1 (FastAPI) : http://localhost:8000/docs")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--reload", action="store_true", help="redémarrer à chaque modification du code")
    p.set_defaults(func=cmd_api)

    p = sub.add_parser("worker", help="Worker local : file de tâches + archivage périodique")
    p.add_argument("--intervalle-h", type=float, default=float(os.environ.get("WORKER_INTERVAL_HOURS", 2)),
                   help="heures entre deux archivages")
    p.add_argument("--une-fois", action="store_true", help="traiter les tâches en attente puis s'arrêter")
    p.add_argument("--sans-archive", action="store_true", help="ne pas lancer l'archivage périodique")
    p.set_defaults(func=cmd_worker)

    p = sub.add_parser("openapi", help="Exporter le contrat OpenAPI (api/openapi.json)")
    p.add_argument("--out", type=Path, default=PROJECT_ROOT / "api" / "openapi.json")
    p.set_defaults(func=cmd_openapi)

    p = sub.add_parser("import", help="Importer les listes de prospects (CSV) dans la base locale")
    p.add_argument("--suivi", help="reprise unique d'un tableur de suivi XLSX (la base reste ensuite la seule source ; "
                                   "un champ rempli dans le tableur remplace celui de la base)")
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("labos", help="Laboratoires de prothèse dentaire tirés de Sirene (page Recrutement)")
    p.add_argument("action", choices=["import", "stats"])
    p.add_argument("--departements", help="départements séparés par des virgules (import : zone interrogée ; "
                                          "stats : zone comptée)")
    p.add_argument("--tout-france", action="store_true", help="import : tous les départements")
    p.set_defaults(func=cmd_labos)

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

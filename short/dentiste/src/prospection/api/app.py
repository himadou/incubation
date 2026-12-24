"""Application FastAPI, version ``/v1`` (plan v5, L1).

Règles : aucune logique métier dans les routes (elles appellent les mêmes fonctions que la CLI) ;
erreurs au format ``application/problem+json`` ; tâches longues déposées dans la file et exécutées
par le worker ; usage local seulement (CORS limité à ``CORS_ORIGINS``, défaut http://localhost:3000).
"""

from __future__ import annotations

import os
import re
import sqlite3
import threading
from contextlib import closing
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Annotated, Any, Iterator, Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .. import DATA_DIR, RAW_DIR, concurrents, export_mouvements, export_signaux, profil_fichier, profils, segment, store, taches
from .. import mouvements as mouvements_
from ..worker import alertes as alertes_donnees
from ..worker import couverture as couverture_rpps
from . import cache, metier
from . import schemas as s
from .schemas import CategorieEvenement, SousTypeEvenement

VERSION = "1.0.0"
# profils d'export : historique (lot 1) ou fichier client (lot 1 bis) ; au niveau du module pour les annotations
UnProfil = export_mouvements.Profil | profil_fichier.ProfilFichier
PROBLEM = "application/problem+json"
DATE_DIR = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SORTIES = DATA_DIR / "out"
WORKER_SILENCE_S = 120      # au-delà, sans tâche en cours, le worker est considéré arrêté


def _problem(status: int, title: str, detail: Any = None, type_: str = "about:blank") -> JSONResponse:
    body = {"type": type_, "title": title, "status": status}
    if detail is not None:
        body["detail"] = detail
    return JSONResponse(body, status_code=status, media_type=PROBLEM)


def create_app(db_path: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="Prospection — fichier des cabinets dentaires",
        version=VERSION,
        description="API locale (plan v5). Données : RPPS – Annuaire Santé, FINESS, Sirene, annuaire santé Ameli. "
                    "Usage local seulement avant le GO.",
        openapi_url="/openapi.json",
    )
    app.state.db_path = db_path
    origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        return _problem(exc.status_code, str(exc.detail) if exc.detail else "Erreur")

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        return _problem(422, "Paramètres invalides", [
            {"champ": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()])

    def con() -> Iterator[sqlite3.Connection]:
        c = store.connect(app.state.db_path)
        try:
            yield c
        finally:
            c.close()

    # --- état ------------------------------------------------------------------------------------

    @app.get("/v1/etat", response_model=s.Etat, tags=["état"])
    def etat(c: sqlite3.Connection = Depends(con)) -> s.Etat:
        def jours(source: str) -> list[str]:
            d = RAW_DIR / source
            return sorted(p.name for p in d.iterdir() if p.is_dir() and DATE_DIR.match(p.name)) if d.exists() else []

        def source(nom: str) -> s.Source:
            j = jours(nom)
            return s.Source(extractions=len(j), premiere=j[0] if j else None, derniere=j[-1] if j else None)

        rpps = jours("rpps")
        compte = lambda t: c.execute(f"SELECT count(*) FROM {t}").fetchone()[0]  # noqa: E731
        par_statut = {r["statut"]: r["n"] for r in c.execute("SELECT statut, count(*) AS n FROM tache GROUP BY 1")}
        w = store.get_etat(c, "worker")
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(w[1])).total_seconds() if w else None
        actif = age is not None and (age < WORKER_SILENCE_S or par_statut.get("en_cours", 0) > 0)
        return s.Etat(
            version_api=VERSION,
            rpps=s.Source(extractions=len(rpps), premiere=rpps[0] if rpps else None,
                          derniere=rpps[-1] if rpps else None),
            bodacc=source("bodacc"),
            finess=source("finess"),
            ameli=source("ameli"),
            base=s.Base(prospects=compte("prospect"), conversations=compte("conversation"),
                        clients=compte("client"), commandes=compte("commande")),
            taches=par_statut,
            worker=s.Worker(actif=actif, dernier_signe=w[1] if w else None),
            couverture=couverture_rpps(c),
            alertes=alertes_donnees(c),
        )

    # --- zones -----------------------------------------------------------------------------------

    @app.get("/v1/zones", response_model=s.Zones, tags=["zones"])
    def zones() -> s.Zones:
        from ..geo import DEPARTEMENTS_LOCATIF, REGIONS, nom_departement

        return s.Zones(
            departements=[s.Departement(code=c, nom=nom_departement(c), locatif=loc)
                          for c, loc in DEPARTEMENTS_LOCATIF.items()],
            regions=[s.Region(code=c, nom=n, departements=d) for c, (n, d) in REGIONS.items()],
        )

    @app.get("/v1/zones/communes", response_model=list[s.Commune], tags=["zones"])
    def communes(code_postal: str = Query(pattern=r"^\d{5}$")) -> list[s.Commune]:
        from ..geo import communes as ref

        hits = [s.Commune(code_insee=k, nom=v["nom"], departement=v["departement"], lat=v["lat"], lon=v["lon"])
                for k, v in ref().items() if code_postal in v["codes_postaux"]]
        if not hits:
            raise HTTPException(404, f"Aucune commune pour le code postal {code_postal}")
        return sorted(hits, key=lambda x: x.nom)

    # --- tâches ----------------------------------------------------------------------------------

    @app.get("/v1/taches", response_model=list[s.Tache], tags=["tâches"])
    def liste_taches(limite: int = Query(50, ge=1, le=500), c: sqlite3.Connection = Depends(con)):
        ids = [r[0] for r in c.execute("SELECT id FROM tache ORDER BY id DESC LIMIT ?", (limite,))]
        return [store.tache(c, i) for i in ids]

    @app.post("/v1/taches", response_model=s.Tache, status_code=202, tags=["tâches"])
    def creer_tache(demande: s.NouvelleTache, c: sqlite3.Connection = Depends(con)):
        if demande.type not in taches.TYPES:
            raise HTTPException(422, f"Type de tâche inconnu : {demande.type} ({', '.join(taches.TYPES)})")
        if demande.type == "extrait":
            taches._zone(demande.params)           # zone invalide : refus immédiat plutôt qu'échec différé
        return store.tache(c, store.ajouter_tache(c, demande.type, demande.params))

    @app.get("/v1/taches/{id_}", response_model=s.Tache, tags=["tâches"])
    def lire_tache(id_: int, c: sqlite3.Connection = Depends(con)):
        t = store.tache(c, id_)
        if not t:
            raise HTTPException(404, f"Tâche {id_} introuvable")
        return t

    @app.exception_handler(taches.ParametreInvalide)
    async def _param(_: Request, exc: taches.ParametreInvalide):
        return _problem(422, "Paramètres invalides", str(exc))

    # --- fichiers produits (local) ---------------------------------------------------------------

    @app.get("/v1/sorties/{chemin:path}", tags=["fichiers"], response_class=FileResponse)
    def sortie(chemin: str):
        base = SORTIES.resolve()
        cible = (DATA_DIR / chemin).resolve()
        if base not in cible.parents or not cible.is_file():
            raise HTTPException(404, "Fichier introuvable")
        return FileResponse(cible, filename=cible.name)

    # --- base métier : import et lecture -----------------------------------------------------------

    @app.post("/v1/import", response_model=s.BilanImport, tags=["base"])
    def importer(c: sqlite3.Connection = Depends(con)):
        from .. import importer as imp

        b = imp.run(c)
        return s.BilanImport(**b.__dict__)

    @app.get("/v1/prospects", response_model=list[s.Prospect], tags=["prospects"])
    def prospects(c: sqlite3.Connection = Depends(con)):
        return store.rows(c.execute("SELECT * FROM prospect ORDER BY id"))

    @app.get("/v1/conversations", response_model=list[s.Conversation], tags=["conversations"])
    def conversations(c: sqlite3.Connection = Depends(con)):
        out = []
        for r in store.rows(c.execute("SELECT * FROM conversation ORDER BY numero")):
            champs = {k: r.pop(k) for k in store.CONVERSATION_COLONNES}
            out.append({**r, "champs": champs})
        return out

    # --- historique et événements (L2) -----------------------------------------------------------

    @app.get("/v1/sources/fraicheur", response_model=list[s.FraicheurSource], tags=["historique"])
    def fraicheur_sources():
        """Dernière copie archivée de chaque source et retard au-delà du délai d'alerte (R6.5, lecture seule)."""
        from .. import fraicheur

        return fraicheur.etat()

    @app.get("/v1/historique", response_model=s.EtatHistorique | None, tags=["historique"])
    def etat_historique(c: sqlite3.Connection = Depends(con)):
        """État de la version publiée ; ``echec_publication`` si les reconstructions suivantes ont échoué."""
        from .. import historique

        etat = historique.etat_courant()
        if etat is not None:
            from collections import Counter

            par_categorie = Counter(e["categorie"] for e in historique.evenements(limite=None))
            etat = {**etat, "echec_publication": historique.echec_publication(c), "par_categorie": dict(par_categorie)}
        return etat

    @app.post("/v1/historique/mise-a-jour", response_model=s.MiseAJourHistorique, tags=["historique"])
    def mise_a_jour_historique(c: sqlite3.Connection = Depends(con)):
        """Bouton « Mettre à jour » : vérifie si c'est nécessaire (tâche déjà en cours, extraction archivée non
        publiée, reconstruction en échec, nouvelle publication de l'ANS sur data.gouv.fr) et ne lance que la
        tâche utile ; sinon ``action`` = aucune et ``raison`` dit pourquoi. Jamais deux tâches en double."""
        from .. import historique

        return historique.lancer_mise_a_jour(c)

    @app.get("/v1/evenements", response_model=list[s.Evenement], tags=["historique"])
    def liste_evenements(type: list[str] | None = Query(None, description="apparu, succession, praticien_nouveau, demenage, "
                                                                            "contact_modifie, disparu, reapparu"),
                         du: date | None = None, au: date | None = None,
                         departement: list[str] | None = Query(None), limite: int = Query(200, ge=1, le=5000),
                         tri: Literal["date", "lieu"] = Query("date", description="date : plus récents d'abord ; lieu : "
                                                                                    "communes qui ont le plus d'événements d'abord"),
                         categorie: list[CategorieEvenement] | None = Query(None, description="catégories pour un labo "
                                                                            "(GET /v1/referentiels : categories_evenement)"),
                         sous_type: list[SousTypeEvenement] | None = Query(None, description="sous-types (v4.13, "
                                                                             "categories_evenement[].sous_types)")):
        from .. import historique

        inconnus = [t for t in type or [] if t not in historique.TYPES_EVENEMENT]
        if inconnus:
            raise HTTPException(422, f"Type d'événement inconnu : {', '.join(inconnus)}")
        return historique.evenements(types=type, du=du, au=au, departements=departement, limite=limite, tri=tri,
                                     categories_=categorie, sous_types=sous_type)

    @app.get("/v1/mouvements", response_model=s.Mouvements, tags=["historique"])
    def liste_mouvements(f: Annotated[s.RequeteMouvements, Query()]):
        """Vue lisible des événements pour un labo : noms, communes, téléphones, ancien cabinet, zone, action. Usage
        interne : les lignes opposées sont signalées (``opposition``), pas retirées."""
        from .. import mouvements

        return mouvements.lister(**f.arguments(), version="interne", limite=f.limite,
                                 oppositions=[cache.oppositions(app.state.db_path)])

    @app.get("/v1/portrait", response_model=s.PortraitLabo, tags=["historique"])
    def portrait_zone(r: Annotated[s.RequetePortrait, Query()]):
        """Portrait chiffré de la zone d'un labo (R2) et textes du premier contact (rien n'est envoyé). Comptes seulement :
        aucune case de 1 ou 2, aucun total qui permettrait d'en retrouver une. Sans réseau ; le premier appel corrige
        les contacts de tout le périmètre (quelques dizaines de secondes), les suivants réutilisent la correction."""
        from .. import presentation

        try:
            with cache.VERROU:
                return presentation.resume(r.code_commune, r.rayon_km, r.code_postal, pr=cache.perimetre(),
                                           memoriser=True)
        except ValueError as e:          # commune inconnue
            raise HTTPException(422, str(e)) from e

    @app.get("/v1/message-test", response_model=s.MessageTest, tags=["historique"])
    def message_test_(r: Annotated[s.RequeteMessageTest, Query()]):
        """Message de la zone (courriel et LinkedIn), prêt à envoyer avec ``GET /v1/signaux/export`` (profil Terrain).
        ``etape=test`` : 5 signaux à juger, sans nom (classeur ``sans_nom=true``) ; ``etape=complet`` : cabinets nommés.
        Rien n'est envoyé ni inscrit au journal."""
        from .. import conformite, message_test

        try:
            return message_test.preparer(r.code_commune, r.rayon_km, r.code_postal, etape=r.etape,
                                         oppositions=[cache.oppositions(app.state.db_path)])
        except conformite.LivraisonRefusee as e:
            raise HTTPException(409, str(e)) from e
        except ValueError as e:          # commune inconnue
            raise HTTPException(422, str(e)) from e

    @app.post("/v1/rapport-zone", response_model=s.Tache, status_code=202, tags=["historique"])
    def rapport_zone_(r: s.RequeteRapportZone, c: sqlite3.Connection = Depends(con)):
        """Dépose la tâche du rapport de zone mensuel (R5), en aperçu : PDF et classeur en comptes seulement, à
        télécharger par ``GET /v1/sorties/…`` (résultat de la tâche : ``pdf``, ``xlsx``). Zone invalide : 422."""
        from .. import rapport_zone

        params = r.model_dump(exclude_none=True)
        try:
            rapport_zone.zone_de(commune=r.commune, code_postal=r.code_postal, rayon_km=r.rayon_km,
                                 departements=r.departements)
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        return store.tache(c, store.ajouter_tache(c, "rapport_zone", params))

    @app.get("/v1/signaux", response_model=s.Signaux, tags=["historique"])
    def liste_signaux(r: Annotated[s.RequeteSignaux, Query()]):
        """Signaux de structures et indices par commune (v5.3, R4) : aucun nom de praticien ; lignes « à vérifier »,
        en opposition ou en diffusion Sirene partielle jamais livrées."""
        from .. import mouvements, signaux

        zone = mouvements.Zone(code_commune=r.commune, rayon_km=r.rayon_km) if r.commune else None
        try:
            res = signaux.lister(zone=zone, du=r.du, au=r.au, departements=r.departement,
                                 oppositions=[cache.oppositions(app.state.db_path)])
        except ValueError as e:          # commune inconnue
            raise HTTPException(422, str(e)) from e
        return {"signaux": res.signaux, "indices": [{"mois": m, "cases": [c.dict() for c in cs]}
                                                    for m, cs in res.indices.items()],
                "ecartes": dict(res.ecartes)}

    @app.get("/v1/signaux/export", tags=["historique"], response_class=FileResponse)
    def export_signaux_(f: Annotated[export_signaux.ConfigSignaux, Query()]):
        """Classeur des signaux (profils Terrain ou Complet) : « Lisez-moi », « Signaux », « Indices par commune »,
        « Guide ». Contrôlé avant d'être rendu (409 si le contrôle de conformité le refuse)."""
        from .. import conformite

        try:
            if f.client:            # R4.7 : une livraison à un client est inscrite au journal, ligne par ligne
                with closing(store.connect(app.state.db_path)) as c:
                    path, _ = export_signaux.livrer(f, c, oppositions=[cache.oppositions(app.state.db_path)])
            else:
                path = export_signaux.exporter(f, oppositions=[cache.oppositions(app.state.db_path)])
        except conformite.LivraisonRefusee as e:
            raise HTTPException(409, str(e)) from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    @app.get("/v1/concurrents", response_model=s.Concurrents, tags=["historique"])
    def liste_concurrents(f: Annotated[concurrents.ConfigConcurrents, Query()], c: sqlite3.Connection = Depends(con)):
        """Alertes concurrents de la zone (R7) : labos en société fermés, établissements fermés, annonces BODACC
        (libellé neutre, lien) ; labos en nom propre en indices par commune."""
        try:
            res = concurrents.lister(f, c)
        except ValueError as e:          # commune inconnue
            raise HTTPException(422, str(e)) from e
        return {"alertes": res.alertes, "indices": [{"mois": m, "cases": [x.dict() for x in cs]}
                                                    for m, cs in res.indices.items()],
                "ecartes": dict(res.ecartes)}

    @app.get("/v1/concurrents/export", tags=["historique"], response_class=FileResponse)
    def export_concurrents(f: Annotated[concurrents.ConfigConcurrents, Query()], c: sqlite3.Connection = Depends(con)):
        """Classeur des alertes concurrents : « Lisez-moi », « Alertes », « Indices par commune », « Guide ». Avec
        ``client`` : livraison inscrite au journal. 409 si le contrôle de conformité le refuse."""
        from .. import conformite

        try:
            path = concurrents.livrer(f, c)[0] if f.client else concurrents.exporter(f, c)
        except conformite.LivraisonRefusee as e:
            raise HTTPException(409, str(e)) from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    @app.get("/v1/evenements/export", tags=["historique"], response_class=FileResponse)
    def export_evenements(f: Annotated[export_mouvements.ConfigExport, Query()], c: sqlite3.Connection = Depends(con)):
        """Classeur XLSX des mouvements filtrés (mêmes filtres que GET /v1/mouvements, sans limite) : « À faire »,
        « Détail », « Guide », « Lisez-moi », présentés selon le profil choisi (``profil`` ; vide : Terrain en version
        client, Complet en version interne). Profil ou colonne inconnus : 422. v5.3 : la version client est suspendue
        jusqu'à R4 (409) ; ``apercu=true`` la produit pour vérification, marquée « NE PAS ENVOYER »."""
        from .. import conformite

        if f.version == "client" and not f.apercu:
            raise HTTPException(409, "La version client de l'export de l'historique nomme des praticiens : remplacée "
                                     "par l'export des signaux (GET /v1/signaux/export)")
        if conformite.production():
            raise HTTPException(409, "Export de l'historique interdit en mode production")
        try:
            profil = profils.trouver(c, f.nom_profil, version=f.version)
        except profils.ProfilInconnu as exc:
            raise HTTPException(422, str(exc)) from exc
        path = export_mouvements.exporter(f, profil=profil, oppositions=[cache.oppositions(app.state.db_path)])
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # --- profils d'export (plans/plan-export-terrain.md, lot 1) -------------------------------------

    @app.get("/v1/profils-export/{export}", response_model=list[UnProfil], tags=["historique"])
    def liste_profils(export: profils.Export, version: Literal[mouvements_.VERSIONS] = "client",
                      c: sqlite3.Connection = Depends(con)):
        """Profils proposés : intégrés (Terrain, Complet ; lecture seule), puis enregistrés. ``mouvements`` : export de
        l'historique ; ``fichier`` : fichier client du Configurateur (``version`` ignorée)."""
        return profils.lister(c, export, version)

    @app.post("/v1/profils-export/{export}", response_model=UnProfil, status_code=201, tags=["historique"])
    def creer_profil(export: profils.Export, p: UnProfil, c: sqlite3.Connection = Depends(con)):
        """Enregistre un profil (souvent la copie d'un profil intégré). Nom déjà pris ou profil intégré : 409."""
        try:
            return profils.enregistrer(c, p, export=export)
        except profils.ProfilRefuse as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.put("/v1/profils-export/{export}/{nom}", response_model=UnProfil, tags=["historique"])
    def maj_profil(export: profils.Export, nom: str, p: UnProfil, c: sqlite3.Connection = Depends(con)):
        """Remplace le profil enregistré ``nom`` (renommage compris). Profil intégré ou nom pris : 409 ; inconnu : 404."""
        try:
            return profils.enregistrer(c, p, remplace=nom, export=export)
        except profils.ProfilInconnu as exc:
            raise HTTPException(404, str(exc)) from exc
        except profils.ProfilRefuse as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.delete("/v1/profils-export/{export}/{nom}", status_code=204, tags=["historique"])
    def supprimer_profil(export: profils.Export, nom: str, c: sqlite3.Connection = Depends(con)):
        try:
            profils.supprimer(c, nom, export)
        except profils.ProfilInconnu as exc:
            raise HTTPException(404, str(exc)) from exc
        except profils.ProfilRefuse as exc:
            raise HTTPException(409, str(exc)) from exc
        return Response(status_code=204)

    # --- segments : validation et aperçu (L2) ------------------------------------------------------

    @app.post("/v1/segments/valider", response_model=segment.Spec, tags=["segments"])
    def valider(spec: dict[str, Any]):
        """Normalise une spécification (montée de version comprise) ; 422 si elle est invalide."""
        return _charger_spec(spec)

    @app.post("/v1/apercu", response_model=s.Apercu, tags=["segments"])
    def apercu(spec: dict[str, Any] = Body(..., description="spécification de segment (SpecV4 ; une version "
                                                               "antérieure est montée, voir /v1/segments/valider)")):
        """Sites distincts, remplissage par source, prix et lignes retirées, sur l'extraction courante,
        sans appel réseau (quelques secondes)."""
        sp = _charger_spec(spec)
        with cache.VERROU:
            return segment.apercu(sp, pr=cache.perimetre(), opposition=cache.oppositions(app.state.db_path))

    app.include_router(metier.router)
    return app


def _charger_spec(spec: dict[str, Any]) -> segment.Spec:
    from pydantic import ValidationError

    try:
        return segment.charger(spec)
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(
            f"{'.'.join(str(x) for x in e['loc'])} : {e['msg']}" for e in exc.errors())) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


app = create_app()

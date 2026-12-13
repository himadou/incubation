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
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .. import DATA_DIR, RAW_DIR, segment, store, taches
from ..worker import alertes as alertes_donnees
from ..worker import couverture as couverture_rpps
from . import cache, metier
from . import schemas as s
from .schemas import CategorieEvenement, SousTypeEvenement

VERSION = "1.0.0"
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

    def filtres_mouvements(
            type: list[str] | None = Query(None, description="changements RPPS (types techniques)"),
            du: date | None = None, au: date | None = None, departement: list[str] | None = Query(None),
            tri: Literal["date", "lieu"] = Query("date"), categorie: list[CategorieEvenement] | None = Query(None),
            sous_type: list[SousTypeEvenement] | None = Query(None),
            code_commune: str | None = Query(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="commune du labo (code "
                                             "INSEE, GET /v1/zones/communes) : centre de la zone ; vide : France entière"),
            rayon_km: float = Query(40, gt=0, le=300, description="rayon à vol d'oiseau ; sans effet sans commune"),
            administratif: bool = Query(False, description="garder les changements d'écriture du RPPS")) -> dict:
        from .. import historique, mouvements

        inconnus = [t for t in type or [] if t not in historique.TYPES_EVENEMENT]
        if inconnus:
            raise HTTPException(422, f"Type d'événement inconnu : {', '.join(inconnus)}")
        if code_commune and code_commune not in mouvements.communes().ref:
            raise HTTPException(422, f"Commune inconnue : {code_commune}")
        return {"types": type, "du": du, "au": au, "departements": departement, "tri": tri, "categories_": categorie,
                "sous_types": sous_type, "administratif": administratif,
                "zone": mouvements.Zone(code_commune, rayon_km) if code_commune else None,
                "oppositions": [cache.oppositions(app.state.db_path)]}

    @app.get("/v1/mouvements", response_model=s.Mouvements, tags=["historique"])
    def liste_mouvements(f: dict = Depends(filtres_mouvements), limite: int = Query(1000, ge=1, le=5000)):
        """Vue lisible des événements pour un labo : noms, communes, téléphones, ancien cabinet, zone. Usage
        interne : les lignes opposées sont signalées (``opposition``), pas retirées."""
        from .. import mouvements

        return mouvements.lister(**f, version="interne", limite=limite)

    @app.get("/v1/evenements/export", tags=["historique"], response_class=FileResponse)
    def export_evenements(f: dict = Depends(filtres_mouvements),
                          version: Literal["client", "interne"] = Query("client", description="client : lignes opposées "
                                                                        "retirées, aucun numéro RPPS ; interne : tout")):
        """Classeur XLSX des mouvements filtrés (mêmes filtres et tri que GET /v1/mouvements, sans limite)."""
        from .. import mouvements

        path = mouvements.exporter(**f, version=version)
        return FileResponse(path, filename=path.name,
                            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    # --- segments : validation et aperçu (L2) ------------------------------------------------------

    @app.post("/v1/segments/valider", response_model=segment.SpecV2, tags=["segments"])
    def valider(spec: dict[str, Any]):
        """Normalise une spécification (montée de version comprise) ; 422 si elle est invalide."""
        return _charger_spec(spec)

    @app.post("/v1/apercu", response_model=s.Apercu, tags=["segments"])
    def apercu(spec: dict[str, Any] = Body(..., description="spécification de segment (SpecV2 ; une version "
                                                               "antérieure est montée, voir /v1/segments/valider)")):
        """Sites distincts, remplissage par source, prix et lignes retirées, sur l'extraction courante,
        sans appel réseau (quelques secondes)."""
        sp = _charger_spec(spec)
        with cache.VERROU:
            return segment.apercu(sp, pr=cache.perimetre(), opposition=cache.oppositions(app.state.db_path))

    app.include_router(metier.router)
    return app


def _charger_spec(spec: dict[str, Any]) -> segment.SpecV2:
    from pydantic import ValidationError

    try:
        return segment.charger(spec)
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(
            f"{'.'.join(str(x) for x in e['loc'])} : {e['msg']}" for e in exc.errors())) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


app = create_app()

"""Routes métier ``/v1`` (plan v5, L3 réduit) : prospects et messages, conversations et décision,
clients, commandes (devis, production, journal des livraisons), oppositions.

La base locale est la seule source des prospects et des conversations ; le tableur XLSX est un export.
Rien n'est envoyé : messages et fichiers sont copiés ou transmis à la main par l'opérateur.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Annotated, Iterator

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse

from .. import DATA_DIR, conformite, labos, segment, store
from . import cache
from . import schemas as s

router = APIRouter(prefix="/v1")


def con(request: Request) -> Iterator[sqlite3.Connection]:
    c = store.connect(request.app.state.db_path)
    try:
        yield c
    finally:
        c.close()


def _relatif(p: Path) -> str:
    return str(Path(p).resolve().relative_to(DATA_DIR.resolve()))


def _ligne(c: sqlite3.Connection, table: str, id_: int) -> dict:
    r = c.execute(f"SELECT * FROM {table} WHERE id = ?", (id_,)).fetchone()
    if not r:
        raise HTTPException(404, f"{table} {id_} introuvable")
    return dict(r)


def _spec(d: dict) -> segment.Spec:
    from pydantic import ValidationError

    try:
        return segment.charger(d)
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(f"{'.'.join(str(x) for x in e['loc'])} : {e['msg']}"
                                           for e in exc.errors())) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


# --- référentiels ------------------------------------------------------------------------------------

@router.get("/referentiels", response_model=s.Referentiels, tags=["base"])
def referentiels():
    from .. import categories, conversations as cv, export_mouvements, export_signaux, fichier, historique, profil_fichier
    from ..vente import vendeur

    return {
        "champs_conversation": [{"nom": c, "choix": cv.CHOIX.get(c)} for c in store.CONVERSATION_COLONNES],
        "objectif_conversations": cv.OBJECTIF, "seuil_go": cv.SEUIL_GO, "objectifs_segment": cv.SEGMENTS,
        # v5.3 (R4.6) : ce que le fichier client peut livrer (spécification v5)
        "types_structure": [{"valeur": k, "libelle": segment.TYPES_STRUCTURE[k]} for k in segment.TYPES_STRUCTURE_V5],
        "statuts": [{"valeur": k, "libelle": fichier.STATUT_CLIENT.get(segment.STATUTS[k], segment.STATUTS[k])}
                    for k in segment.STATUTS_V5],
        "colonnes": fichier.colonnes_client(),
        "colonnes_essentielles": [c for c in segment.COLONNES_ESSENTIELLES if c in fichier.colonnes_client()],
        "types_evenement": list(historique.TYPES_EVENEMENT),
        "categories_evenement": [{**c.dict(), "par_defaut": c.code in categories.CODES_PAR_DEFAUT}
                                 for c in (*categories.CATEGORIES, categories.ADMINISTRATIF)],
        "prix": {k: float(v) for k, v in vendeur()["prix"].items() if isinstance(v, (int, float))},
        "labos": labos.referentiels(), "export_mouvements": export_mouvements.referentiel(),
        "export_fichier": profil_fichier.referentiel(), "export_signaux": export_signaux.referentiel(),
    }


# --- prospects -------------------------------------------------------------------------------------

@router.post("/prospects", response_model=s.Prospect, status_code=201, tags=["prospects"])
def creer_prospect(p: s.ProspectEntree, c: sqlite3.Connection = Depends(con)):
    data = p.model_dump()
    if not (data["zone"] or data["code_postal"]):
        raise HTTPException(422, "Indiquer une zone (départements ou CP:km) ou un code postal")
    if c.execute("SELECT 1 FROM prospect WHERE cle = ?", (store.cle_prospect(data),)).fetchone():
        raise HTTPException(409, "Ce prospect existe déjà (même segment, nom, entreprise et zone)")
    data["opposition"] = "oui" if data["opposition"] else ""
    pid, _ = store.upsert_prospect(c, data)
    return _ligne(c, "prospect", pid)


@router.get("/prospects/{id_}", response_model=s.Prospect, tags=["prospects"])
def lire_prospect(id_: int, c: sqlite3.Connection = Depends(con)):
    return _ligne(c, "prospect", id_)


@router.patch("/prospects/{id_}", response_model=s.Prospect, tags=["prospects"])
def maj_prospect(id_: int, m: s.ProspectMaj, c: sqlite3.Connection = Depends(con)):
    avant = _ligne(c, "prospect", id_)
    data = m.model_dump(exclude_unset=True)
    if "opposition" in data:
        data["opposition"] = int(bool(data["opposition"]))
    if data:
        nouveau = {**avant, **data}
        cle = store.cle_prospect(nouveau)
        if c.execute("SELECT 1 FROM prospect WHERE cle = ? AND id <> ?", (cle, id_)).fetchone():
            raise HTTPException(409, "Un autre prospect a déjà ce segment, ce nom, cette entreprise et cette zone")
        sets = ", ".join(f"{k} = ?" for k in data)
        c.execute(f"UPDATE prospect SET {sets}, cle = ?, maj_le = ? WHERE id = ?",
                  (*data.values(), cle, store.maintenant(), id_))
        if data.get("opposition"):          # un refus vaut pour tous les canaux : reporté dans le suivi
            c.execute("UPDATE conversation SET opposition = 'oui', maj_le = ? WHERE prospect_id = ?",
                      (store.maintenant(), id_))
    return _ligne(c, "prospect", id_)


@router.delete("/prospects/{id_}", status_code=204, tags=["prospects"])
def supprimer_prospect(id_: int, c: sqlite3.Connection = Depends(con)):
    """Supprime un prospect ; ses conversations et sa fiche client éventuelle restent, détachées.
    Refusé si le prospect a refusé d'être recontacté : le refus doit rester connu, sinon une
    réimportation de la liste le rendrait de nouveau contactable."""
    if _ligne(c, "prospect", id_)["opposition"]:
        raise HTTPException(409, "Ce prospect a refusé d'être recontacté : il est gardé pour que le refus reste connu")
    c.execute("DELETE FROM prospect WHERE id = ?", (id_,))
    return Response(status_code=204)


@router.post("/prospects/{id_}/messages", response_model=s.MessagesProspect, tags=["prospects"])
def messages(id_: int, c: sqlite3.Connection = Depends(con)):
    """Invitation LinkedIn, message après acceptation (portrait de la zone) et relance, calculés sur
    l'extraction courante. Copiés à la main : rien n'est envoyé."""
    from ..dedup import group_sites
    from ..linkedin import messages_prospect

    p = _ligne(c, "prospect", id_)
    if p["opposition"]:
        raise HTTPException(409, "Ce prospect a refusé d'être recontacté")
    with cache.VERROU:
        pr = cache.perimetre()
        group_sites(pr.con)
        r = messages_prospect(p, pr, rayon_km=p["rayon_km"] or 40.0)
    r.pop("_zone", None)
    return {**r, "prospect_id": id_}


@router.post("/prospects/{id_}/extrait", response_model=s.Tache, status_code=202, tags=["prospects"])
def extrait_prospect(id_: int, apercu: bool = False, c: sqlite3.Connection = Depends(con)):
    """Extrait de 20 lignes de la zone du prospect, à envoyer **seulement s'il l'a demandé** (réponse
    « extrait ») : jamais à froid (dossier v4.3). ``apercu=true`` : même contenu pour le vérifier avant
    tout message ou réponse, produit à part (``apercu-extrait/``) et marqué « NE PAS ENVOYER ».
    v5.3 (R0.2) : l'envoi est suspendu (409) ; seul l'aperçu reste possible."""
    from .. import taches

    p = _ligne(c, "prospect", id_)
    if not apercu:
        raise HTTPException(409, f"Envoi de l'extrait {conformite.SUSPENDU}")
    if p["opposition"]:
        raise HTTPException(409, "Ce prospect a refusé d'être recontacté")
    params = {**taches.zone_prospect(p), "docx": False}
    if apercu:
        params |= {"apercu": True, "prospect_id": id_}
    try:
        taches._zone(params)
    except taches.ParametreInvalide as exc:
        raise HTTPException(422, f"Zone du prospect invalide : {exc}") from exc
    return store.tache(c, store.ajouter_tache(c, "extrait", params))


# --- conversations et décision ----------------------------------------------------------------------

def _conversation(c: sqlite3.Connection, id_: int) -> dict:
    r = _ligne(c, "conversation", id_)
    champs = {k: r.pop(k) for k in store.CONVERSATION_COLONNES}
    return {**r, "champs": champs}


@router.post("/conversations", response_model=s.Conversation, status_code=201, tags=["conversations"])
def creer_conversation(e: s.ConversationEntree, c: sqlite3.Connection = Depends(con)):
    try:
        cid = store.creer_conversation(c, e.champs, e.prospect_id)
    except store.ValeurInvalide as exc:
        raise HTTPException(422, str(exc)) from exc
    return _conversation(c, cid)


@router.patch("/conversations/{id_}", response_model=s.Conversation, tags=["conversations"])
def maj_conversation(id_: int, m: s.ConversationMaj, c: sqlite3.Connection = Depends(con)):
    try:
        store.maj_conversation(c, id_, m.champs)
    except store.ValeurInvalide as exc:
        raise HTTPException(422, str(exc)) from exc
    except KeyError:
        raise HTTPException(404, f"conversation {id_} introuvable") from None
    return _conversation(c, id_)


@router.get("/synthese", response_model=s.Synthese, tags=["conversations"])
def synthese(c: sqlite3.Connection = Depends(con)):
    """Indicateurs du test de demande et décision : GO si ≥ 3 préventes (devis signé ou payé) sur 30
    conversations, AJUSTER si 1 ou 2, STOP si 0 après 30 conversations."""
    return store.synthese(c)


@router.get("/conversations/export", tags=["conversations"], response_class=FileResponse)
def export_conversations(c: sqlite3.Connection = Depends(con)):
    """Tableur XLSX daté (export : ses modifications ne sont pas relues)."""
    from ..conversations import exporter

    path = exporter(c)
    return FileResponse(path, filename=path.name,
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# --- clients ----------------------------------------------------------------------------------------

@router.get("/clients", response_model=list[s.Client], tags=["clients"])
def clients(c: sqlite3.Connection = Depends(con)):
    return store.rows(c.execute("SELECT * FROM client ORDER BY nom"))


@router.post("/clients", response_model=s.Client, status_code=201, tags=["clients"])
def creer_client(e: s.ClientEntree, c: sqlite3.Connection = Depends(con)):
    data = e.model_dump()
    if data["prospect_id"] is not None:
        _ligne(c, "prospect", data["prospect_id"])
    cols = [*data, "cree_le"]
    cur = c.execute(f"INSERT INTO client ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                    (*data.values(), store.maintenant()))
    return _ligne(c, "client", cur.lastrowid)


@router.get("/clients/{id_}", response_model=s.Client, tags=["clients"])
def lire_client(id_: int, c: sqlite3.Connection = Depends(con)):
    return _ligne(c, "client", id_)


@router.patch("/clients/{id_}", response_model=s.Client, tags=["clients"])
def maj_client(id_: int, m: s.ClientMaj, c: sqlite3.Connection = Depends(con)):
    _ligne(c, "client", id_)
    data = m.model_dump(exclude_unset=True)
    if data:
        c.execute(f"UPDATE client SET {', '.join(f'{k} = ?' for k in data)} WHERE id = ?", (*data.values(), id_))
    return _ligne(c, "client", id_)


# --- commandes ----------------------------------------------------------------------------------------

def _commande(c: sqlite3.Connection, id_: int) -> dict:
    r = _ligne(c, "commande", id_)
    r["spec"] = json.loads(r["spec"])
    nom = c.execute("SELECT nom FROM client WHERE id = ?", (r["client_id"],)).fetchone()
    r["client_nom"] = nom["nom"] if nom else None
    devis = DATA_DIR / "out" / "devis" / f"devis-{_numero_devis(r['numero'])}.pdf"
    r["devis"] = _relatif(devis) if devis.exists() else None
    r["livraisons"] = store.rows(c.execute(
        "SELECT id, extraction, fichier, sha256, nb_lignes, livre_le FROM livraison WHERE commande_id = ? ORDER BY id",
        (id_,)))
    return r


def _numero_devis(numero: str) -> str:
    return "D" + numero[1:] if numero.startswith("C") else numero


@router.get("/commandes", response_model=list[s.Commande], tags=["commandes"])
def commandes(c: sqlite3.Connection = Depends(con)):
    return [_commande(c, r["id"]) for r in c.execute("SELECT id FROM commande ORDER BY id DESC").fetchall()]


@router.post("/commandes", response_model=s.Commande, status_code=201, tags=["commandes"])
def creer_commande(e: s.CommandeEntree, c: sqlite3.Connection = Depends(con)):
    _ligne(c, "client", e.client_id)
    sp = _spec(e.spec)
    prix = e.prix_ht
    if prix is None:
        with cache.VERROU:
            a = segment.apercu(sp, pr=cache.perimetre(), opposition=cache.oppositions(c_path(c)))
        prix = a["prix"]["fichier_ht"]
    now = store.maintenant()
    with store.transaction(c):
        numero = store.prochain_numero(c, "C")
        cur = c.execute("INSERT INTO commande (numero, client_id, spec, mode, prix_ht, finalite, cree_le, maj_le) "
                        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (numero, e.client_id, sp.model_dump_json(), sp.mode.type, prix, e.finalite, now, now))
    return _commande(c, cur.lastrowid)


def c_path(c: sqlite3.Connection) -> Path | None:
    """Chemin du fichier SQLite d'une connexion (pour relire la liste d'opposition)."""
    r = c.execute("PRAGMA database_list").fetchone()
    return Path(r[2]) if r and r[2] else None


@router.get("/commandes/{id_}", response_model=s.Commande, tags=["commandes"])
def lire_commande(id_: int, c: sqlite3.Connection = Depends(con)):
    return _commande(c, id_)


@router.patch("/commandes/{id_}", response_model=s.Commande, tags=["commandes"])
def maj_commande(id_: int, m: s.CommandeMaj, c: sqlite3.Connection = Depends(con)):
    _ligne(c, "commande", id_)
    data = m.model_dump(exclude_unset=True)
    if data:
        c.execute(f"UPDATE commande SET {', '.join(f'{k} = ?' for k in data)}, maj_le = ? WHERE id = ?",
                  (*data.values(), store.maintenant(), id_))
    return _commande(c, id_)


@router.post("/commandes/{id_}/devis", response_model=s.Fichier, tags=["commandes"])
def devis(id_: int, c: sqlite3.Connection = Depends(con)):
    """Devis PDF de la commande (numéro D… correspondant au C… de la commande)."""
    from ..vente import devis_spec

    cmd = _commande(c, id_)
    if cmd["client_id"] is None:
        raise HTTPException(409, "Commande sans client")
    cl = _ligne(c, "client", cmd["client_id"])
    sp = _spec(cmd["spec"])
    with cache.VERROU:
        a = segment.apercu(sp, pr=cache.perimetre(), opposition=cache.oppositions(c_path(c)))
    try:
        path = devis_spec(cl, _numero_devis(cmd["numero"]), sp, sites=a["sites"], montant=cmd["prix_ht"])
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    if cmd["statut"] == "brouillon":
        c.execute("UPDATE commande SET statut = 'devis_envoye', maj_le = ? WHERE id = ?", (store.maintenant(), id_))
    return {"fichier": _relatif(path)}


@router.post("/commandes/{id_}/produire", response_model=s.Tache, status_code=202, tags=["commandes"])
def produire(id_: int, essai: bool = False, c: sqlite3.Connection = Depends(con)):
    """Produit le fichier de la commande (tâche du worker) et l'inscrit au journal des livraisons.
    Réservé aux commandes payées, sauf ``essai=true`` (fichier de contrôle, marqué « NE PAS ENVOYER »). v5.3 (R4.7) :
    le fichier livré porte le nom du client (filigrane) et chacune de ses lignes est inscrite au journal des
    livraisons ; une commande sans client est refusée (409)."""
    cmd = _commande(c, id_)
    if not essai and not cmd.get("client_id"):
        raise HTTPException(409, "Commande sans client : un fichier livré a un destinataire")
    if cmd["statut"] not in ("payee", "livree") and not essai:
        raise HTTPException(409, f"Commande au statut « {cmd['statut']} » : production réservée aux commandes "
                                 "payées (ou essai=true pour un fichier de contrôle)")
    params = {"spec": cmd["spec"], "commande": cmd["numero"] + ("-essai" if essai else "")}
    if not essai:
        params["commande_id"] = id_
    return store.tache(c, store.ajouter_tache(c, "fichier", params))


# --- oppositions ------------------------------------------------------------------------------------

@router.get("/oppositions", response_model=list[s.Opposition], tags=["oppositions"])
def oppositions(c: sqlite3.Connection = Depends(con)):
    return store.rows(c.execute("SELECT * FROM opposition ORDER BY id DESC"))


@router.get("/oppositions/{id_}/propagation", response_model=list[s.Destinataire], tags=["oppositions"])
def propagation(id_: int, c: sqlite3.Connection = Depends(con)):
    """Art. 19 (v5.3, R4.7) : clients qui ont reçu une ligne visée par l'opposition, d'après le journal des
    livraisons, avec les livraisons et les identifiants de lignes à retirer."""
    from .. import tracabilite

    try:
        return tracabilite.destinataires(c, id_)
    except LookupError as e:
        raise HTTPException(404, str(e)) from e


@router.post("/oppositions/{id_}/brouillons", response_model=s.Brouillons, tags=["oppositions"])
def brouillons_opposition(id_: int, c: sqlite3.Connection = Depends(con)):
    """Un brouillon de courriel par client concerné (``data/out/propagation/opposition-<id>/``), jamais envoyé : à
    relire et envoyer à la main."""
    from .. import tracabilite

    try:
        chemins = tracabilite.brouillons(c, id_)
    except LookupError as e:
        raise HTTPException(404, str(e)) from e
    return {"fichiers": [_relatif(p) for p in chemins]}


@router.post("/oppositions", response_model=s.Opposition, status_code=201, tags=["oppositions"])
def creer_opposition(e: s.OppositionEntree, c: sqlite3.Connection = Depends(con)):
    """Une opposition est retirée de **tous** les fichiers produits ensuite, pour tous les clients. v5.3 (R1.8) : un
    numéro RPPS est gardé sous son pseudonyme (la réponse le montre), jamais en clair ; un téléphone retire seulement
    ce numéro."""
    valeur = store.valeur_opposition(e.type, e.valeur)
    if not valeur:
        raise HTTPException(422, "Valeur vide")
    try:
        cur = c.execute("INSERT INTO opposition (type, valeur, source, recu_le, notes) VALUES (?, ?, ?, ?, ?)",
                        (e.type, valeur, e.source, store.maintenant(), e.notes))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Opposition déjà enregistrée") from None
    return _ligne(c, "opposition", cur.lastrowid)


@router.delete("/oppositions/{id_}", status_code=204, tags=["oppositions"])
def supprimer_opposition(id_: int, c: sqlite3.Connection = Depends(con)):
    """Pour corriger une saisie erronée seulement : une opposition réelle ne se retire pas."""
    _ligne(c, "opposition", id_)
    c.execute("DELETE FROM opposition WHERE id = ?", (id_,))
    return Response(status_code=204)


# --- labos (page « Recrutement ») -------------------------------------------------------------------

def _recherche(**champs) -> labos.Recherche:
    from pydantic import ValidationError

    try:
        return labos.Recherche(**champs)
    except ValidationError as exc:
        raise HTTPException(422, "; ".join(e["msg"].removeprefix("Value error, ") for e in exc.errors())) from exc


@router.get("/labos", response_model=s.ListeLabos, tags=["labos"])
def liste_labos(f: Annotated[labos.Recherche, Query()], c: sqlite3.Connection = Depends(con)):
    """Labos de prothèse dentaire importés de Sirene : filtres par profil, rayon autour d'un point (structure
    RPPS, code postal, commune ou coordonnées), score de priorité détaillé, facettes avec compteurs. Les
    entreprises opposées à la diffusion commerciale ne sont jamais renvoyées : seul leur nombre l'est."""
    try:
        return labos.rechercher(c, f)
    except labos.ReferenceIntrouvable as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/labos/export", tags=["labos"], response_class=FileResponse)
def export_labos(f: Annotated[labos.Recherche, Query()], c: sqlite3.Connection = Depends(con)):
    """Classeur XLSX de tous les labos retenus par les filtres (mêmes paramètres que la liste ; toutes pages,
    dans l'ordre du tri : ``page`` et ``taille`` sont ignorés). Les entreprises opposées n'y sont jamais."""
    try:
        path = labos.exporter(c, f)
    except labos.ReferenceIntrouvable as exc:
        raise HTTPException(404, str(exc)) from exc
    return FileResponse(path, filename=path.name,
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@router.get("/labos/carte", response_model=s.CarteLabos, tags=["labos"])
def carte_labos(f: Annotated[labos.Recherche, Query()], c: sqlite3.Connection = Depends(con)):
    """Carte de la concurrence (R7.3) : labos retenus par les filtres (toutes pages ; ``page`` et ``taille``
    ignorés), placés à leur établissement le plus proche du point de référence, avec leurs alertes concurrents encore
    valables ; plus les labos fermés qui ont une alerte dans le rayon. Les entreprises opposées n'y sont jamais."""
    try:
        return labos.carte(c, f)
    except labos.ReferenceIntrouvable as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/labos/etat-import", response_model=s.EtatImportLabos, tags=["labos"])
def etat_import_labos(c: sqlite3.Connection = Depends(con)):
    """Dernier import (``prospection labos import``), vérifications journalisées et comptes en base."""
    return labos.etat_import(c)


@router.post("/labos/import", response_model=s.Tache, status_code=202, tags=["labos"])
def lancer_import_labos(c: sqlite3.Connection = Depends(con)):
    """Met en file un import des labos de toute la France (bouton « Mettre à jour » ; le worker le fait aussi une
    fois par semaine). Un import déjà en attente ou en cours est renvoyé tel quel, jamais doublé."""
    id_, _ = labos.lancer_import(c)
    return store.tache(c, id_)


@router.get("/labos/{siren}", response_model=s.FicheLabo, tags=["labos"])
def fiche_labo(siren: str, c: sqlite3.Connection = Depends(con),
               ref_structure: str | None = None, ref_code_postal: str | None = None, ref_commune: str | None = None,
               ref_lat: float | None = None, ref_lon: float | None = None,
               rayon_km: float = Query(labos.RAYON_DEFAUT, ge=labos.RAYON_MIN, le=labos.RAYON_MAX),
               periode_jours: int = Query(labos.PERIODE_DEFAUT, ge=labos.PERIODE_MIN, le=labos.PERIODE_MAX)):
    """Fiche d'un labo (distance de chaque établissement au point de référence s'il est donné ; zone active :
    événements de cabinets dans le rayon sur la période). 404 pour une entreprise opposée à la diffusion
    commerciale."""
    r = _recherche(ref_structure=ref_structure, ref_code_postal=ref_code_postal, ref_commune=ref_commune,
                   ref_lat=ref_lat, ref_lon=ref_lon, rayon_km=rayon_km, periode_jours=periode_jours)
    try:
        return labos.fiche(c, siren, r=r)
    except (KeyError, labos.LaboExclu, labos.ReferenceIntrouvable) as exc:
        raise HTTPException(404, str(exc.args[0]) if exc.args else "introuvable") from exc


@router.post("/labos/recruter-lot", response_model=list[s.RecrutementLotLigne], tags=["labos"])
def recruter_lot(e: s.RecrutementLotEntree, c: sqlite3.Connection = Depends(con)):
    """Ajoute plusieurs labos aux prospects ; un résultat par labo (créé, déjà présent, ou refusé : opposition,
    inconnu). Aucun message n'est envoyé."""
    return labos.recruter_lot(c, [x.model_dump() for x in e.labos], motif=e.motif, ref_structure=e.ref_structure)


@router.post("/labos/{siren}/recruter", response_model=s.Recrutement, tags=["labos"],
             responses={201: {"description": "prospect créé"}, 200: {"description": "déjà dans les prospects"}})
def recruter_labo(siren: str, e: s.RecrutementEntree, response: Response, c: sqlite3.Connection = Depends(con)):
    """Ajoute le labo aux prospects (segment labo, contact à trouver à la main). Idempotent : un prospect déjà
    relié à ce SIREN est renvoyé sans modification (200) ; sinon 201. 404 pour un labo opposé."""
    try:
        p, cree = labos.recruter(c, siren, **e.model_dump())
    except (KeyError, labos.LaboExclu) as exc:
        raise HTTPException(404, str(exc.args[0])) from exc
    response.status_code = 201 if cree else 200
    return {"prospect": p, "cree": cree}


@router.get("/labos/{siren}/signaux", response_model=list[s.SignalLabo], tags=["labos"])
def signaux_labo(siren: str, c: sqlite3.Connection = Depends(con)):
    try:
        return labos.signaux(c, siren)
    except (KeyError, labos.LaboExclu) as exc:
        raise HTTPException(404, str(exc.args[0])) from exc


@router.post("/labos/{siren}/signaux", response_model=s.SignalLabo, status_code=201, tags=["labos"])
def ajouter_signal_labo(siren: str, e: s.SignalEntree, c: sqlite3.Connection = Depends(con)):
    """Signal de prospection active vu à la main, avec sa source et sa date (jamais moissonné)."""
    try:
        return labos.ajouter_signal(c, siren, type=e.type, source=e.source, date_=e.constate_le, valeur=e.valeur, note=e.note)
    except labos.SignalInvalide as exc:
        raise HTTPException(422, str(exc)) from exc
    except (KeyError, labos.LaboExclu) as exc:
        raise HTTPException(404, str(exc.args[0])) from exc


@router.delete("/labos/signaux/{id_}", status_code=204, tags=["labos"])
def supprimer_signal_labo(id_: int, c: sqlite3.Connection = Depends(con)):
    """Pour corriger une saisie erronée."""
    try:
        labos.supprimer_signal(c, id_)
    except KeyError as exc:
        raise HTTPException(404, str(exc.args[0])) from exc
    return Response(status_code=204)

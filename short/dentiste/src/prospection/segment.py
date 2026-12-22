"""Spécification de segment versionnée (dossier §3.6 ; plan v5, L2).

Une spécification décrit **ce que le client reçoit** : zone, période « apparu dans nos données »,
filtres, colonnes, format et mode. Les trois modes (ponctuel, abonnement, alerte) partagent la même
spécification. Elle est stockée telle quelle avec chaque commande (JSON) et sa ``version`` est
inscrite dans chaque fichier livré : un fichier peut être reproduit à partir de la commande et de
l'extraction utilisée.

Évolution du schéma : une nouvelle version ajoute un modèle ``SpecV<n>`` et une fonction de montée
de version dans ``MONTEES`` ; une spécification ancienne reste lisible (``charger``).

``executer`` est l'exécuteur : il s'appuie sur ``fichier.compute`` (zone, correction, contacts,
opposition) puis applique les filtres et le choix des colonnes.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import categories, conservation, fichier, profil_fichier
from .geo import DEPARTEMENTS_LOCATIF, REGIONS

VERSION = 5
TYPES_STRUCTURE = {
    "individuel": "cabinet individuel",
    "groupe": "cabinet de groupe",
    "societe": "société d'exercice",
    "centre": "centre de santé",
}
STATUTS = {"nouveau": "nouveau", "demenage": "déménagé", "existant": "existant", "detachee": "détachée"}
COLONNES_ESSENTIELLES = [
    "evenement", "priorite", "que_faire", "id_structure", "groupe_id", "type_structure", "raison_sociale", "enseigne", "adresse", "complement_adresse",
    "code_postal", "commune", "departement", "siret", "praticiens", "nb_praticiens", "telephone",
    "statut", "apparu_le", "derniere_presence_rpps", "source_et_date", "distance_km",
]
FORMATS = ("xlsx", "csv")


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ZoneDepartements(_Base):
    type: Literal["departements"] = "departements"
    codes: list[str] = Field(min_length=1, examples=[["21", "71"]])

    @field_validator("codes")
    @classmethod
    def _codes(cls, v: list[str]) -> list[str]:
        out = []
        for c in v:
            c = c.strip().upper()
            if c not in DEPARTEMENTS_LOCATIF:
                raise ValueError(f"département inconnu : {c}")
            if c not in out:
                out.append(c)
        return out


class ZoneRegion(_Base):
    type: Literal["region"] = "region"
    code: str = Field(examples=["27"])

    @field_validator("code")
    @classmethod
    def _code(cls, v: str) -> str:
        if v not in REGIONS:
            raise ValueError(f"région inconnue : {v}")
        return v


class ZoneRayon(_Base):
    type: Literal["rayon"] = "rayon"
    code_postal: str = Field(pattern=r"^\d{5}$", examples=["21000"])
    km: float = Field(gt=0, le=200, examples=[40])


class ZoneNationale(_Base):
    type: Literal["national"] = "national"


Zone = Annotated[ZoneDepartements | ZoneRegion | ZoneRayon | ZoneNationale, Field(discriminator="type")]


class Periode(_Base):
    type: Literal["apparus_entre"] = "apparus_entre"
    du: date
    au: date

    @model_validator(mode="after")
    def _ordre(self) -> "Periode":
        if self.au < self.du:
            raise ValueError("la date de fin précède la date de début")
        conservation.controler_periode(self.du, self.au)
        return self


class Filtres(_Base):
    types_structure: list[Literal["individuel", "groupe", "societe", "centre"]] | None = None
    taille_min: int | None = Field(None, ge=1, description="nombre minimal de praticiens de la structure")
    statuts: list[Literal["nouveau", "demenage", "existant", "detachee"]] | None = None
    avec_telephone: bool | None = None
    avec_email: bool | None = Field(None, description="v5.3 : aucun e-mail livré ; « avec » ne garde aucune ligne")
    avec_siret: bool | None = None
    exclure_specialites: list[str] | None = Field(None, examples=[["Orthopédie dento-faciale"]])


# v2 (v4.13, plan de classification K4, D1) : filtres sur l'événement de la structure (colonnes « evenement » et
# « sous_type » du fichier). Le fichier reste le périmètre complet sauf ``seulement_changements``.
EVENEMENTS_FICHIER = tuple(c.code for c in categories.CATEGORIES if c.dans_fichier)
SOUS_TYPES_FICHIER = tuple(s.code for c in categories.CATEGORIES if c.dans_fichier for s in c.sous_types)


class FiltresV2(Filtres):
    evenements: list[str] | None = Field(None, description="catégories à garder (" + ", ".join(EVENEMENTS_FICHIER)
                                         + ") ; « etabli » : les structures sans événement")
    sous_types: list[str] | None = Field(None, description="sous-types à garder (" + ", ".join(SOUS_TYPES_FICHIER) + ")")
    seulement_changements: bool = Field(False, description="seulement les structures avec un événement utile au labo "
                                        "(sinon le périmètre complet, avec la feuille « Changements »)")

    @field_validator("evenements")
    @classmethod
    def _evenements(cls, v):
        inconnus = [x for x in v or [] if x not in (*EVENEMENTS_FICHIER, "etabli")]
        if inconnus:
            raise ValueError(f"événements inconnus : {', '.join(inconnus)}")
        return v

    @field_validator("sous_types")
    @classmethod
    def _sous_types(cls, v):
        inconnus = [x for x in v or [] if x not in SOUS_TYPES_FICHIER]
        if inconnus:
            raise ValueError(f"sous-types inconnus : {', '.join(inconnus)}")
        return v


class Mode(_Base):
    type: Literal["ponctuel", "abonnement", "alerte"] = "ponctuel"
    frequence: Literal["quotidienne", "hebdomadaire", "mensuelle"] | None = None

    @model_validator(mode="after")
    def _frequence(self) -> "Mode":
        if self.type == "ponctuel" and self.frequence:
            raise ValueError("un achat ponctuel n'a pas de fréquence")
        if self.type != "ponctuel" and not self.frequence:
            self.frequence = "mensuelle"
        return self


class SpecV1(_Base):
    version: Literal[1] = 1
    zone: Zone
    periode: Periode | None = None
    filtres: Filtres = Field(default_factory=Filtres)
    colonnes: Literal["standard", "essentielles"] | list[str] = "standard"
    format: Literal["xlsx", "csv"] = "xlsx"
    mode: Mode = Field(default_factory=Mode)

    @field_validator("colonnes")
    @classmethod
    def _colonnes(cls, v):
        if isinstance(v, list):
            v = [c for c in v if c not in fichier.RETIREES]
            inconnues = [c for c in v if c not in fichier.COLUMNS]
            if inconnues:
                raise ValueError(f"colonnes inconnues : {', '.join(inconnues)}")
            if not v:
                raise ValueError("au moins une colonne")
        return v

    # --- dérivés ----------------------------------------------------------------------------------

    @property
    def libelle_version(self) -> str:
        return f"segment v{self.version}"

    def colonnes_livrees(self) -> list[str]:
        if self.colonnes == "standard":
            return list(fichier.COLUMNS)
        if self.colonnes == "essentielles":
            return list(COLONNES_ESSENTIELLES)
        return [c for c in fichier.COLUMNS if c in self.colonnes]       # ordre du fichier standard

    def zone_fichier(self) -> fichier.Zone:
        z = self.zone
        if isinstance(z, ZoneRayon):
            return fichier.Zone(code_postal=z.code_postal, rayon_km=z.km)
        if isinstance(z, ZoneDepartements):
            return fichier.Zone(departements=list(z.codes))
        if isinstance(z, ZoneRegion):
            return fichier.Zone(departements=list(REGIONS[z.code][1]))
        return fichier.Zone(departements=list(DEPARTEMENTS_LOCATIF))

    @property
    def licence_requise(self) -> bool:
        """Zone nationale : vendue seulement sous licence (§3.3)."""
        return isinstance(self.zone, ZoneNationale)

    def libelle_zone(self) -> str:
        z = self.zone
        if isinstance(z, ZoneRegion):
            return f"région {REGIONS[z.code][0]}"
        if isinstance(z, ZoneNationale):
            return "France entière"
        return self.zone_fichier().libelle


class SpecV2(SpecV1):
    version: Literal[2] = 2
    filtres: FiltresV2 = Field(default_factory=FiltresV2)


class SpecV3(SpecV2):
    """v3 (plan export terrain, lot 1 bis) : profil du fichier client. ``profil`` garde le nom pour mémoire, la liste
    ``colonnes`` (dans l'ordre du profil, colonnes de suivi comprises), ``libelles`` et les options sont la version
    **résolue** : la commande reste reproductible si le profil change ensuite."""
    version: Literal[3] = 3
    profil: str | None = Field(None, max_length=60)
    libelles: dict[str, str] = Field(default_factory=dict)
    commune_repli: bool = False
    id_masque: bool = False

    @field_validator("colonnes")
    @classmethod
    def _colonnes(cls, v):
        if isinstance(v, list):
            v = [c for c in v if c not in fichier.RETIREES]
            if inconnues := [c for c in v if c not in profil_fichier.CONNUES]:
                raise ValueError(f"colonnes inconnues : {', '.join(inconnues)}")
            if not v:
                raise ValueError("au moins une colonne")
        return v

    @model_validator(mode="after")
    def _libelles(self):
        cols = self.colonnes_livrees()
        if inconnus := [c for c in self.libelles if c not in cols]:
            raise ValueError(f"libellé d'une colonne non livrée : {', '.join(inconnus)}")
        entetes = [self.libelles.get(c, c) for c in cols]
        if doubles := sorted({e for e in entetes if entetes.count(e) > 1}):
            raise ValueError(f"libellé en double : {', '.join(doubles)}")
        return self

    def colonnes_livrees(self) -> list[str]:
        if isinstance(self.colonnes, list) and self.profil:
            return list(self.colonnes)                                  # ordre du profil
        if isinstance(self.colonnes, list):                             # « Choisir » : ordre du fichier standard
            return [c for c in profil_fichier.CONNUES if c in self.colonnes]
        return super().colonnes_livrees()


class SpecV4(SpecV3):
    """v4 (plan export terrain, suite du lot 1 bis) : options ``telephone_lisible`` et ``tri_priorite`` du profil."""
    version: Literal[4] = 4
    telephone_lisible: bool = False
    tri_priorite: bool = False


# v5 (v5.3, R4.6) : le fichier ne livre plus que les structures livrables (D14) ; plus de cabinets individuels ni de
# structures détachées à filtrer, plus de colonne interdite
TYPES_STRUCTURE_V5 = ("groupe", "societe", "centre")
STATUTS_V5 = ("nouveau", "demenage", "existant")


class FiltresV5(FiltresV2):
    types_structure: list[Literal[TYPES_STRUCTURE_V5]] | None = None
    statuts: list[Literal[STATUTS_V5]] | None = None


class SpecV5(SpecV4):
    """v5 (v5.3, R4.6) : périmètre livrable seulement ; colonnes limitées à ``fichier.COLONNES_CLIENT``."""
    version: Literal[5] = 5
    filtres: FiltresV5 = Field(default_factory=FiltresV5)

    def colonnes_livrees(self) -> list[str]:
        if self.colonnes == "standard":
            return fichier.colonnes_client()
        if self.colonnes == "essentielles":
            return [c for c in COLONNES_ESSENTIELLES if c in fichier.colonnes_client()]
        from . import conformite, obligations

        cols = super().colonnes_livrees()
        if not obligations.individuels_livres():                    # D18 : noms seulement avec la page publiée
            cols = [c for c in cols if c not in conformite.AUTORISEES_D18]
        return cols


def _vers_v5(d: dict) -> dict:
    """v4 -> v5 : colonnes interdites, cabinets individuels et structures détachées retirés en silence (une commande
    ancienne reste relisible ; une liste vide redevient « tout »)."""
    d = {**d, "version": 5}
    if isinstance(d.get("colonnes"), list):
        d["colonnes"] = [c for c in d["colonnes"] if c in profil_fichier.CONNUES] or "standard"
    d["libelles"] = {k: v for k, v in (d.get("libelles") or {}).items() if k in profil_fichier.CONNUES}
    if not isinstance(d.get("colonnes"), list):
        d["libelles"], d["profil"] = {}, d.get("profil")
    f = dict(d.get("filtres") or {})
    for cle, gardes in (("types_structure", TYPES_STRUCTURE_V5), ("statuts", STATUTS_V5)):
        if f.get(cle):
            f[cle] = [x for x in f[cle] if x in gardes] or None
    d["filtres"] = f
    return d


Spec = SpecV5
# version n -> fonction qui rend la version n+1 ; v1 -> v2 : mêmes champs, nouveaux filtres absents (tout garder) ;
# v2 -> v3 : pas de profil (colonnes et libellés d'avant) ; v3 -> v4 : téléphones E.164, ordre du fichier standard
MONTEES: dict[int, Callable[[dict], dict]] = {1: lambda d: {**d, "version": 2}, 2: lambda d: {**d, "version": 3},
                                              3: lambda d: {**d, "version": 4}, 4: _vers_v5}


def charger(data: dict[str, Any] | Spec) -> Spec:
    """Lit une spécification (dict JSON), en montant les anciennes versions jusqu'à la courante."""
    if isinstance(data, BaseModel):
        return data
    d = dict(data)
    v = d.setdefault("version", VERSION)
    if not isinstance(v, int) or v < 1 or v > VERSION:
        raise ValueError(f"version de spécification inconnue : {v} (courante : {VERSION})")
    while d["version"] < VERSION:
        d = MONTEES[d["version"]](d)
    return Spec.model_validate(d)


# --- exécution ------------------------------------------------------------------------------------

def _garder(spec: Spec, idx: dict[str, int]) -> Callable[[list], bool]:
    f = spec.filtres
    types = {TYPES_STRUCTURE[t] for t in f.types_structure} if f.types_structure else None
    statuts = {STATUTS[s] for s in f.statuts} if f.statuts else None
    exclus = [x.lower() for x in f.exclure_specialites or []]
    code_ev = {c.libelle: c.code for c in (*categories.CATEGORIES, categories.ETABLI)}
    code_st = {s.libelle: s.code for c in categories.CATEGORIES if c.dans_fichier for s in c.sous_types}
    evs = set(getattr(f, "evenements", None) or [])
    sts = set(getattr(f, "sous_types", None) or [])
    seulement = getattr(f, "seulement_changements", False)

    def ok(r: list) -> bool:
        if types and r[idx["type_structure"]] not in types:
            return False
        if f.taille_min and (r[idx["nb_praticiens"]] or 0) < f.taille_min:
            return False
        if statuts and r[idx["statut"]] not in statuts:
            return False
        if f.avec_telephone is not None and (r[idx["a_telephone"]] == "oui") != f.avec_telephone:
            return False
        if f.avec_email:                                   # v5.3 (R1.5) : aucun e-mail livré
            return False
        if f.avec_siret is not None and bool(r[idx["siret"]]) != f.avec_siret:
            return False
        ev = code_ev.get(r[idx["evenement"]], "etabli")
        if seulement and ev == "etabli":
            return False
        if evs and ev not in evs:
            return False
        if sts and code_st.get(r[idx["sous_type"]] or "") not in sts:
            return False
        spe = (r[idx["specialites"]] or "").lower()
        return not any(x in spe for x in exclus)

    return ok


def executer(spec: Spec, *, pr=None, opposition=None, network: bool = True, siret: bool = True,
             memoriser: bool = False):
    """(périmètre, lignes au format ``fichier.COLUMNS`` après filtres, statistiques)."""
    from .fichier import COLUMNS, compute

    periode = (spec.periode.du, spec.periode.au) if spec.periode else None
    pr, rows, stats = compute(spec.zone_fichier(), periode=periode, opposition=opposition, network=network,
                              siret=siret, pr=pr, memoriser=memoriser)
    idx = {c: i for i, c in enumerate(COLUMNS)}
    avant = len(rows)
    rows = [r for r in rows if _garder(spec, idx)(r)]
    stats = {**stats, "structures": len(rows), "sites": len({r[idx["groupe_id"]] for r in rows}),
             "retirees_filtres": avant - len(rows)}
    return pr, rows, stats


def projeter(spec: Spec, rows: list[list]) -> tuple[list[str], list[list]]:
    """Colonnes livrées et lignes réduites à ces colonnes."""
    cols = spec.colonnes_livrees()
    pos = [fichier.COLUMNS.index(c) if c in fichier.COLUMNS else None for c in cols]   # suivi : vide
    return cols, [[None if i is None else r[i] for i in pos] for r in rows]


def resume_filtres(spec: Spec) -> str:
    """Les filtres en clair, pour la page de garde."""
    f, out = spec.filtres, []
    if f.types_structure:
        out.append("types : " + ", ".join(TYPES_STRUCTURE[t] for t in f.types_structure))
    if f.taille_min:
        out.append(f"au moins {f.taille_min} praticien(s)")
    if f.statuts:
        out.append("statuts : " + ", ".join(STATUTS[x] for x in f.statuts))
    for nom, v in (("téléphone", f.avec_telephone), ("e-mail", f.avec_email), ("SIRET", f.avec_siret)):
        if v is not None:
            out.append(f"{'avec' if v else 'sans'} {nom}")
    if f.exclure_specialites:
        out.append("hors " + ", ".join(f.exclure_specialites))
    if getattr(f, "seulement_changements", False):
        out.append("seulement les structures avec un changement")
    if getattr(f, "evenements", None):
        out.append("événements : " + ", ".join(categories.PAR_CODE[c].libelle for c in f.evenements))
    if getattr(f, "sous_types", None):
        out.append("sous-types : " + ", ".join(categories.SOUS_TYPES[s][1].libelle for s in f.sous_types))
    return " ; ".join(out)


def produire(spec: Spec, *, commande: str | None = None, out_dir=None, pr=None, opposition=None,
             network: bool = True, siret: bool = True, apercu: bool = False, destinataire: str | None = None):
    """Écrit le fichier d'une spécification : (chemin du fichier principal, statistiques).

    v5.3 (R1.1) : le fichier livre encore des noms de praticiens et des cabinets individuels ; il est suspendu jusqu'à
    R4. ``apercu`` : même contenu pour vérification, à part (``data/out/apercu-fichier/``), fichiers préfixés
    ``APERCU-`` et mention « NE PAS ENVOYER »."""
    from . import DATA_DIR, conformite

    if not apercu and not (destinataire or "").strip():
        raise ValueError("un fichier livré a un destinataire (filigrane et journal des livraisons, R4.7)")
    if not apercu:
        from . import obligations

        obligations.exiger_page()             # avertit seulement depuis D17 (phase de test)
    zone = spec.zone_fichier()
    pr, rows, stats = executer(spec, pr=pr, opposition=opposition, network=network, siret=siret)
    rows, indices, ecartes, signaux_ = fichier.livrer(pr, rows, periode=(spec.periode.du, spec.periode.au) if spec.periode
                                            else None)
    stats = {**stats, "structures": len(rows), "sites": len({r[fichier.COLUMNS.index("groupe_id")] for r in rows})}
    slug = {"region": f"region-{getattr(spec.zone, 'code', '')}", "national": "national"}.get(spec.zone.type, zone.slug)
    out = out_dir or DATA_DIR / "out" / ("apercu-fichier" if apercu else "fichiers") / (commande or slug) / pr.snapshot
    xlsx = fichier.write(out, f"{'APERCU-' if apercu else ''}cabinets-dentaires-{slug}", rows, pr=pr, zone=zone,
                         stats=stats, avertissement=conformite.APERCU if apercu else None, destinataire=destinataire,
                         periode=(spec.periode.du, spec.periode.au) if spec.periode else None, commande=commande,
                         siret=siret, colonnes=spec.colonnes_livrees(), spec_version=spec.libelle_version,
                         zone_libelle=spec.libelle_zone(), filtres=resume_filtres(spec) or None,
                         libelles=spec.libelles, commune_repli=spec.commune_repli, id_masque=spec.id_masque,
                         profil=spec.profil, telephone_lisible=spec.telephone_lisible,
                         tri_priorite=spec.tri_priorite, client=True, indices=indices, ecartes=ecartes,
                         signaux=signaux_)
    principal = xlsx if spec.format == "xlsx" else xlsx.with_suffix(".csv")
    i = {c: k for k, c in enumerate(fichier.COLUMNS)}
    ids = [r[i["id_structure"]] for r in rows]
    lignes = [{"id_structure": r[i["id_structure"]], "siret": r[i["siret"]], "telephone": r[i["telephone"]]}
              for r in rows]
    return principal, {**stats, "extraction": pr.snapshot, "dossier": str(out), "ids": ids, "lignes": lignes}


def prix(spec: Spec, sites: int, grille: dict | None = None) -> dict:
    """Prix d'une spécification (hypothèses du dossier §3.8, en € HT) : palier par sites distincts
    livrés, un seul palier pour plusieurs départements (règle la plus favorable au client) ; zone
    nationale sur licence (devis) ; abonnement ou alerte : prix mensuel en plus."""
    from .vente import prix_fichier, vendeur

    g = grille or vendeur()["prix"]
    if spec.licence_requise:
        return {"palier": None, "fichier_ht": None, "mensuel_ht": None, "regle": "zone nationale : licence sur devis"}
    palier, montant = prix_fichier(spec.zone_fichier(), sites, g)
    mensuel = None
    if spec.mode.type != "ponctuel":
        rapide = spec.mode.type == "alerte" and spec.mode.frequence in ("quotidienne", "hebdomadaire")
        mensuel = g["alerte_rapide"] if rapide else g["abonnement"]
    regle = ("rayon : palier selon les sites distincts" if spec.zone.type == "rayon"
             else "un seul palier sur le total des sites distincts (règle la plus favorable au client)")
    return {"palier": palier, "fichier_ht": montant, "mensuel_ht": mensuel, "regle": regle}


def apercu(spec: Spec, *, pr=None, opposition=None) -> dict:
    """Ce que le client recevrait, sans appel réseau (caches seulement) : sites, remplissage par
    source, prix, lignes retirées. Les comptes sont ceux du fichier produit sur la même extraction,
    à la recherche SIRET près (le fichier interroge l'API pour les SIRET absents du cache)."""
    from .fichier import COLUMNS, remplissage

    pr, rows, stats = executer(spec, pr=pr, opposition=opposition, network=False, siret=True, memoriser=True)
    idx = {c: i for i, c in enumerate(COLUMNS)}
    # v5.3 (R4.6) : ce que le fichier livrerait (structures livrables), sans calculer les indices
    rows, _, ecartes, _ = fichier.livrer(pr, rows, periode=(spec.periode.du, spec.periode.au) if spec.periode else None,
                                      avec_indices=False)
    stats = {**stats, "structures": len(rows), "sites": len({r[idx["groupe_id"]] for r in rows})}
    contacts: dict[str, dict] = {}
    for champ, source, n, _pct, n_sites, pct_sites in remplissage(rows):
        c = contacts.setdefault(champ, {"sites": 0, "pct_sites": 0.0, "par_source": []})
        if source == "toutes sources" or champ == "telephone_gestionnaire":   # une seule source pour ce champ
            c["sites"], c["pct_sites"] = n_sites, pct_sites
        else:
            c["par_source"].append({"source": source, "sites": n_sites, "pct_sites": pct_sites})
    return {
        "extraction": pr.snapshot,
        "archive_depuis": pr.archive_start,
        "zone": spec.libelle_zone(),
        "structures": stats["structures"],
        "sites": stats["sites"],
        "nouveaux": len({r[idx["groupe_id"]] for r in rows if r[idx["statut"]] == "nouveau"}),
        "en_indice": ecartes.get("en indice par commune", 0),
        "retirees_opposition": stats["retirees_opposition"],
        "retirees_filtres": stats["retirees_filtres"],
        "contacts": contacts,
        "prix": prix(spec, stats["sites"]),
        "licence_requise": spec.licence_requise,
        "colonnes": spec.colonnes_livrees(),
        "version_spec": spec.version,
    }

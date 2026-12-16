"""Export XLSX des mouvements de cabinets pour un labo (plans/plan-export-historique-labo.md, lot 3 : H5 et H6).

``ConfigExport`` est la seule source des réglages : API, page Historique et commande ``historique-export``. Quatre
feuilles : « À faire » (vue courte, à remplir par le labo), « Détail » (tout, pour vérifier), « Guide », « Lisez-moi ».

Toutes les colonnes sont exportables dans les deux versions (décision de l'auteur du 15/12/2026, pour tester le format
avant l'avocat ; numéro RPPS et opposition compris). Par défaut : version ``client``, les colonnes ``defaut`` ; version
``interne``, toutes. Une colonne inconnue est refusée, jamais retirée en silence. Une incertitude est toujours signalée :
``fiabilite`` est livrée même décochée, comme ``id_mouvement`` (masquée), qui permet de retrouver ses lignes d'un fichier
à l'autre. La version client retire toujours les lignes des personnes qui ont refusé d'être contactées.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import DATA_DIR, categories, historique, mouvements


@dataclass(frozen=True)
class Colonne:
    code: str
    champ: str | None             # None : à remplir par le labo
    aide: str = ""                # « Lisez-moi » et fenêtre d'export
    titre: str = ""               # en-tête, si différent du code
    largeur: int = 14
    zone: bool = False            # seulement quand une zone est choisie
    defaut: bool = True
    obligatoire: bool = False
    masquee: bool = False

    @property
    def entete(self) -> str:
        return self.titre or self.code


_PRATICIEN = "Praticien concerné. Une ligne par praticien et par mouvement ; vide : le mouvement concerne tout le cabinet."
_FIABILITE = " ".join(f"{lib} : {texte}" for lib, texte in categories.FIABILITES.values())
_TELEPHONE = ("Numéro du cabinet : celui du registre, sinon un numéro complété (annuaire santé Ameli, vérification "
              "manuelle) ; « telephone_source » dit d'où il vient. Absent, « telephone_info » dit pourquoi.")
_TEL_SOURCE = ("D'où vient le numéro : « RPPS » (registre public), sinon la source et sa date. À citer si la personne "
               "demande d'où vous tenez ses coordonnées.")
_ANCIEN_TEL = ("Numéro de l'ancien cabinet : le dernier inscrit au registre, sinon un numéro complété (annuaire santé "
               "Ameli, vérification manuelle) ; « telephone_ancien_cabinet_source » dit d'où il vient.")
_ANCIEN_SOURCE = "D'où vient le numéro de l'ancien cabinet : « RPPS », sinon la source et sa date."
_DISTANCE = ("À vol d'oiseau, entre centres de communes, jusqu'à l'adresse actuelle. Commune inconnue : jusqu'au centre du "
             "code postal, donc approximative.")
_ID = "Colonne masquée. Identifiant stable d'un mouvement, le même d'un fichier à l'autre : pour retrouver vos notes."
RESULTATS = ("à rappeler", "rendez-vous", "pas intéressé", "ne plus contacter")

A_FAIRE = (
    Colonne("date", "jour", "Date de publication du registre où le changement est vu, pas la date réelle.", largeur=12),
    Colonne("evenement", "phrase", "Ce qui s'est passé, en une phrase.", largeur=58),
    Colonne("praticien", "qui", "Praticien concerné, sinon le cabinet.", largeur=28),
    Colonne("raison_sociale", "raison_sociale", "Nom du cabinet.", largeur=34, defaut=False),
    Colonne("adresse", "adresse", "Adresse actuelle.", largeur=34, defaut=False),
    Colonne("commune", "commune", "Vide : plusieurs communes possibles pour ce code postal.", largeur=20),
    Colonne("distance_km", "distance_km", _DISTANCE, largeur=12, zone=True),
    Colonne("telephone", "telephone", _TELEPHONE, largeur=16),
    Colonne("telephone_source", "telephone_source", _TEL_SOURCE, largeur=24),
    Colonne("telephone_info", "telephone_info", "Pourquoi le numéro manque.", largeur=20),
    Colonne("telephone_ancien_cabinet", "telephone_ancien_cabinet", _ANCIEN_TEL, largeur=18, defaut=False),
    Colonne("telephone_ancien_cabinet_source", "telephone_ancien_cabinet_source", _ANCIEN_SOURCE, largeur=24,
            defaut=False),
    Colonne("action", "action", "Ce que vous pouvez faire pour cette ligne, selon que le cabinet est votre client ou non.",
            largeur=58),
    Colonne("votre_client", None, "À remplir par vous : le fichier ne sait pas qui sont vos clients.", "votre client ?", 14),
    Colonne("fiabilite", "fiabilite_libelle", _FIABILITE, largeur=12, obligatoire=True),
    Colonne("contacte_le", None, "À remplir par vous.", "contacté le", 14),
    Colonne("resultat", None, "À remplir par vous.", "résultat", 18),
    Colonne("id_mouvement", "id_mouvement", _ID, largeur=18, obligatoire=True, masquee=True),
)
DETAIL = (
    Colonne("evenement", "categorie_libelle", "Feuille « Guide » : ce que cela veut dire, ce que vous pouvez en faire et un "
                                              "exemple inventé.", largeur=22),
    Colonne("sous_type", "sous_type_libelle", largeur=22),
    Colonne("priorite", "priorite", "1 : à appeler d'abord (avis de l'auteur du fichier, pas une mesure).", largeur=9),
    Colonne("action", "action", "Ce que vous pouvez faire pour cette ligne.", largeur=55),
    Colonne("entre_le", "jour_precedent", "Avec « et_le » : les deux publications du registre qui encadrent le changement. Le "
                                          "registre ne donne pas la date réelle.", largeur=12),
    Colonne("et_le", "jour", largeur=12),
    Colonne("praticien", "praticien", _PRATICIEN, largeur=28),
    Colonne("raison_sociale", "raison_sociale", largeur=36), Colonne("enseigne", "enseigne", largeur=20),
    Colonne("type_structure", "type_structure", largeur=20), Colonne("adresse", "adresse", largeur=36),
    Colonne("complement_adresse", "complement_adresse", largeur=22),
    Colonne("etablissement", "etablissement", historique.ETABLISSEMENT_TEXTE, largeur=20),
    Colonne("code_postal", "code_postal"),
    Colonne("commune", "commune", "Reconstituée quand le registre ne donne que le code postal ; « commune_source » dit "
                                  "comment. Vide : plusieurs communes possibles.", largeur=20),
    Colonne("departement", "departement"),
    Colonne("distance_km", "distance_km", _DISTANCE, zone=True),
    Colonne("dans_zone", "dans_zone", "Adresse actuelle du cabinet. Une ligne est gardée si l'ancienne ou la nouvelle "
                                      "adresse est dans la zone.", zone=True),
    Colonne("telephone", "telephone", _TELEPHONE, largeur=16),
    Colonne("telephone_source", "telephone_source", _TEL_SOURCE, largeur=30),
    Colonne("telephone_info", "telephone_info", largeur=22),
    Colonne("ancien_cabinet", "ancien_cabinet", largeur=45),
    Colonne("telephone_ancien_cabinet", "telephone_ancien_cabinet", _ANCIEN_TEL, largeur=20),
    Colonne("telephone_ancien_cabinet_source", "telephone_ancien_cabinet_source", _ANCIEN_SOURCE, largeur=30),
    Colonne("fiabilite", "fiabilite_libelle", _FIABILITE, obligatoire=True),
    Colonne("detail", "detail", "Ce que montre le registre, en clair.", largeur=60),
    Colonne("nb_evenements_lieu", "nb_evenements_lieu", "Mouvements de la même commune (sinon du même code postal) dans ce "
                                                        "fichier."),
    Colonne("statut_structure", "statut_structure", "Dernière présence connue du cabinet (présente, absente, détachée, "
                                                    "disparue, remplacée)."),
    Colonne("opposition", "opposition", "« oui » : ne pas contacter, ne pas transmettre. Toujours « non » en version "
                                        "client : ces lignes en sont retirées.", defaut=False),
    Colonne("commune_source", "commune_source", largeur=26),
    Colonne("changement_rpps", "changement_rpps", "Ce que le registre montre, d'où l'événement est déduit ; à garder pour "
                                                  "vérifier.", largeur=22),
    Colonne("code_changement_rpps", "type"), Colonne("id_structure", "id_structure", largeur=18),
    Colonne("id_precedent", "id_precedent", largeur=18),
    Colonne("sirene", "sirene", "Répertoire Sirene de l'Insee, indépendant du registre : date de création de "
                                "l'établissement, fermeture, ou départ encore actif. Une création à la même adresse ou "
                                "une fermeture confirme le changement (fiabilité « sûr »).", largeur=34),
    Colonne("siret", "siret", "SIRET du cabinet (registre, sinon retrouvé dans Sirene).", largeur=16, defaut=False),
    Colonne("ameli", "ameli", "Annuaire santé Ameli : à la même adresse avant ou après le registre. Pas une source "
                              "indépendante du registre.", largeur=40),
    Colonne("regle_classement", "regle_classement", "Déménagement : comment les deux adresses ont été comparées (même rue "
                                                    "autre numéro, autre voie…). À garder pour vérifier.", largeur=24),
    Colonne("distance_adresses_m", "distance_adresses_m", "Déménagement : distance entre les deux adresses, en mètres, "
                                                          "quand la Base adresse nationale les trouve toutes deux. Une "
                                                          "information, pas une preuve de déménagement.", largeur=14),
    Colonne("id_mouvement", "id_mouvement", _ID, largeur=18, obligatoire=True, masquee=True),
    Colonne("rpps", "rpps", "Numéro RPPS du praticien concerné.", defaut=False),
)
# catégories absentes de « À faire » : rien à y faire dans l'immédiat, elles restent dans « Détail »
HORS_A_FAIRE = ("contact", "administratif")


class FiltresMouvements(BaseModel):
    """Filtres de ``GET /v1/mouvements`` et de l'export. Sans commune : France entière."""
    model_config = ConfigDict(extra="forbid")

    type: list[str] | None = Field(None, description="changements RPPS (types techniques)")
    du: date | None = None
    au: date | None = None
    departement: list[str] | None = None
    categorie: list[Literal[categories.CODES_EVENEMENT]] | None = None
    sous_type: list[Literal[categories.CODES_SOUS_TYPE]] | None = None
    code_commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="commune du labo (code INSEE, "
                                     "GET /v1/zones/communes) : centre de la zone ; vide : France entière")
    rayon_km: float = Field(mouvements.RAYON_DEFAUT, gt=0, le=300, description="rayon à vol d'oiseau ; sans effet sans "
                                                                              "commune")
    administratif: bool = Field(False, description="garder les changements d'écriture du RPPS")
    tri: Literal[mouvements.TRIS] = Field("date", description="date : plus récents d'abord ; lieu : communes qui ont le plus "
                                          "de mouvements d'abord ; depart : départs d'abord")

    @field_validator("type")
    @classmethod
    def _types(cls, v):
        if inconnus := [t for t in v or [] if t not in historique.TYPES_EVENEMENT]:
            raise ValueError(f"Type d'événement inconnu : {', '.join(inconnus)}")
        return v

    @field_validator("code_commune")
    @classmethod
    def _commune(cls, v):
        if v and v not in mouvements.communes().ref:
            raise ValueError(f"Commune inconnue : {v}")
        return v

    @property
    def zone(self) -> mouvements.Zone | None:
        return mouvements.Zone(self.code_commune, self.rayon_km) if self.code_commune else None

    @property
    def par_defaut(self) -> bool:
        """Ni événement ni sous-type demandé : les événements affichés par défaut sur la page (arrivées à confirmer
        masquées, décision D4 ; administratif selon sa case)."""
        return not self.categorie and not self.sous_type

    def arguments(self) -> dict:
        """Arguments de ``mouvements.lister``."""
        return {"zone": self.zone, "du": self.du, "au": self.au, "types": self.type, "departements": self.departement,
                "categories_": list(categories.CODES_PAR_DEFAUT) if self.par_defaut else self.categorie,
                "sous_types": self.sous_type, "administratif": self.administratif, "tri": self.tri}


def _choisir(tableau: tuple[Colonne, ...], voulues: list[str] | None, version: str, avec_zone: bool) -> list[Colonne]:
    """Colonnes livrées, dans l'ordre du tableau. Une colonne de zone n'existe que si une zone est choisie. Sans choix :
    les colonnes par défaut en version client, toutes en version interne."""
    def voulue(c: Colonne) -> bool:
        if voulues is not None:
            return c.code in voulues
        return version == "interne" or c.defaut
    return [c for c in tableau if (avec_zone or not c.zone) and (c.obligatoire or voulue(c))]


class ConfigExport(FiltresMouvements):
    """Réglages de l'export. Par défaut : toute la période, toutes les feuilles, colonnes habituelles."""
    version: Literal[mouvements.VERSIONS] = Field("client", description="client : lignes opposées retirées ; interne : "
                                                  "toutes les lignes et, par défaut, toutes les colonnes")
    a_faire: bool = Field(True, description="feuille « À faire »")
    guide: bool = Field(True, description="feuille « Guide »")
    colonnes_a_faire: list[str] | None = Field(None, description="colonnes à livrer, dans les deux versions (GET /v1/referentiels : "
                                               "export_mouvements) ; vide : celles par défaut (toutes en version interne)")
    colonnes_detail: list[str] | None = Field(None, description="idem pour « Détail »")

    @model_validator(mode="after")
    def _colonnes(self):
        for tableau, voulues in ((A_FAIRE, self.colonnes_a_faire), (DETAIL, self.colonnes_detail)):
            if voulues is None:
                continue
            connues = {c.code: c for c in tableau}
            if inconnues := [v for v in voulues if v not in connues]:
                raise ValueError(f"Colonne inconnue : {', '.join(inconnues)}")
        return self

    def feuille_a_faire(self) -> list[Colonne]:
        return _choisir(A_FAIRE, self.colonnes_a_faire, self.version, self.zone is not None)

    def feuille_detail(self) -> list[Colonne]:
        return _choisir(DETAIL, self.colonnes_detail, self.version, self.zone is not None)


def referentiel() -> dict:
    """Colonnes proposées, pour la fenêtre d'export (les mêmes dans les deux versions)."""
    return {nom: [{"code": c.code, "libelle": c.entete, "aide": c.aide, "defaut": c.defaut, "obligatoire": c.obligatoire,
                   "zone": c.zone} for c in tableau]
            for nom, tableau in (("a_faire", A_FAIRE), ("detail", DETAIL))}


def _valeur(c: Colonne, m: dict):
    v = m[c.champ] if c.champ else None
    if c.champ == "distance_km" and v is None:
        return "inconnue"
    if isinstance(v, bool):
        return "oui" if v else "non"
    return v


def _phrase(m: dict) -> str:
    """« Départ, sans successeur. Dr X … » : l'événement et son détail en une cellule."""
    st = m["sous_type_libelle"]
    prefixe = {"depart": "Départ", "installation": "Installation"}.get(m["categorie"])
    return f"{f'{prefixe}, {st[0].lower()}{st[1:]}' if prefixe else st}. {m['detail']}".strip()


def _feuille(wb, titre: str, cols: list[Colonne], lignes: list[dict], vide: str):
    from openpyxl.styles import Alignment

    from .export import add_table_sheet

    ws = add_table_sheet(wb, titre, [c.entete for c in cols], [[_valeur(c, m) for c in cols] for m in lignes],
                         widths={c.entete: c.largeur for c in cols},
                         choices={c.entete: v for c in cols for code, v in (("votre_client", ("oui", "non")), ("resultat", RESULTATS))
                                  if c.code == code and lignes})
    for i, c in enumerate(cols, start=1):
        lettre = ws.cell(1, i).column_letter
        ws.column_dimensions[lettre].hidden = c.masquee
        for (cellule,) in ws.iter_rows(min_row=2, min_col=i, max_col=i):
            cellule.alignment = Alignment(wrap_text=c.largeur >= 45, vertical="top", horizontal="left")
            if isinstance(cellule.value, date) or c.code == "contacte_le":
                cellule.number_format = "DD/MM/YYYY"
    # hauteur calculée : les tableurs coupent souvent la dernière ligne d'un texte renvoyé à la ligne
    for n, m in enumerate(lignes, start=2):
        nb = max((-(-len(str(_valeur(c, m) or "")) // int(c.largeur * 0.85)) for c in cols if c.largeur >= 45), default=1)
        ws.row_dimensions[n].height = 15 * max(nb, 1)
    if not lignes:
        ws["A2"] = vide
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    return ws


def exporter(config: ConfigExport | None = None, *, oppositions: Iterable[Path | None] = (), path: Path | None = None) -> Path:
    """Classeur XLSX des mouvements filtrés, sans limite. ``oppositions`` : listes en plus de la liste commune."""
    from openpyxl import Workbook

    from .export import add_cover_sheet, date_courte

    config = config or ConfigExport()
    zone, interne = config.zone, config.version == "interne"
    r = mouvements.lister(**config.arguments(), version=config.version, oppositions=oppositions)
    lignes = r["mouvements"]
    courtes = [{**m, "phrase": _phrase(m), "qui": m["praticien"] or m["raison_sociale"] or m["enseigne"]}
               for m in lignes if m["categorie"] not in HORS_A_FAIRE and not m["opposition"]]
    courtes.sort(key=lambda m: mouvements.ORDRE_DEPART.index(m["categorie"]))       # tri stable : les plus récents d'abord
    admin = config.administratif or "administratif" in (config.categorie or [])
    etat = historique.etat_courant() or {}
    aujourd_hui = date.today().isoformat()
    path = path or DATA_DIR / "out" / "historique" / (
        f"historique-{config.version}-{f'{zone.code_commune}-{zone.rayon_km:g}km-' if zone else ''}{aujourd_hui}.xlsx")
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    wb.remove(wb.active)
    cols_a_faire, cols_detail = config.feuille_a_faire(), config.feuille_detail()
    if config.a_faire:
        _feuille(wb, "À faire", cols_a_faire, courtes, "Rien à faire dans cette zone et cette période.")
    _feuille(wb, "Détail", cols_detail, lignes, "Aucun mouvement dans cette zone et cette période.")
    if config.guide:
        categories.ajouter_guide(wb, categories.guide_mouvements(administratif=admin), index=len(wb.sheetnames))

    filtres = " ; ".join(x for x in (
        "événements : " + ", ".join(categories.PAR_CODE[c].libelle for c in config.categorie) if config.categorie else "",
        "sous-types : " + ", ".join(categories.SOUS_TYPES[s][1].libelle for s in config.sous_type) if config.sous_type else "",
        "changements RPPS : " + ", ".join(historique.LIBELLES.get(t, t) for t in config.type) if config.type else "",
        "départements : " + ", ".join(config.departement) if config.departement else "",
    ) if x) or "aucun : événements affichés par défaut (arrivées dans une équipe à confirmer masquées)"
    p1, p2 = etat.get("premiere"), etat.get("derniere")
    debut = max(config.du.isoformat() if config.du else "", p1 or "")
    fin = min(config.au.isoformat() if config.au else "9999", p2 or "9999")
    if interne:
        opp = (f"{sum(m['opposition'] for m in lignes)} ligne(s) signalée(s) dans la colonne « opposition » de « Détail », "
               "absente(s) de « À faire » : ne pas contacter, ne pas transmettre")
        if r["sirets_opposition_inconnus"]:
            opp += (f". {r['sirets_opposition_inconnus']} opposition(s) par SIRET sans correspondance dans le RPPS : à "
                    "vérifier à la main")
    else:
        opp = f"{r['retires_opposition']} ligne(s) retirée(s) : personnes qui ont refusé d'être contactées"
    completes = [s for m in lignes for s in (m["telephone_source"], m["telephone_ancien_cabinet_source"])
                 if s not in (None, "RPPS")]
    aides, vues = [], set()
    for c in (*(cols_a_faire if config.a_faire else ()), *cols_detail):
        if c.aide and c.code not in vues:
            vues.add(c.code)
            aides.append((c.entete, c.aide))
    wb.active = wb.index(wb.create_sheet())
    add_cover_sheet(wb, "Lisez-moi", [
        ("Mouvements de cabinets dentaires", "Version interne : ne pas transmettre (lignes des personnes opposées comprises)."
         if interne else "Changements repérés en comparant les publications successives d'un registre public."),
        ("Zone", r["zone"] or "France entière"),
        ("Période", f"du {date_courte(debut)} au {date_courte(fin)}" if debut and fin != "9999" else "aucune extraction"),
        ("Filtres", filtres),
        ("Lignes « Administratif »", "affichées dans « Détail »" if admin
         else "masquées (changements d'écriture sans réalité sur le terrain)"),
        ("Opposition", opp),
        ("Lignes", str(len(lignes))),
        *([("Lignes dans « À faire »", f"{len(courtes)} (sans les contacts mis à jour ; les départs d'abord)")]
          if config.a_faire else []),
        ("Export du", date_courte(aujourd_hui)),
        ("Source", "RPPS : registre public des professionnels de santé, publié par l'Agence du numérique en santé"
                   + (f" ; dernière extraction utilisée : {date_courte(p2)}." if p2 else ".")
                   + " Il ne donne jamais la raison d'un changement."),
        ("Justesse mesurée", categories.JUSTESSE_MESUREE),
        *([("Téléphones complétés", f"{len(completes)} numéro(s) absent(s) du registre, repris de : "
                                    + ", ".join(sorted({s.split(' – ')[0] for s in completes})) + ".")] if completes else []),
        # à faire valider par un avocat avant tout envoi (dossier, section 3.14)
        ("Avant de contacter", "Ces lignes concernent des personnes. Dites d'où viennent leurs coordonnées (colonne "
                               "« telephone_source » : le RPPS, registre public, ou l'annuaire santé Ameli de l'Assurance "
                               "maladie) ; si quelqu'un refuse d'être contacté, notez-le et ne le recontactez plus."),
        *([("Vos notes", "Chaque export est un nouveau fichier : les colonnes à remplir y sont vides. Gardez l'ancien ; la "
                         "colonne masquée « id_mouvement » permet de retrouver une ligne d'un fichier à l'autre.")]
          if config.a_faire else []),
        ("Colonnes", ""), *aides])
    wb.active = 0
    wb.save(path)
    return path

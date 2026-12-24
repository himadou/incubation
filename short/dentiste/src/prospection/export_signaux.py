"""Export client des signaux de structures (v5.3, ``plans/plan-conformite-rgpd-v5.md``, R4.5).

Remplace la version client de l'export de l'historique (``export_mouvements``, qui nomme des praticiens et ne sert plus
qu'à l'auteur, profil Interne). Feuilles : « Signaux », « Indices par commune », « Guide », « Lisez-moi ».

Deux profils intégrés, sans aucune donnée nominative de praticien (tableau « Exports et colonnes » du document de
l'auteur) : **Terrain** (défaut) et **Complet** (Terrain + SIRET, FINESS, sources et dates, première apparition ; jamais
de numéro RPPS). « Site web », « groupe » et « gestionnaire » n'ont pas encore de source pour les signaux : colonnes
absentes. Les colonnes de suivi sont à listes fermées (aucun texte libre sur une personne). Chaque classeur passe par
``conformite.controler`` avant d'être gardé.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import DATA_DIR, RAW_DIR, conformite, conservation, obligations, sans_nom, signaux

RESULTATS = ("à contacter", "intéressé", "pas intéressé", "rappeler le", "opposition")
NIVEAUX = {"commune": "commune", "epci": "intercommunalité", "departement": "département"}
# justesse mesurée par fiabilité livrée (D2 ; vérifications du 16/12/2026 sur des cas neufs, dossier §3.4)
JUSTESSE = {signaux.CONFIRME_SIRENE: "juste 6 fois sur 7 à la vérification",
            signaux.LU_AU_REGISTRE: "juste 3 fois sur 5",
            signaux.A_CONFIRMER: "juste environ une fois sur deux"}


@dataclass(frozen=True)
class Colonne:
    code: str
    libelle: str
    aide: str
    terrain: bool = True
    largeur: int = 16
    zone: bool = False             # n'existe que si une zone (commune + rayon) est choisie
    suivi: bool = False            # à remplir par le labo
    masquee: bool = False


COLONNES = (
    Colonne("structure", "Structure", "Dénomination publiée de la structure (registre, ou Sirene telle que publiée).",
            largeur=34),
    Colonne("type_structure", "Type", "Centre de santé, société d'exercice, cabinet de groupe ou cabinet individuel."),
    Colonne("praticiens", "Praticiens du cabinet", "Nom d'exercice des praticiens inscrits au registre public "
            "(cabinets individuels, de groupe et sociétés d'exercice ; jamais pour un centre de santé). Aucun numéro "
            "RPPS, aucun e-mail.", largeur=30),
    Colonne("adresse", "Adresse", "Adresse de la structure au registre.", largeur=30),
    Colonne("commune", "Commune", "Commune de l'adresse."),
    Colonne("distance_km", "Distance (km)", "À vol d'oiseau, entre centres de communes.", largeur=10, zone=True),
    Colonne("telephone", "Téléphone du cabinet", "Numéro fixe du cabinet ; un mobile n'est jamais livré.", largeur=15),
    Colonne("telephone_source", "Source du numéro", "RPPS, sinon l'annuaire santé Ameli (CNAM) ou une autre source "
                                                    "publique, avec sa date.", largeur=22),
    Colonne("nb_praticiens", "Nombre de praticiens", "Nombre de praticiens de la structure, en ordre de grandeur : 1, 2 à 3, 4 à 9, "
                                           "10 et plus.", largeur=10),
    Colonne("signal", "Événement", "Ce que montre le registre au sujet de la structure (voir « Guide »).", largeur=36),
    Colonne("a_contacter_avant", "À contacter avant le", "Date de l'événement + fenêtre d'opportunité : 30 jours pour "
                                                         "une nouvelle structure, 60 pour un nouveau titulaire, 90 sinon."),
    Colonne("que_faire", "Que faire", "Suggestion d'action. Appelez le cabinet et demandez le titulaire.", largeur=44),
    Colonne("fiabilite", "Fiabilité", "Confirmé par Sirene, lu au registre ou à confirmer (voir « Guide »)."),
    Colonne("valable_jusqu_au", "Valable jusqu'au", "Au-delà, le signal sort du flux : ne plus l'utiliser."),
    Colonne("resultat", "Résultat", "À remplir : " + ", ".join(RESULTATS) + ". « opposition » : la structure refuse "
                                    "d'être recontactée ; transmettez-la-nous sous 72 heures.", suivi=True),
    Colonne("rappeler_le", "Rappeler le", "À remplir : date de rappel (format date).", suivi=True, largeur=12),
    # Complet seulement
    Colonne("evenement", "Événement détaillé", "L'événement avec la dénomination, l'adresse et la date du registre.",
            terrain=False, largeur=60),
    Colonne("jour", "Vu au registre le", "Date de la publication du registre où le changement est apparu (Sirene : "
                                         "date de création de l'établissement).", terrain=False),
    Colonne("source", "Source du signal", "Registre RPPS, ou Sirene (Insee) pour une société créée avant d'apparaître "
                                          "au registre.", terrain=False, largeur=16),
    Colonne("enseigne", "Enseigne", "Enseigne au registre, si elle diffère de la dénomination.", terrain=False),
    Colonne("complement_adresse", "Complément d'adresse", "Bâtiment, étage…", terrain=False),
    Colonne("code_postal", "Code postal", "Code postal de l'adresse.", terrain=False, largeur=9),
    Colonne("telephone_info", "Info téléphone", "Ce qui rend le numéro douteux (format, indicatif, numéro partagé…). "
                                                "Le numéro n'est jamais retiré pour autant.", terrain=False, largeur=30),
    Colonne("siret", "SIRET", "SIRET de l'établissement (registre, sinon Sirene).", terrain=False, largeur=15),
    Colonne("finess", "FINESS", "Numéro FINESS de l'établissement (centres de santé).", terrain=False, largeur=11),
    Colonne("premiere_apparition", "Première apparition dans nos données", "Première publication du registre où la "
            "structure figure dans nos archives.", terrain=False),
    Colonne("id_signal", "id_signal", "Colonne masquée : identifiant stable du signal, pour retrouver vos notes d'un "
                                      "fichier à l'autre.", masquee=True),
)
PAR_CODE = {c.code: c for c in COLONNES}
OBLIGATOIRES = ("structure", "signal", "fiabilite", "valable_jusqu_au", "resultat", "rappeler_le", "id_signal")
PROFILS = {"Terrain": tuple(c.code for c in COLONNES if c.terrain),
           "Complet": tuple(c.code for c in COLONNES if c.terrain and not c.suivi and not c.masquee)
           + tuple(c.code for c in COLONNES if not c.terrain)
           + tuple(c.code for c in COLONNES if c.suivi) + ("id_signal",)}


class ConfigSignaux(BaseModel):
    """Réglages de l'export des signaux (requête de ``GET /v1/signaux/export``)."""
    model_config = ConfigDict(extra="forbid")

    commune: str | None = Field(None, pattern=r"^[0-9][0-9AB][0-9]{3}$", description="code INSEE du centre de la zone")
    rayon_km: float = Field(40, gt=0, le=300)
    departement: list[str] | None = Field(None, description="départements (sans commune)")
    du: date | None = Field(None, description="événements à partir de cette date")
    au: date | None = None
    profil: Literal[tuple(PROFILS)] = "Terrain"
    colonnes: list[str] | None = Field(None, description="colonnes à la place de celles du profil (codes de "
                                       "GET /v1/referentiels : export_signaux) ; les obligatoires sont toujours livrées")
    sans_nom: bool = Field(False, description="phase de test : ni nom de cabinet ni nom de praticien (sans_nom.py)")
    client: str | None = Field(None, max_length=80, description="client destinataire (filigrane, journal de livraison)")
    commande: str | None = Field(None, max_length=40, description="identifiant de la commande")

    @field_validator("colonnes")
    @classmethod
    def _connues(cls, v):
        if v is not None and (inconnues := [c for c in v if c not in PAR_CODE]):
            raise ValueError(f"Colonne inconnue : {', '.join(inconnues)}")
        return v

    @model_validator(mode="after")
    def _periode(self):
        if self.du and self.au:
            conservation.controler_periode(self.du, self.au)
        return self

    @property
    def zone(self):
        from . import mouvements

        return mouvements.Zone(code_commune=self.commune, rayon_km=self.rayon_km) if self.commune else None

    def codes(self) -> list[str]:
        voulues = set(self.colonnes) | set(OBLIGATOIRES) if self.colonnes is not None else set(PROFILS[self.profil])
        ordre = PROFILS["Complet"] if self.colonnes is not None else PROFILS[self.profil]
        from . import obligations

        nommer = obligations.individuels_livres()        # D18 : noms seulement une fois la page d'information publiée
        return [c for c in ordre if c in voulues and (self.zone or not PAR_CODE[c].zone)
                and (nommer or c != "praticiens") and not (self.sans_nom and c in sans_nom.RETIRES)]


def referentiel() -> list[dict]:
    """Colonnes proposées (interface)."""
    return [{"code": c.code, "libelle": c.libelle, "aide": c.aide, "terrain": c.terrain, "obligatoire": c.code in
             OBLIGATOIRES, "zone": c.zone, "masquee": c.masquee} for c in COLONNES]


def date_ameli() -> str | None:
    """Date de la dernière publication archivée de l'annuaire santé Ameli."""
    d = RAW_DIR / "ameli"
    jours = sorted(p.name for p in d.iterdir() if p.is_dir()) if d.is_dir() else []
    return jours[-1] if jours else None


def mention_sources(extraction: str | None, ameli: str | None) -> str:
    from .export import date_courte

    parts = [f"RPPS – ANS, extraction du {date_courte(extraction)}" if extraction else "RPPS – ANS"]
    if ameli:
        parts.append(f"Annuaire santé Ameli – CNAM, {date_courte(ameli)}")
    return "Source : " + " ; ".join(parts) + " ; Sirene – Insee ; Licence Ouverte 2.0"


AIDE_SANS_NOM = "Le nom du cabinet et ceux de ses praticiens ne sont pas transmis pendant le test."


def guide(anonyme: bool = False) -> list[tuple[str, str]]:
    from . import obligations

    d18 = obligations.individuels_livres()
    return [
        ("Signaux", "Un signal décrit ce que montre le registre public des professionnels de santé au sujet d'une "
                    "structure, avec sa date et sa source. " + (
                        f"{AIDE_SANS_NOM} Appelez le cabinet et demandez le titulaire." if anonyme else
                        "« Praticiens du cabinet » donne le nom d'exercice publié des praticiens (jamais pour un centre "
                        "de santé) ; aucun numéro RPPS, e-mail ni mobile." if d18 else
                        "Il ne nomme jamais un praticien : appelez le cabinet et demandez le titulaire.")),
        (signaux.NOUVELLE_STRUCTURE, "Une structure (société d'exercice, cabinet de groupe rattaché à sa société) "
                                     "apparaît au registre."),
        (signaux.NOUVEAU_TITULAIRE, "La structure a un nouveau titulaire (reprise ou passage au statut de titulaire)."),
        (signaux.NOUVELLE_ADRESSE, "La structure est inscrite à une autre adresse."),
        (signaux.NOUVEAU_SITE, "La structure ouvre un autre lieu d'exercice."),
        ("La structure compte désormais N praticiens", "Un praticien de plus est inscrit dans la structure ; N en ordre "
                                                       "de grandeur."),
        (signaux.CENTRE_OUVERT, "Un centre de santé dentaire apparaît au registre, ou un établissement dentaire d'une "
                                "association, d'une mutuelle ou d'un organisme public est créé (Sirene)."),
        (signaux.SOCIETE_CREEE, "Une société d'exercice dentaire est créée (base Sirene de l'Insee), avant qu'elle "
                                "n'apparaisse au registre des professionnels de santé : pas encore de numéro, "
                                "« à confirmer »."),
        *((f, f"{JUSTESSE[f]}.") for f in signaux.FIABILITES),
        ("Indices par commune", "Les installations, reprises et nouveaux lieux des cabinets individuels et des cabinets "
                                "de groupe sans société retrouvée ne sont pas livrés un par un : ils sont comptés par "
                                "commune et par mois. Sous 3, la commune est regroupée avec les autres de son "
                                "intercommunalité, puis de son département ; « moins de 3 » sinon.") if not d18 else
        ("Cabinets individuels", "Les cabinets individuels et de groupe sont livrés un par un, avec "
                                 + ("" if anonyme else "le nom d'exercice de leurs praticiens, ")
                                 + "l'adresse et le téléphone fixe du cabinet tels que publiés."),
        ("Pas de signal", "Départs, changements de coordonnées, changements d'écriture et arrivées non confirmées ne "
                          "donnent aucun signal."),
    ]


def exporter(config: ConfigSignaux | None = None, *, path: Path | None = None, le: date | None = None,
             resultat: signaux.Resultat | None = None, oppositions=()) -> Path:
    """Classeur des signaux et des indices ; refusé (``conformite.LivraisonRefusee``) si le contrôle trouve un
    problème. ``resultat`` : signaux déjà calculés (tests)."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    from . import historique
    from .export import add_cover_sheet, date_courte

    config = config or ConfigSignaux()
    le = le or date.today()
    zone = config.zone
    r = resultat or signaux.lister(zone=zone, du=config.du, au=config.au, departements=config.departement, le=le,
                                   oppositions=oppositions)
    etat = historique.etat_courant() or {}
    extraction, ameli = etat.get("derniere"), date_ameli()
    codes = config.codes()
    cols = [PAR_CODE[c] for c in codes]
    nom_zone = f"{zone.code_commune}-{zone.rayon_km:g}km" if zone else (
        "-".join(config.departement) if config.departement else "france")
    path = path or DATA_DIR / "out" / "signaux" / (
        f"signaux-{nom_zone}-{'sans-nom-' if config.sans_nom else ''}{le.isoformat()}.xlsx")
    path.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Signaux"
    ws.append([c.libelle for c in cols])
    lignes = sorted(r.signaux, key=lambda s: (s["a_contacter_avant"] or "", s["distance_km"] if s["distance_km"]
                                              is not None else 9999))
    if config.sans_nom:
        lignes = [sans_nom.signal(s) for s in lignes]
    for s in lignes:
        ws.append([_valeur(c, s) for c in cols])
    for k, c in enumerate(cols, start=1):
        lettre = get_column_letter(k)
        ws.cell(1, k).font = Font(bold=True)
        ws.column_dimensions[lettre].width = c.largeur
        if c.masquee:
            ws.column_dimensions[lettre].hidden = True
        if c.code in DATES or c.code == "rappeler_le":
            for i in range(2, len(lignes) + 2):
                ws.cell(i, k).number_format = "DD/MM/YYYY"
        if c.suivi and lignes:
            for i in range(2, len(lignes) + 2):
                ws.cell(i, k).fill = PatternFill("solid", fgColor="FFF2CC")
            if c.code == "resultat":
                dv = DataValidation(type="list", formula1='"' + ",".join(RESULTATS) + '"', allow_blank=True)
            else:
                dv = DataValidation(type="date", operator="greaterThan", formula1="DATE(2026,1,1)", allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{lettre}2:{lettre}{len(lignes) + 1}")
    ws.freeze_panes = "B2"
    if not lignes:
        ws.append(["Aucun signal dans cette zone et cette période."])

    wi = wb.create_sheet("Indices par commune")
    wi.append(["Mois", "Niveau", "Territoire", "Installations, reprises et nouveaux lieux"])
    for mois, cases in r.indices.items():
        for c in cases:
            wi.append([mois, NIVEAUX[c.niveau], c.nom, c.nombre if c.nombre is not None else c.libelle])
    if not r.indices:
        wi.append(["Aucun indice dans cette zone et cette période."])
    for k, w in enumerate((10, 18, 40, 22), start=1):
        wi.column_dimensions[get_column_letter(k)].width = w
        wi.cell(1, k).font = Font(bold=True)

    wg = wb.create_sheet("Guide")
    for titre, texte in guide(config.sans_nom):
        wg.append([titre, texte])
        wg.cell(wg.max_row, 1).font = Font(bold=True)
    wg.column_dimensions["A"].width, wg.column_dimensions["B"].width = 44, 100

    sources = mention_sources(extraction, ameli)
    wb.active = wb.index(wb.create_sheet())
    add_cover_sheet(wb, "Lisez-moi", [
        ("Signaux de structures dentaires", "Ce que montre le registre public des professionnels de santé au sujet des "
                                            "structures de votre zone. " + (
                                                AIDE_SANS_NOM if config.sans_nom else
                                                "Pour un cabinet, le nom d'exercice publié de ses praticiens ; aucun "
                                                "numéro RPPS, e-mail ni mobile." if obligations.individuels_livres()
                                                else "Aucun praticien n'est nommé.")),
        *([("Destinataire", config.client + (f", commande {config.commande}" if config.commande else ""))]
          if config.client else []),
        ("Zone", _zone(zone, config.departement)),
        ("Période", " ".join(x for x in (f"du {date_courte(config.du.isoformat())}" if config.du else "",
                                         f"au {date_courte(config.au.isoformat())}" if config.au else "") if x)
         or "tous les signaux encore valables"),
        ("Signaux", str(len(lignes))),
        ("Indices par commune", f"{sum(len(c) for c in r.indices.values())} case(s) sur {len(r.indices)} mois"),
        ("Export du", date_courte(le.isoformat())),
        ("Présentation", f"profil « {config.profil} »" if config.colonnes is None else "colonnes choisies"),
        ("Sources", sources),
        *obligations.lignes(),
        *((c.libelle, AIDE_SANS_NOM if config.sans_nom and c.code == "structure" else c.aide)
          for c in cols if not c.masquee),
    ])
    wb.properties.title = "Signaux de structures dentaires"
    wb.properties.subject = sources
    from .tracabilite import filigraner

    filigraner(wb, config.client, config.commande)
    wb.move_sheet("Lisez-moi", offset=-(len(wb.sheetnames) - 1))
    wb.active = 1
    wb.save(path)
    try:
        conformite.controler(conformite.textes_xlsx(path), colonnes=codes, quoi=path.name)
    except conformite.LivraisonRefusee:
        path.unlink()
        raise
    return path


def livrer(config: ConfigSignaux, con, *, oppositions=(), le: date | None = None,
           client_id: int | None = None, commande_id: int | None = None, path: Path | None = None) -> tuple[Path, int]:
    """Export pour un client (``config.client`` obligatoire) inscrit au journal des livraisons, une ligne par signal
    (R4.7). Renvoie (classeur, id de la livraison)."""
    from . import historique, tracabilite

    if not (config.client or "").strip():
        raise ValueError("une livraison a un destinataire : indiquer le client")
    obligations.exiger_page()                 # avertit seulement depuis D17 (phase de test)
    le = le or date.today()
    r = signaux.lister(zone=config.zone, du=config.du, au=config.au, departements=config.departement, le=le,
                       oppositions=oppositions)
    path = exporter(config, le=le, resultat=r, path=path)
    eid = tracabilite.enregistrer(
        con, "signaux", destinataire=config.client, client_id=client_id, commande_id=commande_id,
        commande=config.commande or "", extraction=(historique.etat_courant() or {}).get("derniere") or "",
        fichier=str(path.relative_to(DATA_DIR)) if path.is_relative_to(DATA_DIR) else str(path),
        lignes=[{"id_ligne": s["id_signal"], "id_structure": s["id_structure"], "siret": s["siret"],
                 "telephone": s["telephone"]} for s in r.signaux])
    return path, eid


def _valeur(c: Colonne, s: dict):
    if c.suivi:
        return None
    v = s.get(c.code)
    if c.code == "distance_km" and v is None:
        return "inconnue"
    if c.code in DATES and v:
        return date.fromisoformat(str(v)[:10])
    return v


DATES = ("a_contacter_avant", "valable_jusqu_au", "jour", "premiere_apparition")


def _zone(zone, departements) -> str:
    if zone:
        from . import mouvements

        return zone.libelle(mouvements.communes())
    if departements:
        from . import geo

        return geo.dans_departements(departements)
    return "France entière"

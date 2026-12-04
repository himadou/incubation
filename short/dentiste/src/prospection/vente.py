"""Documents de vente v4.1 : extrait gratuit (§3.3 offre 1), devis d'un fichier, fiche d'offre.

``devis`` (pack P1–P5 et suivi mensuel) est l'ancien devis v2, gardé tant que ``pack`` existe (legacy).
"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from . import DATA_DIR, PROJECT_ROOT
from .documents import euros, load_toml, render_html, write_pdf

EXTRAIT_LIGNES = 20
# Colonnes de l'extrait : ce qu'un labo lit pour juger le fichier. Le fichier payant a toutes les
# colonnes (valeurs RPPS d'origine, identifiants, indicateurs, gestionnaire des centres…).
EXTRAIT_COLONNES = [
    "evenement", "sous_type", "priorite", "que_faire", "type_structure", "raison_sociale", "enseigne", "adresse", "complement_adresse", "code_postal", "commune",
    "departement", "siret", "praticiens", "nb_praticiens", "telephone", "source_telephone", "email",
    "source_email", "statut", "apparu_le", "distance_km",
]
STATUT_ORDRE = {"nouveau": 0, "déménagé": 1}


PALIERS = (("petit", "fichier_petit"), ("moyen", "fichier_moyen"), ("grand", "fichier_grand"))


def palier(sites: int, prix: dict | None = None) -> tuple[str, float]:
    """Palier de prix d'un fichier selon le nombre de sites distincts (§3.8, **hypothèse**)."""
    p = prix or vendeur()["prix"]
    if sites < p.get("seuil_moyen", 300):
        key = 0
    elif sites <= p.get("seuil_grand", 800):
        key = 1
    else:
        key = 2
    name, field = PALIERS[key]
    return name, p.get(field, (39, 59, 79)[key])


def vendeur() -> dict:
    path = DATA_DIR / "vendeur.toml"
    if not path.exists():
        path = PROJECT_ROOT / "templates" / "vendeur.example.toml"
    return load_toml(path)


APERCU = ("Aperçu interne pour vérification : NE PAS ENVOYER. Le prospect n'a pas demandé l'extrait ; pour "
          "l'envoi, régénérer l'extrait après sa réponse « extrait » (même contenu, sans cette mention).")


def gratuit(zone, *, network: bool = True, siret: bool = True, out_dir: Path | None = None,
            docx: bool = True, apercu: bool = False, sous_dossier: str | None = None) -> Path:
    """Extrait gratuit : 20 lignes de la zone, mention de la source, 1 courrier modèle, suivi vide.

    Lignes choisies pour montrer le produit : nouveaux et déménagés d'abord, puis cabinets de groupe,
    puis ceux qui ont un téléphone. Elles ne sont donc pas représentatives : le tableau de remplissage
    est calculé sur **toute la zone** (ce que le client recevra), et la page de garde le dit.
    Colonnes : ``EXTRAIT_COLONNES`` (``distance_km`` seulement pour un rayon).

    ``apercu`` : même contenu, pour vérifier avant tout envoi, mais à part (``data/out/apercu-extrait/``),
    fichiers préfixés ``APERCU-`` et mention « NE PAS ENVOYER » en tête de la page de garde et du CSV,
    pour qu'un aperçu ne parte jamais par erreur. ``sous_dossier`` remplace le nom de zone dans le chemin.
    """
    from . import contenus, fichier

    pr, tout, stats = fichier.compute(zone, network=network, siret=siret)
    idx = {c: i for i, c in enumerate(fichier.COLUMNS)}
    # v4.13 (K4) : d'abord les événements de priorité forte et moyenne (installation, reprise, deuxième site…),
    # puis le stock comme avant
    def prio(r):
        p = r[idx["priorite"]]
        return p if isinstance(p, int) and p <= 2 else 9
    rows = sorted(tout, key=lambda r: (prio(r), STATUT_ORDRE.get(r[idx["statut"]], 9), r[idx["est_groupe"]] != "oui",
                                       r[idx["a_telephone"]] != "oui", r[idx["a_email"]] != "oui",
                                       r[idx["id_structure"]]))[:EXTRAIT_LIGNES]
    racine = "apercu-extrait" if apercu else "gratuit"
    out = out_dir or DATA_DIR / "out" / racine / (sous_dossier or zone.slug) / pr.snapshot
    prefixe = "APERCU-" if apercu else ""
    titre = (f"Extrait gratuit – {len(rows)} lignes sur {stats['structures']} structures "
             f"({stats['sites']} sites distincts) – {zone.libelle}")
    colonnes = [c for c in EXTRAIT_COLONNES if c != "distance_km" or getattr(zone, "est_rayon", False)]
    note = (f"Calculé sur toute la zone ({stats['structures']} structures, {stats['sites']} sites distincts), "
            f"c'est-à-dire sur le fichier que vous recevriez. Les {len(rows)} lignes de cet extrait ont été choisies "
            "pour montrer le produit (nouveaux cabinets, cabinets de groupe et lignes avec contacts d'abord) : "
            "elles ne sont pas représentatives du remplissage.")
    fichier.write(out, f"{prefixe}extrait-gratuit-{zone.slug}", rows, pr=pr, zone=zone,
                  stats={**stats, "structures": len(rows), "sites": len({r[idx["groupe_id"]] for r in rows})},
                  siret=siret, titre=f"[APERÇU – NE PAS ENVOYER] {titre}" if apercu else titre, colonnes=colonnes,
                  avertissement=APERCU if apercu else None, remplissage_de=tout, note_remplissage=note,
                  lisez_moi=[("Colonnes", f"{len(colonnes)} colonnes dans cet extrait ; le fichier complet en a "
                              f"{len(fichier.COLUMNS)} (valeurs RPPS d'origine, identifiants, indicateurs, "
                              "organisme gestionnaire des centres de santé, source de chaque champ).")])
    if not apercu:                      # l'aperçu sert à vérifier l'extrait ; courrier et suivi ne changent pas
        contenus.write_courriers(out, modeles=["nouvel_installe"], docx=docx)
        contenus.write_suivi(out / "C2-tableau-de-suivi.xlsx")
    return out


def devis(labo_path: Path, numero: str, *, ouverture: bool = False, suivi: bool = True,
          out_dir: Path | None = None) -> Path:
    cfg, v = load_toml(labo_path), vendeur()
    labo, zone, prix, vend = cfg["labo"], cfg["zone"], v["prix"], v["vendeur"]
    pack_prix = prix["ouverture"] if ouverture and prix.get("ouverture") else prix["pack"]
    lignes = [{"titre": "Pack de lancement" + (" — offre d'ouverture" if ouverture else ""),
               "detail": f"Zone de {zone['rayon_km']} km autour de {labo['commune']}"
                         + (" ; en échange d'un retour d'expérience à 60 jours" if ouverture else ""),
               "qte": 1, "pu": euros(pack_prix), "total": euros(pack_prix)}]
    total = pack_prix
    if suivi:
        lignes.append({"titre": "Suivi mensuel (option, sans engagement)",
                       "detail": "Nouveaux installés et déménagements du mois, courriers, relances, rapport. Facturé mensuellement.",
                       "qte": "1 mois", "pu": euros(prix["suivi"]), "total": euros(prix["suivi"])})
        total += prix["suivi"]
    today = date.today()
    html = render_html(
        "devis.html.j2", labo=labo, vendeur=vend, numero=numero, date=today.strftime("%d/%m/%Y"),
        validite=(today + timedelta(days=30)).strftime("%d/%m/%Y"), lignes=lignes, total_ht=euros(total),
        tva_txt="TVA non applicable, art. 293 B du CGI" if vend.get("franchise_tva", True) else "",
        rayon_km=zone["rayon_km"],
    )
    out = out_dir or labo_path.parent / "devis"
    return write_pdf(html, out / f"devis-{numero}.pdf")


def fiche_offre(out: Path | None = None) -> Path:
    v = vendeur()
    html = render_html("fiche-offre.html.j2", vendeur=v["vendeur"], prix=v["prix"])
    return write_pdf(html, out or DATA_DIR / "out" / "fiche-offre.pdf")


def prix_fichier(zone, sites: int, prix: dict | None = None) -> tuple[str, float]:
    """Prix d'un fichier : palier par sites distincts ; en rayon, de ``rayon_min`` à ``rayon_max`` (hypothèse)."""
    p = prix or vendeur()["prix"]
    name, montant = palier(sites, p)
    if getattr(zone, "est_rayon", False):
        lo, hi = p.get("rayon_min", 59), p.get("rayon_max", 89)
        montant = {"petit": lo, "moyen": round((lo + hi) / 2), "grand": hi}[name]
    return name, montant


def devis_fichier(client_path: Path, numero: str, zone, *, abonnement: bool = False, alerte_rapide: bool = False,
                  sites: int | None = None, out_dir: Path | None = None) -> Path:
    """Devis v4.1 : fichier d'une zone (prix selon les sites distincts) et, en option, abonnement ou alerte."""
    from .fichier import count_sites

    cfg, v = load_toml(client_path), vendeur()
    client, prix, vend = cfg.get("client") or cfg["labo"], v["prix"], v["vendeur"]
    if sites is None:
        _, sites = count_sites(zone)
    name, montant = prix_fichier(zone, sites, prix)
    lignes = [{"titre": f"Fichier des cabinets dentaires – {zone.libelle}",
               "detail": f"{sites} sites distincts (palier {name}) ; périmètre complet, contacts quand ils existent "
                         "avec leur source, tableau de remplissage ; contenus C1 à C3.",
               "qte": 1, "pu": euros(montant), "total": euros(montant)}]
    total = montant
    if abonnement or alerte_rapide:
        mensuel = prix["alerte_rapide"] if alerte_rapide else prix["abonnement"]
        titre = "Alerte quotidienne ou hebdomadaire" if alerte_rapide else "Abonnement ou alerte mensuelle"
        lignes.append({"titre": f"{titre} (option, sans engagement)",
                       "detail": "Changements de la zone (nouveaux, déménagés), liste d'opposition à jour. "
                                 "Facturé mensuellement.",
                       "qte": "1 mois", "pu": euros(mensuel), "total": euros(mensuel)})
        total += mensuel
    today = date.today()
    html = render_html(
        "devis-fichier.html.j2", client=client, vendeur=vend, numero=numero, date=today.strftime("%d/%m/%Y"),
        validite=(today + timedelta(days=30)).strftime("%d/%m/%Y"), lignes=lignes, total_ht=euros(total),
        tva_txt="TVA non applicable, art. 293 B du CGI" if vend.get("franchise_tva", True) else "",
    )
    out = out_dir or client_path.parent / "devis"
    return write_pdf(html, out / f"devis-{numero}.pdf")


def devis_spec(client: dict, numero: str, spec, *, sites: int, montant: float | None = None,
               out_dir: Path | None = None) -> Path:
    """Devis d'une spécification de segment (plan v5) : prix selon ``segment.prix`` (ou ``montant``
    imposé, par exemple pour une licence nationale), option mensuelle si le mode n'est pas ponctuel."""
    from . import segment

    v = vendeur()
    p = segment.prix(spec, sites, v["prix"])
    fichier_ht = montant if montant is not None else p["fichier_ht"]
    if fichier_ht is None:
        raise ValueError("zone nationale : licence sur devis, indiquer le montant")
    filtres = segment.resume_filtres(spec)
    lignes = [{"titre": f"Fichier des cabinets dentaires – {spec.libelle_zone()}",
               "detail": f"{sites} sites distincts" + (f" (palier {p['palier']})" if p["palier"] else "")
                         + (f" ; {filtres}" if filtres else "")
                         + " ; contacts quand ils existent avec leur source, tableau de remplissage ; contenus C1 à C3.",
               "qte": 1, "pu": euros(fichier_ht), "total": euros(fichier_ht)}]
    total = fichier_ht
    if p["mensuel_ht"]:
        titre = {"abonnement": "Abonnement", "alerte": "Alerte"}[spec.mode.type] + f" {spec.mode.frequence}"
        lignes.append({"titre": f"{titre} (option, sans engagement)",
                       "detail": "Changements de la zone (nouveaux, déménagés), liste d'opposition à jour. "
                                 "Facturé mensuellement.",
                       "qte": "1 mois", "pu": euros(p["mensuel_ht"]), "total": euros(p["mensuel_ht"])})
        total += p["mensuel_ht"]
    vend = v["vendeur"]
    today = date.today()
    html = render_html(
        "devis-fichier.html.j2", client=client, vendeur=vend, numero=numero, date=today.strftime("%d/%m/%Y"),
        validite=(today + timedelta(days=30)).strftime("%d/%m/%Y"), lignes=lignes, total_ht=euros(total),
        tva_txt="TVA non applicable, art. 293 B du CGI" if vend.get("franchise_tva", True) else "",
    )
    out = out_dir or DATA_DIR / "out" / "devis"
    return write_pdf(html, out / f"devis-{numero}.pdf")

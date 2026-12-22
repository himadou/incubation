"""Dossier de démonstration pour un labo prospect (D17, phase de test, 22/12/2026).

Ce qu'on montre ou envoie à un vrai labo pour tester l'idée, dans un seul dossier
``data/out/demo/<date>-<commune>-<rayon>km[-<prospect>]/`` :

- ``1-premier-message.txt``, ``1-linkedin.txt``, ``2-portrait-de-zone.pdf`` : le dossier de présentation existant ;
- ``3-rapport-de-zone.pdf`` / ``.xlsx`` : le rapport du dernier mois, en comptes seulement ;
- ``4-signaux.xlsx`` : les vrais signaux de structures encore valables de la zone (profil Terrain) ;
- ``5-alertes-concurrents.xlsx`` : les alertes concurrents encore valables ;
- ``6-offre.pdf`` : l'offre Essentiel / Pro avec les chiffres de la zone ;
- ``LISEZMOI.html``.

Les règles de livraison de la v5.3 s'appliquent (aucun nom de praticien, pas de mobiles, structures livrables seulement)
et les classeurs passent par ``conformite.controler``. Les signaux et les alertes envoyés à un labo sont inscrits au
journal des livraisons sous le nom du prospect (une opposition se propage aussi aux prospects). Rien n'est envoyé.
"""

from __future__ import annotations

import logging
import re
import shutil
import unicodedata
from datetime import date
from pathlib import Path

from . import DATA_DIR

log = logging.getLogger(__name__)

PRIX_DEFAUT = {"essentiel": 29, "pro": 49, "reduction_testeurs": 50}     # dossier §3.8 et §3.13 (hypothèses)


def _slug(t: str) -> str:
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:40]


def prix() -> dict:
    from .vente import vendeur

    p = dict(PRIX_DEFAUT)
    p.update({k: v for k, v in (vendeur().get("abonnement") or {}).items() if k in PRIX_DEFAUT})
    return p


def offre(dest: Path, *, zone: dict | None = None) -> Path:
    from .documents import render_html, write_pdf
    from .vente import vendeur

    html = render_html("offre-abonnement.html.j2", vendeur=vendeur().get("vendeur") or {}, prix=prix(), zone=zone)
    return write_pdf(html, dest)


def preparer(code_commune: str, rayon_km: float, *, prospect: str | None = None, code_postal: str | None = None,
             con=None, le: date | None = None, out_dir: Path | None = None) -> dict:
    """Écrit le dossier de démonstration ; renvoie {dossier, fichiers, chiffres}."""
    from . import concurrents, export_signaux, geo, mouvements, portrait, presentation, rapport_zone, signaux, store

    le = le or date.today()
    nom_zone = f"{rayon_km:g} km autour de {geo.communes().get(code_commune, {}).get('nom', code_commune)}"
    suffixe = f"-{_slug(prospect)}" if prospect else ""
    dossier = out_dir or DATA_DIR / "out" / "demo" / f"{le.isoformat()}-{code_commune}-{rayon_km:g}km{suffixe}"
    dossier.mkdir(parents=True, exist_ok=True)
    destinataire = (prospect or "").strip() or f"Démonstration {nom_zone}"

    presentation.preparer(code_commune, rayon_km, code_postal=code_postal, out_dir=dossier)
    fermer = con is None
    con = con or store.connect()
    try:
        r = rapport_zone.produire(portrait.ZonePortrait(code_commune, rayon_km), labos=con, le=le)
        shutil.copy(r["pdf"], dossier / "3-rapport-de-zone.pdf")
        shutil.copy(r["xlsx"], dossier / "3-rapport-de-zone.xlsx")
        cfg_s = export_signaux.ConfigSignaux(commune=code_commune, rayon_km=rayon_km, client=destinataire,
                                             commande="démonstration")
        res = signaux.lister(zone=cfg_s.zone, le=le)
        export_signaux.livrer(cfg_s, con, le=le, path=dossier / "4-signaux.xlsx")
        cfg_c = concurrents.ConfigConcurrents(commune=code_commune, rayon_km=rayon_km, client=destinataire,
                                              commande="démonstration")
        alertes = concurrents.calculer(con, zone=mouvements.Zone(code_commune, rayon_km), le=le).alertes
        concurrents.livrer(cfg_c, con, le=le, path=dossier / "5-alertes-concurrents.xlsx")
    finally:
        if fermer:
            con.close()
    chiffres = {"nom": nom_zone, "le": le.strftime("%d/%m/%Y"), "signaux": len(res.signaux),
                "avec_telephone": sum(1 for s in res.signaux if s.get("telephone")),
                "indices": sum(c.nombre or 0 for cases in res.indices.values() for c in cases),
                "alertes": len(alertes)}
    offre(dossier / "6-offre.pdf", zone=chiffres)
    (dossier / "LISEZMOI.html").write_text(_lisezmoi(chiffres, destinataire), encoding="utf-8")
    fichiers = sorted(p.name for p in dossier.iterdir())
    return {"dossier": dossier, "fichiers": fichiers, "chiffres": chiffres}


def _lisezmoi(c: dict, destinataire: str) -> str:
    lignes = [
        f"<h1>Dossier de démonstration : {c['nom']}</h1>",
        f"<p>Préparé le {c['le']} pour <strong>{destinataire}</strong>. Rien n'est envoyé par l'outil.</p>",
        "<ol>",
        "<li><code>1-premier-message.txt</code> et <code>1-linkedin.txt</code> : premier contact (chiffres seulement).</li>",
        "<li><code>2-portrait-de-zone.pdf</code> : le portrait chiffré, à joindre quand le labo répond « oui ».</li>",
        "<li><code>3-rapport-de-zone</code> : le rapport mensuel tel que l'abonné le reçoit.</li>",
        f"<li><code>4-signaux.xlsx</code> : {c['signaux']} signaux de structures encore valables "
        f"({c['avec_telephone']} avec téléphone) : la vraie valeur de l'abonnement ; à montrer pendant l'échange ou "
        "à envoyer comme essai.</li>",
        f"<li><code>5-alertes-concurrents.xlsx</code> : {c['alertes']} alertes concurrents.</li>",
        "<li><code>6-offre.pdf</code> : l'offre Essentiel / Pro avec les chiffres de la zone.</li>",
        "</ol>",
        "<p>Les signaux et les alertes sont inscrits au journal des livraisons sous ce nom : si une structure "
        "s'oppose, l'outil saura que ce labo l'a reçue.</p>",
    ]
    return "<!DOCTYPE html><html lang=\"fr\"><meta charset=\"utf-8\"><title>Lisez-moi</title><body>" + \
        "\n".join(lignes) + "</body></html>"

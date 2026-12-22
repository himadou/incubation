"""Réglages communs aux tests."""

import pytest

URL_BON_USAGE = "https://exemple.invalid/bon-usage"


@pytest.fixture(autouse=True)
def sans_telephones_completes(monkeypatch):
    """``telephones.livres`` lit l'archive réelle (périmètre complet, ≈ 15 s) : jamais dans un test. Un test qui en a
    besoin le remplace lui-même."""
    from prospection import telephones
    monkeypatch.setattr(telephones, "livres", lambda: {})
    monkeypatch.setattr(telephones, "sirets", lambda: {})


@pytest.fixture(autouse=True)
def sans_cache_ban(monkeypatch):
    """Le cache BAN réel (``data/cache/ban``) ne doit pas changer un test ; ``tests/test_ban.py`` pose le sien."""
    from prospection import ban
    monkeypatch.setattr(ban, "cache", lambda: {})


@pytest.fixture(autouse=True)
def sans_cache_sirene(monkeypatch):
    """Le cache Sirene réel ne doit pas changer un test ; ``tests/test_sirene.py`` pose le sien."""
    from prospection import sirene
    monkeypatch.setattr(sirene, "etablissement", lambda siret: None)


@pytest.fixture(autouse=True)
def sans_ameli_controle(monkeypatch):
    """Le contrôle des numéros (``controle_tel``) ne lit jamais l'archive Ameli réelle ; un test pose ses fiches."""
    from prospection import controle_tel
    monkeypatch.setattr(controle_tel, "dernier_ameli", lambda: None)
    from prospection import telephone_adresse
    monkeypatch.setattr(telephone_adresse, "dernier", lambda: None)   # téléphones des signaux Sirene (option B)


@pytest.fixture(autouse=True)
def cle_pseudonyme_de_test(tmp_path_factory, monkeypatch):
    """Jamais la clé réelle (``~/.config/prospection/cle-pseudonyme``) : une clé jetable par session de test."""
    monkeypatch.setenv("PROSPECTION_CLE_PSEUDONYME", str(tmp_path_factory.getbasetemp() / "cle-pseudonyme"))


@pytest.fixture(autouse=True)
def sans_caches_sirene_reels(tmp_path_factory, monkeypatch):
    """``diffusion.py``, ``sirene_stock`` et ``rattachement`` lisent les données Sirene réelles : jamais dans un test (un test qui en a besoin pose les siens)."""
    from prospection import diffusion, rattachement
    from prospection.ingest import sirene_stock
    vide = tmp_path_factory.getbasetemp() / "sans-donnees"
    monkeypatch.setattr(diffusion, "DATA_DIR", vide)
    monkeypatch.setattr(sirene_stock, "RAW_DIR", vide / "raw")
    monkeypatch.setattr(sirene_stock, "DATA_DIR", vide)
    monkeypatch.setattr(rattachement, "CACHE", vide / "cache" / "rattachement")
    monkeypatch.setattr(rattachement, "DOSSIER", vide / "out" / "analyse-groupes")
    from prospection import sous_traitance
    monkeypatch.setattr(sous_traitance, "RACINE", vide / "clients")
    from prospection import tracabilite
    monkeypatch.setattr(tracabilite, "DATA_DIR", vide)               # brouillons de propagation
    from prospection import obligations
    monkeypatch.setattr(obligations, "url_page", lambda: URL_BON_USAGE)   # page de bon usage (D11) : publiée en test
    monkeypatch.setattr(obligations, "individuels_livres", lambda: False)   # D18 : règles v5.3 sauf test explicite
    from prospection.ingest import contexte
    monkeypatch.setattr(contexte, "RAW_DIR", vide / "raw")           # zonage ARS, CNAM, DREES réels (R5)
    from prospection.ingest import sirene_flux
    monkeypatch.setattr(sirene_flux, "RAW_DIR", vide / "raw")        # flux Sirene réel (R6.1)
    monkeypatch.setattr(sirene_flux, "CLE", vide / "sans-cle")       # jamais la vraie clé de l'API Sirene
    from prospection.ingest import bodacc
    monkeypatch.setattr(bodacc, "LABOS_DIR", vide / "raw" / "bodacc-labos")   # annonces BODACC réelles des labos (R6.4)
    monkeypatch.delenv("PROSPECTION_CLE_API_SIRENE", raising=False)


@pytest.fixture(autouse=True)
def portrait_sans_perimetre_reel(monkeypatch):
    """La couverture téléphonique du portrait passe par ``fichier.compute`` (archive RPPS réelle) : remplacée par des
    comptes fixes ; ``tests/test_portrait.py`` teste la vraie fonction sur les données fictives de ``test_v4``."""
    from prospection import portrait
    monkeypatch.setattr(portrait, "_telephone", lambda *a, **k: {
        "sites": portrait.case(10), "avec_telephone": portrait.case(8), "pct": 80.0})


class _ToutLivrable(dict):
    def get(self, cle, defaut=None):
        return "livrable"


@pytest.fixture
def tout_livrable(monkeypatch):
    """Fichier client (v5.3, R4.6) : toutes les structures du jeu de test livrables, pour tester ce que le fichier
    livre d'une structure (sinon les cabinets individuels partent en indice par commune)."""
    from prospection import signaux

    monkeypatch.setattr(signaux, "natures", lambda: _ToutLivrable())

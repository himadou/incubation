"""Réglages communs aux tests."""

import pytest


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

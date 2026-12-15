"""Réglages communs aux tests."""

import pytest


@pytest.fixture(autouse=True)
def sans_telephones_completes(monkeypatch):
    """``telephones.livres`` lit l'archive réelle (périmètre complet, ≈ 15 s) : jamais dans un test. Un test qui en a
    besoin le remplace lui-même."""
    from prospection import telephones
    monkeypatch.setattr(telephones, "livres", lambda: {})


@pytest.fixture(autouse=True)
def sans_cache_ban(monkeypatch):
    """Le cache BAN réel (``data/cache/ban``) ne doit pas changer un test ; ``tests/test_ban.py`` pose le sien."""
    from prospection import ban
    monkeypatch.setattr(ban, "cache", lambda: {})

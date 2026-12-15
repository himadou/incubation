"""Réglages communs aux tests."""

import pytest


@pytest.fixture(autouse=True)
def sans_telephones_completes(monkeypatch):
    """``telephones.livres`` lit l'archive réelle (périmètre complet, ≈ 15 s) : jamais dans un test. Un test qui en a
    besoin le remplace lui-même."""
    from prospection import telephones
    monkeypatch.setattr(telephones, "livres", lambda: {})

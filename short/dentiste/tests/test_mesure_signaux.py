"""R6.6 : note de mesure des signaux par mois (comptes seulement)."""

from collections import Counter

from prospection import conformite, mesure_signaux, signaux


def test_ecrire_note(tmp_path):
    m = {"du": "2026-11-20", "au": "2026-12-19",
         "base": {"fiables": 161, "a_verifier": 85, "par_categorie": {"installation": 27, "reprise": 20,
                                                                      "nouveau_lieu": 90, "equipe": 24}},
         "rpps": Counter({signaux.CONFIRME_SIRENE: 12, signaux.LU_AU_REGISTRE: 9, signaux.A_CONFIRMER: 7}),
         "rpps_libelles": Counter({signaux.NOUVELLE_ADRESSE: 14}), "sirene": Counter({signaux.SOCIETE_CREEE: 46}),
         "nb_sirene": 65, "total": 93, "fiables": 21,
         "indices": {"publies": 8, "evenements": 25, "non_publies": 31}, "ecartes": {"à vérifier (jamais livré)": 29},
         "ecartes_sirene": {"Sirene : établissement fermé": 72},
         "departements": {"mediane": 0, "sans_signal": 53, "nombre": 101},
         "creations_societes": mesure_signaux.CREATIONS_SOCIETES}
    texte = mesure_signaux.ecrire(m, tmp_path / "m.md").read_text()
    assert "**93** (dont 21 confirmés ou lus au registre)" in texte and "| 12 | 9 | 7 | 28 |" in texte
    assert "établissement fermé : 72" in texte and "environ 85 par mois" in texte
    assert "**161**" in texte and "pas atteinte" in texte
    assert conformite.problemes([texte]) == []

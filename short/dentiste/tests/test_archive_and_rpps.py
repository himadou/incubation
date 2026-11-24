import gzip
import hashlib
from datetime import date

import duckdb
import pytest

from prospection import archive
from prospection.ingest import bodacc, rpps

HEADER = list(rpps.PERSONNE_ACTIVITE_COLUMNS)


def _row(values: dict[str, str], header: list[str]) -> str:
    return "|".join(values.get(col, "") for col in header)


def _write_extract(path, header, rows):
    lines = ["|".join(header)] + [_row(r, header) for r in rows]
    with gzip.open(path, "wt", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def test_archive_stream_is_idempotent_and_records_checksum(tmp_path):
    payload = [b"a|b\n", b"1|2\n"]
    rec = archive.archive_stream(
        tmp_path, "f.txt", iter(payload), source_url="u", upstream_id="r1", upstream_modified="t1"
    )
    assert rec.sha256 == hashlib.sha256(b"".join(payload)).hexdigest()
    assert gzip.open(tmp_path / "f.txt.gz").read() == b"".join(payload)
    assert archive.already_archived(tmp_path, "f.txt", "r1", "t1")
    assert not archive.already_archived(tmp_path, "f.txt", "r1", "t2")
    assert archive.archive_url(tmp_path, "f.txt", "http://unused", upstream_id="r1", upstream_modified="t1") is None


def test_relation_selects_by_header_name_and_tolerates_new_columns(tmp_path):
    header = ["Nouvelle colonne ANS"] + list(reversed(HEADER))
    path = tmp_path / "personne-activite.txt.gz"
    _write_extract(path, header, [
        {"Identifiant PP": "10000000001", "Code profession": "40", "Code postal (coord. structure)": "02100",
         "Nouvelle colonne ANS": "x", "Nom d'exercice": "D'ARC"},
        {"Identifiant PP": "10000000002", "Code profession": "10"},
    ])
    con = duckdb.connect()
    rows = rpps.dentistes(con, path).fetchall()
    cols = rpps.dentistes(con, path).columns
    assert len(rows) == 1
    rec = dict(zip(cols, rows[0]))
    assert rec["rpps"] == "10000000001"
    assert rec["code_postal"] == "02100"  # zéro initial conservé
    assert rec["nom"] == "D'ARC"


def test_relation_fails_loudly_when_expected_column_removed(tmp_path):
    path = tmp_path / "personne-activite.txt.gz"
    _write_extract(path, [c for c in HEADER if c != "Code mode exercice"], [])
    with pytest.raises(KeyError, match="Code mode exercice"):
        rpps.relation(duckdb.connect(), path)


def test_snapshots_sorted_and_require_main_file(tmp_path):
    for d in ("2026-12-01", "2026-11-19", "2026-11-25"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "personne-activite.txt.gz").touch()
    (tmp_path / "2026-12-05").mkdir()  # incomplet
    assert [p.name for p in rpps.snapshots(tmp_path)] == ["2026-11-19", "2026-11-25", "2026-12-01"]


def test_bodacc_where_clause():
    w = bodacc.where_clause(date(2026, 11, 18), date(2026, 11, 18))
    assert "dateparution >= date'2026-11-18'" in w
    assert 'search("dentiste") OR search("dentaire")' in w
    assert 'familleavis != "dpc"' in w


def test_download_resumable_resumes_after_cut(tmp_path):
    import httpx

    body = bytes(range(256)) * 40
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        rng = request.headers.get("range")
        calls.append(rng)
        if rng is None:
            # première réponse annonce tout mais coupe à mi-chemin
            return httpx.Response(200, headers={"content-length": str(len(body))}, content=body[:3000])
        start = int(rng.removeprefix("bytes=").rstrip("-"))
        return httpx.Response(206, content=body[start:])

    client = httpx.Client(transport=httpx.MockTransport(handler))
    dest = tmp_path / "f.download"
    archive.download_resumable("http://x/f", dest, client=client, backoff=0)
    assert dest.read_bytes() == body
    assert calls == [None, "bytes=3000-"]


# ---------------------------------------------------------------- reprise après arrêt, contrôle amont

def _serveur(corps: bytes, appels: list):
    import httpx

    def handler(request):
        rng = request.headers.get("range")
        appels.append(rng)
        if rng:
            start = int(rng.removeprefix("bytes=").rstrip("-"))
            return httpx.Response(206, content=corps[start:])
        return httpx.Response(200, content=corps)
    return httpx.Client(transport=httpx.MockTransport(handler))


def _sha1(b: bytes) -> dict:
    return {"type": "sha1", "value": hashlib.sha1(b).hexdigest()}


def test_archive_url_controle_taille_et_somme_amont(tmp_path):
    corps = b"a|b\n1|2\n"
    rec = archive.archive_url(tmp_path, "f.txt", "http://x/f", upstream_id="r", upstream_modified="t1",
                              resumable=True, expected_size=len(corps), expected_checksum=_sha1(corps),
                              client=_serveur(corps, []))
    assert rec.controle_amont == "ok" and rec.upstream_checksum == f"sha1:{hashlib.sha1(corps).hexdigest()}"
    assert not list(tmp_path.glob("*.download*"))
    sans = archive.archive_url(tmp_path / "b", "f.txt", "http://x/f", upstream_id="r", upstream_modified="t1",
                               resumable=True, client=_serveur(corps, []))
    assert sans.controle_amont == "absent"


def test_archive_url_refuse_un_fichier_tronque_puis_accepte_deux_telechargements_identiques(tmp_path):
    corps = b"a|b\n1|2\n"
    attendu = _sha1(corps + b"3|4\n")                          # métadonnées : fichier plus long
    kw = dict(upstream_id="r", upstream_modified="t1", resumable=True,
              expected_size=len(corps) + 4, expected_checksum=attendu)
    with pytest.raises(archive.TelechargementInvalide, match="taille"):
        archive.archive_url(tmp_path, "f.txt", "http://x/f", client=_serveur(corps, []), **kw)
    assert not (tmp_path / "f.txt.gz").exists() and not (tmp_path / "f.txt.download").exists()
    assert archive.read_manifest(tmp_path) == {}
    # nouvel essai : même fichier servi, à l'octet près -> ce sont les métadonnées qui sont fausses
    rec = archive.archive_url(tmp_path, "f.txt", "http://x/f", client=_serveur(corps, []), **kw)
    assert rec.controle_amont.startswith("discordant") and (tmp_path / "f.txt.gz").exists()
    # un 2e essai différent du 1er reste refusé
    autre = tmp_path / "c"
    with pytest.raises(archive.TelechargementInvalide):
        archive.archive_url(autre, "f.txt", "http://x/f", client=_serveur(corps, []), **kw)
    with pytest.raises(archive.TelechargementInvalide):
        archive.archive_url(autre, "f.txt", "http://x/f", client=_serveur(corps[:-1], []), **kw)


def test_archive_url_reprend_le_partiel_de_la_meme_publication_seulement(tmp_path):
    corps = b"0123456789" * 10
    kw = dict(upstream_id="r", resumable=True, expected_size=len(corps), expected_checksum=_sha1(corps))
    # arrêt pendant le téléchargement de la publication t1 : partiel + lien vers sa source
    (tmp_path / "f.txt.download").write_bytes(corps[:30])
    (tmp_path / "f.txt.download.json").write_text(
        '{"source": {"url": "http://x/f", "upstream_modified": "t1"}}', encoding="utf-8")
    appels = []
    archive.archive_url(tmp_path, "f.txt", "http://x/f", upstream_modified="t1", client=_serveur(corps, appels), **kw)
    assert appels == ["bytes=30-"]                                                   # reprise
    # l'amont a republié (t2) pendant l'arrêt : le partiel de t1 n'est pas complété avec t2
    d = tmp_path / "b"
    d.mkdir()
    (d / "f.txt.download").write_bytes(b"VIEUX" * 6)
    (d / "f.txt.download.json").write_text(
        '{"source": {"url": "http://x/f", "upstream_modified": "t1"}}', encoding="utf-8")
    appels = []
    archive.archive_url(d, "f.txt", "http://x/f", upstream_modified="t2", client=_serveur(corps, appels), **kw)
    assert appels == [None] and gzip.open(d / "f.txt.gz").read() == corps


def test_nettoyer_partiels_garde_la_publication_courante(tmp_path):
    for jour in ("2026-11-20", "2026-11-22"):
        (tmp_path / jour).mkdir()
        (tmp_path / jour / "f.txt.download").write_bytes(b"x" * 10)
        (tmp_path / jour / "f.txt.download.json").write_text("{}")
    assert archive.nettoyer_partiels(tmp_path, {tmp_path / "2026-11-22"}) == 12
    assert not list((tmp_path / "2026-11-20").iterdir())
    assert len(list((tmp_path / "2026-11-22").iterdir())) == 2

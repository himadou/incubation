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

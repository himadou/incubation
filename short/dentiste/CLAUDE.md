# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this directory is

A business-validation dossier, written in French, plus the Python tooling that serves it. The business idea (dossier v4.1): a **configurable file of dental practices** plus supporting content, sold to dental prosthesis labs, sales agents, freelancers and appointment-setting providers (ROME J1410 / RNCP42629). The client picks a zone (départements, région, radius around a postal code; national only under licence), a period ("apparu dans nos données entre deux dates") and a mode: **achat ponctuel**, **abonnement** or **alerte**. The full perimeter is delivered with indicator columns; contacts are supplied when they exist, with their source and a fill-rate table. The author curates data and content only: no calls, no mailings on behalf of the lab.

The decision recorded in the dossier is **"ADAPTER ; GO sous conditions"**: Phase A (demand test, CLI only) now; the full backend (Phase B) only after at least 3 pre-sales out of 30 conversations; Phase C (scheduled modes, client space) only if sales justify it.

- `projet.md` is the source of truth: the verified, versioned dossier (currently v4.1, 22/11/2026). Earlier versions (v2 "pack + suivi mensuel") are in the git history.
- `projet.html` is a pandoc render of `projet.md`. It goes stale whenever `projet.md` is edited.
- `plans/plan-v4.md` is the implementation plan for v4.1 (Phases 0, A, B, C). `plans/implementation-plan.md` is the superseded v2 plan.

Sibling projects live in `../` (e.g. `ValiWaste AI`), and a related dentist-lab idea is in `../../quick/dentist/`. Do not touch them unless asked.

## Regenerating the HTML

```bash
pandoc projet.md -s -o projet.html
```

## Editing conventions for `projet.md`

- Write in French, in the same register and terminology already used: GO/NO-GO, ADAPTER, fichier, périmètre, segment, achat ponctuel / abonnement / alerte, sites distincts, tableau de remplissage, correction gratuite, prévente, labo, praticien.
- Every factual claim has a source link (inline or in section 8 "Sources"). Claims without a source must be marked **hypothèse**. Never present an unverified figure as fact.
- Items that could not be verified go in section 7 "Ce qui n'a pas pu être vérifié". When one gets verified, move it out of section 7 and update the status table in section 0 ("Statut des points à vérifier", currently 12 points).
- When a revision changes or contradicts an earlier version, record it in section 0 under "Ce qui change par rapport à la v…" (one list per version). Do not silently overwrite it. Unresolved contradictions are stated explicitly as unresolved.
- Bump the version and date in the H1 title when making a substantive revision.
- Section structure: 0 executive summary, 1 occupation/certification, 2 candidate ideas, 3 the "format GO" sections (3.1–3.15: problème, clients, offre et configurateur, données, cadence, architecture, contenus, prix, ROI, concurrence, revue adversariale, périmètre, première vente, risques juridiques, hypothèses), 4 ideas visited, 5 revenue scenarios, 6 14-day validation plan, 7 unverified, 8 sources. Keep the numbering consistent and update cross-references when sections move.
- Prices are € HT. Payment-fee calculations use the conservative Stripe rate (2.8% + €0.25, business/premium cards).
- Legal points (anti-cadeaux law L1453-x, RGPD/CNIL, RPPS charter, reading practice websites, resale of paid-API data) are flagged "à faire valider par un avocat". Do not turn them into definitive legal advice.
- Contact-coverage figures are measured on RPPS **activity lines**, not distinct sites (22/11/2026: telephone 31 %, e-mail 4.4 %, SIRET 62 % of lines with a structure). Say which unit a figure uses.

## Code (`src/prospection/`, Python 3.12, uv)

The implementation follows `plans/plan-v4.md` phase by phase, and each phase is gated by the dossier. **Current phase: A (demand test).** Do not build beyond the current gate: no API, segment-spec engine or persistent database before the Phase B GO.

The existing commands below come from the v2 plan. `pack`, `score.py`, `phase1`, the per-practice letters (P2) and the call script (P3) are **legacy**: kept until the v4.1 flow (`fichier`, `mesure`) is used for a sale, then removed (plan Phase B, step 12). Don't extend them.

```bash
uv sync                                      # install
uv run pytest                                # all tests
uv run pytest tests/test_archive_and_rpps.py::test_bodacc_where_clause   # one test
uv run prospection archive                   # archive RPPS + FINESS + BODACC (idempotent)
uv run prospection archive --source rpps     # one source; --force re-downloads
uv run prospection phase1 --depts 69,21,23   # legacy v2 data test -> plans/phase1-results.md
uv run prospection pack data/clients/<slug>/labo.toml   # legacy v2 launch pack P1–P5
uv run prospection gratuit --dept 21 [--demo] | devis <labo.toml> --numero X | fiche-offre
```

`README.md` is the operator guide: the outputs, the client setup, the opposition list, and the definitions.

Scheduled archiving uses systemd user timers in `deploy/` (see `deploy/README.md`); v4.1 needs RPPS archived **daily** (plan A1), and a Docker `worker` will replace the timers (plan A6). `data/` is git-ignored and `PROSPECTION_DATA_DIR` overrides it.

Architecture:
- `archive.py`: the immutable raw archive in `data/raw/<source>/<AAAA-MM-JJ>/`, dated by the **upstream** publication date. Each folder has a `manifest.json` (upstream resource id, last_modified, sha256 of the uncompressed bytes). Files are stored as `.gz`. Never rewrite an archived snapshot: monthly diffs depend on this history. Large static files use `download_resumable` because static.data.gouv.fr is slow (≈1.5 MB/s) and drops connections.
- `datagouv.py`: data.gouv.fr resource URLs change with every publication, so always resolve them through the dataset API and never hard-code `static.data.gouv.fr` URLs.
- `ingest/rpps.py`: since 02/11/2026 the ANS publishes 3 unzipped TXT files (the ZIP dataset stops at the end of 2026). `relation()` reads them with DuckDB as all-varchar and selects columns **by header name** through `PERSONNE_ACTIVITE_COLUMNS`. Unknown new columns are ignored, and a missing expected column raises. Chirurgien-dentiste is `Code profession = 40`.
- `ingest/bodacc.py`: the Opendatasoft v2.1 API. Notices have no NAF field, so the join to RPPS goes through SIREN (`registre`). The daily archive keeps dentiste/dentaire notices, excluding `dpc`. The last 3 days are always refetched. In v4.1, BODACC is archived and **measured** (plan A3 bis) but never delivered at launch: no BODACC column in client files, no raw redistribution.
- `ingest/finess.py`: archives the geolocated establishments CSV (published about twice a year, `;`-separated, no header). It isn't parsed yet.
- Pipeline:
  - `qualify.py` produces the `activites` and `sites` tables. A site = an RPPS `id_structure` with at least one decision-maker (liberal + GENR01 + FON-01/FON-02), or a health centre (SA05).
  - `diff.py` compares two snapshots and gives each site a status: nouveau, déménagé, existant or disparu.
  - `score.py` (legacy scoring) builds the `cabinets` table: sites merged by address, filtered by radius around the lab's commune (geo.api.gouv.fr centroids in `data/ref/`), joined to BODACC by SIREN (RPPS's own SIREN field is empty, so it is derived from the SIRET), and scored with the hypothesis `WEIGHTS`. The address merge, radius and SIREN join are to be extracted into shared functions for v4.1.
  - `pack.py` (legacy) turns `cabinets` into P1–P5.
  - `vente.py` produces the free offer, the quote and the offer sheet.
- Documents: Jinja2 templates in `templates/` (French) are rendered to HTML, then to PDF with WeasyPrint and to DOCX with LibreOffice.
  - Letters must keep the art. 14 RGPD footer and must never offer anything to the dentist (anti-gift law).
  - The SQL strings are built with f-strings, so escape any literal containing `'`. Use the `lambda x: ...` syntax in DuckDB (the `->` arrow is deprecated).

Data facts:
- RPPS has **no activity start/end dates**, and "Code Département (structure)" is not filled. Derive the département from the postal code or commune code.
- The CPS card start date is a poor signal for "new practitioner". New practitioners are found **only by diffing archived snapshots**.
- Output carries "Source : RPPS – <date>". No patient data, no MSSanté addresses, no tracking pixels.
- Enriched values (normalised phone, SIRET found via API, FINESS, MX check) go in separate columns with source, date and confidence; never overwrite the original RPPS columns and never guess a value (an absent contact is shown as absent).

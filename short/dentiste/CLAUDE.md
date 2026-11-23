# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this directory is

A business-validation dossier, written in French, plus the Python tooling that serves it. The business idea (dossier v4.6; the product was defined in v4.1): a **configurable file of dental practices** plus supporting content, sold to dental prosthesis labs, sales agents, freelancers and appointment-setting providers (ROME J1410 / RNCP42629). The client picks a zone (départements, région, radius around a postal code; national only under licence), a period ("apparu dans nos données entre deux dates") and a mode: **achat ponctuel**, **abonnement** or **alerte**. The full perimeter is delivered with indicator columns; contacts are supplied when they exist, with their source and a fill-rate table. The author curates data and content only: no calls, no mailings on behalf of the lab.

The decision recorded in the dossier is **"ADAPTER ; GO sous conditions"**: Phase A (demand test, CLI only) now; the full backend (Phase B) only after at least 3 pre-sales out of 30 conversations; Phase C (scheduled modes, client space) only if sales justify it.

- `projet.md` is the source of truth: the verified, versioned dossier (currently v4.6, 23/11/2026: FINESS daily feed, centre operator switchboard in a separate column, sourced manual corrections; v4.5 added Annuaire santé Ameli as a phone source, reuse to be validated by the lawyer; v4.4 decided the local build of backend + frontend before the GO; v4.3 added the value-first first contact and the Sirene lab list; v4.2 added the Phase A measurements and the resulting recadrage). Earlier versions (v2 "pack + suivi mensuel") are in the git history.
- `projet.html` is a pandoc render of `projet.md`. It goes stale whenever `projet.md` is edited.
- `plans/plan-v5-local.md` is the current implementation plan (local backend + Nuxt frontend, steps L0–L5). `plans/plan-v4.md` is the v4.1 plan; its Phase A is done and its Phases B/C are superseded by plan v5. `plans/implementation-plan.md` is the superseded v2 plan.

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
- Contact-coverage figures exist in two units; always say which one a figure uses. **Activity lines** (22/11/2026: telephone 31 %, e-mail 4.4 %, SIRET 62 % of lines with a structure) and **distinct sites** after free correction (Phase A: telephone 13.4 % / 17.9 % / 42.3 % in 21 / 23 / 69, 19.8 % France; SIRET 89 % / 68 % / 92 %). With the Ameli step (v4.5, 23/11/2026) telephone reaches 66.5 % / 85.7 % / 88.4 % of distinct sites, 77.4 % France. The 40 % telephone threshold triggers a **recadrage**, not a stop; the new price is not decided.

## Code (`src/prospection/`, Python 3.12, uv)

The implementation follows `plans/plan-v4.md` phase by phase, and each phase is gated by the dossier. **Current phase (dossier v4.4, 22/11/2026): Phase A built; the author decided to build the full backend and a Nuxt 4 + Nuxt UI 4 frontend now, locally only, following `plans/plan-v5-local.md` (steps L0–L5).** The GO still comes from real pre-sales (≥ 3 of 30 conversations). Before the GO and the lawyer: no public deployment, Stripe in test mode only, no online client accounts.

```bash
uv sync                                      # install
uv run pytest                                # all tests
uv run pytest tests/test_v4.py::test_fichier_end_to_end   # one test
uv run prospection archive                   # archive RPPS + FINESS + BODACC (idempotent)
uv run prospection archive --source rpps --subset dentistes   # daily form (full copy kept once a month)
uv run prospection archive --source ameli    # CNAM Annuaire santé Ameli (weekly; dentists only from the PS file)
uv run prospection archive --source finess-structures   # ANS daily FINESS JSON (one copy a week)
uv run prospection a-completer --depts 21 [--centres]   # sites without a phone, to check by hand
uv run prospection fichier --depts 21 | --rayon 21000:40 [--periode A:B] [--commande ID] [--sans-reseau]
uv run prospection mesure --depts 21,23,69   # Phase A measurement -> plans/phaseA-mesures.md
uv run prospection gratuit --dept 21 | contenus | devis-fichier <client.toml> --numero X --depts 21 | fiche-offre | suivi-conversations | messages-linkedin <prospects.csv> | relances-courriel | relances-telephone | relances-sms
docker compose build && docker compose run --rm worker fichier --depts 21   # same CLI in the container
uv run prospection api | worker [--une-fois --sans-archive] | import | openapi   # plan v5 local backend
docker compose up -d --build                 # worker + API on 127.0.0.1:8000 + Nuxt interface on 127.0.0.1:3000
cd frontend && corepack pnpm dev | typecheck | types | test:e2e   # interface (pnpm through corepack)
```

Legacy v2 commands (`pack`, `phase1`, `devis`) and modules (`pack.py`, `score.py` scoring, `phase1.py`, templates P2/P3) are kept until the v4.1 flow is used for a sale, then removed (plan v5, L5). Don't extend them.

`README.md` is the operator guide (interface, CLI outputs, API, file definitions, opposition list, Docker); `README.fr.md` is its French translation: keep both in sync.

Archiving: systemd user timers in `deploy/` (RPPS daily, `--subset dentistes`) or the Docker `worker` (`deploy/worker.sh`, `docker-compose.yml`); one or the other. `data/` is git-ignored and `PROSPECTION_DATA_DIR` overrides it (`/data` in the image).

Architecture:
- `archive.py`: the immutable raw archive in `data/raw/<source>/<AAAA-MM-JJ>/`, dated by the **upstream** publication date. Each folder has a `manifest.json` (upstream resource id, last_modified, sha256 of the stored uncompressed bytes, `subset` when filtered). Files are stored as `.gz`. Never rewrite an archived snapshot. Large static files use `download_resumable` because static.data.gouv.fr is slow (≈1.5 MB/s) and drops connections; `transform` filters the download before storage.
- `datagouv.py`: data.gouv.fr resource URLs change with every publication, so always resolve them through the dataset API and never hard-code `static.data.gouv.fr` URLs.
- `ingest/rpps.py`: since 02/11/2026 the ANS publishes 3 unzipped TXT files (the ZIP dataset stops at the end of 2026). `relation()` reads them with DuckDB as all-varchar and selects columns **by header name** through `PERSONNE_ACTIVITE_COLUMNS`. Unknown new columns are ignored, and a missing expected column raises. Chirurgien-dentiste is `Code profession = 40`. `archive(subset="dentistes")` keeps only those lines (same file name), except for the first extract of each month.
- `ingest/bodacc.py`: the Opendatasoft v2.1 API. Notices have no NAF field, so the join to RPPS goes through SIREN (`registre`). The daily archive keeps dentiste/dentaire notices, excluding `dpc`; `load_notices` drops `annulation` notices. In v4.1, BODACC is measured (`mesure`, plan A3 bis) but never delivered: no BODACC column in client files, no raw redistribution.
- `ingest/ameli.py`: CNAM "Annuaire santé Ameli" (data.gouv.fr dataset `68e51e04c4258097a201a3cc`, Licence Ouverte 2.0, weekly). Two quoted `;` CSVs: PS (archived filtered to `type_ps_code = 5`, dentists) and CDS (health centres, full). Each file sits in the folder of its own upstream date; columns selected by header name (`PS_COLUMNS`, `CDS_COLUMNS`). No RPPS number in the file.
- `ingest/finess.py`: archives and parses the geolocated establishments CSV (`;`, no header, `structureet` lines, columns in `STRUCTUREET_COLUMNS`), and the ANS's daily **FINESS – Structures** JSON (dataset `69fb10fd3d405934d1077e01`; `archive_structures` keeps one copy a week, `INTERVALLE_JOURS`; ≈ 770 MB uncompressed, so `load_structures` writes a slim `finess_ege` parquet to `data/cache/finess-ege/` on first read; required fields in `CHAMPS_PMEJ`/`CHAMPS_EGE`).
- v4.1 pipeline:
  - `qualify.build_perimetre` → `structures`: one row per structure in sectors SA05/07/08/09, original RPPS values suffixed `_rpps`, `decideurs_liste`, `a_decideur_liberal`.
  - `perimetre.prepare()` → `structures`, `diff` (vs previous extract), `apparitions` (first archived extract per structure, cached in `data/cache/ids/`), commune rebuilt from a postal code that maps to one commune, centroid (`geocode_niveau`).
  - `dedup.py` → `groupes`: `groupe_id` = site (same SIRET or same numbered address) for distinct-site counts; `lien_id` = strict link (same SIRET, or same address and a shared practitioner), the only one that allows contact propagation.
  - `enrich/`: every added value is a row of `enrichissement` (field, value, source, method, date, confidence A/B/C); never overwrite `*_rpps` columns. `phones.py` (E.164, libphonenumber, DROM regions), `email.py` (syntax, MSSanté excluded, MX via dnspython, cache `data/cache/mx.json`), `siret.py` (API Recherche d'entreprises, ≤ 7 req/s, cache `data/cache/recherche-entreprises/`, acceptance rules in the module docstring, refuses units with `opposition_diffusion_commerciale`), `finess.py` (health centres; prefers FINESS – Structures, open EGE only; also fills `centre_gestionnaire` = operator name + switchboard, delivered in `gestionnaire`/`telephone_gestionnaire`, never in `telephone`), `manuel.py` (`data/contacts-manuels.csv`, hand-kept, never overwritten: sourced additions with confidence B and lowest priority, `invalider`, excluded domains, 6-month expiry; tables `manuel_rejets`, `manuel_conflits`, `manuel_invalides`, the latter applied in `correction.resolve`), `ameli.py` (phones for structures without an RPPS phone: surname + first name + postal code, then the address must match via `siret.address_match`; several distinct numbers = none; centres by FINESS; reasons in `ameli_essais`; propagation within `lien_id`; lowest priority in `correction.PRIORITE`).
  - `correction.py`: `run()` executes the steps; `resolve(etape)` builds `contacts` (delivered value + source per field) for a cumulative step of `ETAPES`, used by `mesure` to measure each step.
  - `fichier.py`: zone (`--depts` / `--rayon`), period, opposition (`opposition.py`, common list `data/opposition.csv`), CSV + XLSX with cover sheet and fill-rate table; `COLUMNS` follows dossier §3.4. Future Phase B executor of the segment spec.
  - `completer.py` (`a-completer`): sites still without a phone, centres grouped by operator, to check by hand; never fills anything itself.
  - `mesure.py` → `plans/phaseA-mesures.md` (counts only, it is committed) + samples in `data/out/mesure/`.
  - `vente.py`: free 20-line extract, v4.1 quote (`devis-fichier`, price tier by distinct sites), offer sheet; `contenus.py`: C1 letters, C2 follow-up sheet, C3 kit; `linkedin.py`: personalised LinkedIn messages per segment (labo, agent, freelance, prestataire RDV, agence) for a hand-kept list; value first (v4.3): the message after acceptance is a zone summary (counts and commune names only, no personal data), the 20-line extract goes out only when the prospect replies « extrait », the 20-minute call is asked after; copied by hand, never sent automatically; `relances.py`: e-mail follow-up drafts (`.eml`) derived from each row of the tracking sheet (one first-contact follow-up at most, never sent automatically); `appels.py`: phone follow-up sheet from the same rules (`relances.type_relance`; the first-contact follow-up happens once whatever the channel); `sms.py`: SMS follow-ups, never cold (after a conversation only, mobile numbers only, STOP to refuse; legal point for the lawyer), GSM-7 length check; `conversations.py`: the demand-test tracking sheet (written under `data/`, never overwritten without `force`).
- Plan v5 L2 (done): `segment.py` = versioned segment spec (pydantic `SpecV1`; add `SpecV<n>` + an entry in `MONTEES` to evolve it), `executer` (filters on top of `fichier.compute`), `produire` (file with chosen columns; `fichier.write(colonnes=…, spec_version=…)`), `prix`, `apercu` (cache-only, no network). `historique.py` = per-day parquet snapshots + safety checks (`controler`, journal of accepted/blocked days), full rebuild of the history tables from all accepted days (`construire`, idempotent), atomic publication via `data/historique/COURANT`; `DELAI_DISPARU` = 3 extractions (hypothesis). The API keeps the current perimeter in memory behind a lock (DuckDB connections are not thread-safe).
- Plan v5 L4 (done): `frontend/` = Nuxt 4 + Nuxt UI 4 SPA (`ssr: false`), French, dashboard layout; typed client `openapi-fetch` + `app/types/api.d.ts` generated from `api/openapi.json` (`pnpm types`); `composables/useApi.ts` (`appel` shows problem+json errors as toasts, `suivreTache` polls worker tasks); the toast and API base are captured once by `plugins/contexte.ts` because they cannot be used after an `await`. No business rule in the interface: lists come from `GET /v1/referentiels`. Reka Select items cannot have an empty-string value (use a sentinel). Playwright journey in `e2e/` on isolated data (API 8001, UI 3001, `NUXT_BUILD_DIR=.nuxt-e2e`).
- Plan v5 L3 (trimmed, done): `api/metier.py` = business routes (prospects + messages + extract on request, conversations + `synthese` decision, clients, orders with quote / production / delivery log, opt-outs); `api/cache.py` = current perimeter in memory + `VERROU`. **The SQLite base is the only source of prospects and conversations**: the XLSX tracking sheet is an export (`conversations.exporter`), follow-ups read the base (`relances.charger_suivi`), and a sheet is imported only with an explicit path. Deferred: Stripe test mode, scheduled subscriptions/alerts, signed links, follow-ups in the API.
- Plan v5 backend (L1 done): `store.py` = SQLite business base `data/app.sqlite`, numbered migrations (`PRAGMA user_version`; never edit an applied migration, add one), task queue table `tache`, key/value `etat` (worker heartbeat); `importer.py` loads the prospect CSVs and the tracking sheet idempotently; `taches.py` = task types run by the worker (same functions as the CLI; results give paths relative to `DATA_DIR`); `worker.py` = only writer of RPPS data, runs queued tasks and schedules archiving; `api/` = FastAPI `/v1` (`app.py` routes without business logic, `schemas.py` = the contract). After any API change run `uv run prospection openapi`: `test_contrat_openapi_a_jour` compares `api/openapi.json` with the code.
- Documents: Jinja2 templates in `templates/` (French) are rendered to HTML, then to PDF with WeasyPrint and to DOCX with LibreOffice.
  - Letters must keep the art. 14 RGPD footer and must never offer anything to the dentist (anti-gift law); `test_courriers_modeles_sans_avantage` checks the C1 templates.
  - The SQL strings are built with f-strings, so escape any literal containing `'`. Use the `lambda x: ...` syntax in DuckDB (the `->` arrow is deprecated). DuckDB relations have no `fetchone()` and a half-read `execute()` blocks the connection: use `fetchall()`.

Data facts:
- RPPS has **no activity start/end dates**, and "Code Département (structure)" is not filled. Derive the département from the postal code or commune code. When the commune is empty, the commune code is empty too; the postal code is always filled.
- "Code mode exercice" is filled on every line of the downloaded extract (L/S/B); the "empty" observation in the dossier came from the data.gouv.fr tabular API.
- Within one structure the phone has at most one value; propagation is useful only across structures of the same site. Health centres without an RPPS phone have no FINESS phone either (measured 22/11/2026).
- Ameli (measured 23/11/2026): 45,454 dentist entries in France, 69 % with a phone, about 1,000 mobiles. Where RPPS already has a phone, the Ameli match gives the same number in 88.4 % of 3,016 structures (differences: other line of the same practice, mobile vs landline).
- Checked 23/11/2026 and dropped: ROR public data (3 of 145 dental centres in PACA, 0 in Bourgogne-Franche-Comté, no private practices), Santé.fr accessibility directory (533 dentists). FINESS – Structures adds 1 centre phone in France but gives the operator switchboard for 1,101 centres (67 of the 310 centres still without a phone).
- The CPS card start date is a poor signal for "new practitioner". New practitioners are found **only by diffing archived snapshots**.
- Output carries "Source : RPPS – <date>". No patient data, no MSSanté addresses, no tracking pixels.

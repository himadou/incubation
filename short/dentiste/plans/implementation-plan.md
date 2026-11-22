# Implementation plan — Pack de prospection locale + suivi mensuel

> **Superseded (22/11/2026).** The dossier is now v4.1 (`projet.md`); the current plan is `plans/plan-v4.md`. This v2 plan is kept for history. Section numbers below refer to dossier v2 (git history).

Source: `projet.md` v2 (17/11/2026). Section numbers below refer to that document.
Written 19/11/2026.

## Status (19/11/2026)

The tooling was built ahead of the gates, at the user's request. See `README.md` for how to run it.

| Phase | Status |
|---|---|
| 0 Setup | Done. Snapshot RPPS 19/11/2026, FINESS 12/05/2026, BODACC 11/2024–11/2026. The systemd timers are written but **not enabled**. |
| 1 Data test | Tooling done (`prospection phase1`). The stock and BODACC flows are measured in `plans/phase1-results.md`. The **snapshot comparison is pending** a second RPPS extract. The easyfichiers comparison needs the €79 purchase. |
| 2 Sales kit | Done: free offer, P1–P6 templates, offer sheet. The texts need proofreading, and the RGPD kit needs a lawyer. |
| 3 Validation | Not started (sales work: 30 conversations). |
| 4 MVP | Done: scoring, BODACC SIREN join, address merging, `prospection pack`. Google Sheets push not done; the XLSX files import as they are. |
| 5 Monthly follow-up | Not started. |

## Guiding rule

The dossier's decision is **GO sous conditions**. Build only what each gate needs, and nothing beyond it:

- **Gate 1 (day 2):** the data has to be good enough. If it isn't, stop (§6, J1–2).
- **Gate 2 (day 14):** at least 3 pre-sales out of 30 conversations. With 1–2, adjust; with 0, stop (§6).
- **Gate 3 (before the first paid delivery):** a lawyer validates the anti-cadeaux scope and the RGPD art. 28 sub-processing contract (§3.12).

The full MVP (§3.9, about 2 days) is built only after Gate 2. Before that, the only code is the minimum needed for the day 1–2 data test and the free CSV.

---

## Phase 0 — Setup (½ day, start now)

Archiving the extracts can't wait: monthly diffs need history, and every day without an archive is lost history (§3.10).

1. Create the code layout under `short/dentiste/`:
   ```
   src/prospection/        # Python package
     ingest/  rpps.py  finess.py  bodacc.py
     diff.py  qualify.py  score.py  export.py
   data/raw/rpps/YYYY-MM-DD/   # archived extracts (git-ignored)
   data/out/                   # generated deliverables (git-ignored)
   templates/                  # letters, script, RGPD kit (P2, P3, P5)
   tests/
   ```
   Tooling: Python 3.12, `uv`, pandas or DuckDB (DuckDB is preferred for diffing large extracts), pytest.
2. **Archive script** `ingest/rpps.py --archive`: download the Annuaire Santé open TXT extract (`|`-separated, UTF-8) into a dated folder, with a checksum. Run it from a cron job or systemd timer at least weekly.
3. **Check the new format first.** The ANS changed its public extracts on 02/11/2026 (link in §8). Read the current DSFT before writing any parser. The parser must select columns by header name and ignore unknown columns.
4. Same treatment for FINESS (health centres) and the BODACC API (bulletin A for creations and cessions, bulletin B for removals). Confirm the API endpoint and filters. NAF 8623Z filtering is unverified (§7).

## Phase 1 — Data test, Gate 1 (J1–2, §6)

Goal: measure whether there is enough actionable volume, and how the data compares with easyfichiers.

1. **Parse and qualify** (`qualify.py`). Keep chirurgiens-dentistes with:
   - mode d'exercice libéral (TRE_R23)
   - not a replacement, via genre d'activité (TRE_R22)
   - their specialty (TRE_R38), sector (TRE_R02) and site SIRET/FINESS

   Derive the département from the **postal code or commune code**. The département field is empty.
2. **Diff** (`diff.py`) two archived extracts, and classify each record as `nouveau`, `déménagé` or `disparu`. Identify people by RPPS ID and sites by SIRET/FINESS. There are no activity dates in RPPS (§0 point 5), so the diff is the only way to detect new practitioners. Don't use the CPS card start date.
   - If only one archive exists so far, look for an older extract (data.gouv.fr history) to get a first diff.
3. Run this on **3 test départements** (urban, intermediate, rural).
4. Buy **one** easyfichiers file with "Période de Création" (€79) for one of those départements and measure the overlap with the qualified RPPS list.
5. **Gate 1:** STOP if there is fewer than 1 actionable independent decision-maker per month outside the big cities, or if Sirene/easyfichiers already covers ≥ 90 % of the qualified list.

Tests: parser fixtures with an added unknown column, postal code → département derivation (Corsica 2A/2B, DOM 97x), and diff classification.

## Phase 2 — Sales kit (J3–5)

1. **Free offer:** a script `export.py --free --dept XX` writes the CSV of new practitioners for one département, with the "Source : RPPS – <date>" line.
2. **Minimal P1–P6 (§3.4):**
   - **P1** is the same export with all columns, plus an empty `statut de contact` column and a cover sheet.
   - **P2/P3/P5** are written by hand (or drafted with an LLM) in `templates/`: 2 letters with a "code PRO-xx" to quote, a 1–2 page call script, and the RGPD kit (art. 14 notice, opt-out, **no gift or benefit to the dentist**).
   - **P4** is a Google Sheet tracking template (J+7 call, J+21 letter).
   - **P6** is a quote and invoice template from an e-invoicing-ready tool, including the line "aucune garantie de résultat".
3. A one-page offer sheet.

## Phase 3 — Validation, Gate 2 (J5–14, §6 and §3.11)

Phase 3 is sales work, not code.

1. Build the call list of labs in the 3 test départements (lesprothesistesdentairesfrancais.fr, protesia.net).
2. Hold 30 conversations with lab managers, each showing **their own** real list. Log the objections, especially about easyfichiers and the price.
3. Ask for pre-sales with a payment link or a signed quote. The launch offer is €250 HT for the first 10, in exchange for feedback at 60 days.
4. Interview 5 dentists who installed less than 2 years ago about how they chose their labs.
5. In parallel, book the **lawyer** consultation (Gate 3).
6. ADF congress, 25–28/11/2026: check first whether a non-health-professional can get a badge.
7. **Gate 2:** ≥ 3 pre-sales → Phase 4. 1–2 → adjust the offer or price, then make 15 more calls. 0 → stop.

## Phase 4 — MVP build (≈ 2 days, after GO, §3.9)

1. **Scoring** (`score.py`): start with a transparent, tunable heuristic.
   - Inputs: distance from the lab (geocoded commune, straight-line distance at first), new practitioner > moved > existing, cabinet over centre, and a BODACC signal (creation or takeover).
   - This heuristic is a **hypothèse**. Tune it with campaign results.
2. **BODACC join:** match on SIRET/SIREN to RPPS sites. Publish no raw BODACC data, and drop withdrawn notices (§3.12).
3. **Export to Google Sheets** (gspread with a service account) and CSV. The cover sheet shows the zone, the update date and the RPPS source mention.
4. **Per-practice letters:** fill the P2 templates for each priority practice and produce PDFs (e.g. Jinja2 + WeasyPrint). The LLM drafts text only. No patient data, and no tracking pixels.
5. A **pack runbook** `make pack LAB=<id> ZONE=<rayon km>` that produces P1, P2 and P4 for one lab in a single command.
6. Payments: SEPA transfer first, then a Stripe payment link.

## Phase 5 — Monthly follow-up (first subscriber, §3.4 S1–S6)

1. A **monthly job**: archive the extract, diff it against last month, keep the changes for each client zone (S1), and draft letters for new practitioners only (S2).
2. **Opposition list (S5):** one shared file per lab. It is applied as a hard filter before every export, and tests must cover this.
3. **Report (S4):** a one-page PDF with the 6 indicators, read from the client's tracking sheet (S3). It also lists practices to follow up and oppositions received.
4. Monthly invoicing (S6).
5. Per subscriber, the target is ≤ 1.5 h of manual work per month (§5 hypothesis). Automate whatever goes over that.

## Later (after the first sales, §3.4 "À ajouter ensuite")

Zone sheet PDF, visit route (check the OSRM/ORS licences first), QR codes and a landing page (check the CNIL exemption first), a one-page onboarding guide, and cessation/takeover alerts as the €149 Standard option.

## Compliance checklist (blocks the first delivery)

- [ ] Lawyer: anti-cadeaux scope, commercial discount (L1453-6 3°), whether the service counts as an "indirect" benefit.
- [ ] Art. 28 sub-processing contract template (the lab is the controller).
- [ ] Processing register, legitimate-interest assessment, 3-year retention period for RPPS data.
- [ ] Read the RPPS usage charter PDF (not read yet, §7).
- [ ] Micro-entreprise registration and an e-invoicing-compatible tool.

## Out of scope (§3.3, §3.9)

Importing the lab's client list, scraping dentist websites, price comparisons, MSSanté addresses, patient data, software integration, and any result guarantee.

# Fichier de cabinets dentaires configurable — production

These tools produce what the business sells under dossier **v4.2** (`projet.md`, 22/11/2026; product defined in v4.1): a **file of dental practices** for a chosen zone (départements or a radius around a postal code), delivered over the **full perimeter** with indicator columns, contact values with their **source**, a **fill-rate table**, and supporting content (3 template letters, a follow-up sheet, an information and opposition kit). The data comes from public sources: RPPS (Annuaire Santé), FINESS, the Sirene base (API Recherche d'entreprises) and BODACC.

The plan is `plans/plan-v4.md`. We are in **Phase A** (demand test): everything runs from the command line, and there is no API yet. The Phase A measurements are in `plans/phaseA-mesures.md`.

## Setup (once)

```bash
uv sync                                      # Python 3.12 + dependencies
uv run prospection archive                   # first data download (~10 min: data.gouv.fr is slow)
cp templates/vendeur.example.toml data/vendeur.toml   # then fill in your details and prices
```

Requirements: [uv](https://docs.astral.sh/uv/). PDFs need Pango (preinstalled on most Linux desktops). The editable `.docx` letters need LibreOffice; without it, only the PDFs are generated. The SIRET lookup and the e-mail MX check need network access; their answers are cached in `data/cache/`.

**Keep the archive running, every day.** RPPS has no installation dates: a practice is "new" only by comparison with earlier extracts, and data.gouv.fr keeps only the latest one. The `apparu_le` column and the period filter depend on this history (dossier §3.5). Use one of:

- the systemd timers in `deploy/` (see `deploy/README.md`): RPPS checked at 8:00 and 16:00, dentist lines only except for the first extract of each month, kept in full;
- the Docker worker: `docker compose up -d worker` (see below).

Everything generated goes under `data/`. It is git-ignored because it holds personal data (practitioners' names and addresses). Don't commit it or share it outside a client's delivery.

## Producing the outputs

| What | Command | Output |
|---|---|---|
| File for a zone | `uv run prospection fichier --depts 21` or `--rayon 21000:40` | `data/out/fichiers/<commande or zone>/<extract date>/`: CSV + XLSX (sheets Lisez-moi, Cabinets, Remplissage) |
| Free 20-line extract | `uv run prospection gratuit --dept 21` (or `--rayon`) | `data/out/gratuit/<zone>/<date>/`: extract, letter C1 "nouvel installé", empty follow-up sheet |
| Content C1–C3 | `uv run prospection contenus` | `data/out/contenus/<date>/`: 3 letters (PDF + DOCX), follow-up sheet, kit |
| Quote | `uv run prospection devis-fichier <client.toml> --numero D2026-001 --depts 21 [--abonnement]` | `<client dir>/devis/` |
| Conversation tracking sheet (export) | `uv run prospection suivi-conversations` (`--vierge` for an empty 30-row sheet) | `data/out/conversations/suivi-conversations-<date>.xlsx`: export of the local base, which is the only source; edits made in the sheet are not read back |
| LinkedIn messages (labs, agents, freelances, appointment providers, agencies) | `uv run prospection messages-linkedin data/linkedin/prospects.csv [--rayon 40]` (list kept by hand, model in `templates/prospects-linkedin.example.csv`; `zone` = départements or `CP:km`) | `data/out/linkedin/<date>/`: CSV + Markdown (invitation ≤ 300 characters; message after acceptance = figures of the prospect's zone, no personal data, then "répondez « extrait »"; one follow-up). The 20-line extract is sent only when the prospect replies |
| E-mail follow-ups | `uv run prospection relances-courriel` (reads the local base; `--suivi file.xlsx` to read a sheet) | `data/out/relances/<date>/`: one `.eml` draft per e-mail + CSV/Markdown summary |
| Phone follow-ups | `uv run prospection relances-telephone` (reads the local base) | `data/out/relances/<date>/relances-telephone.md` + CSV: opening line, answers, voicemail, what to record |
| SMS follow-ups (after a conversation only, mobiles only) | `uv run prospection relances-sms` | `data/out/relances/<date>/relances-sms.md` + CSV (length, encoding, segments) |
| Offer sheet (1 page) | `uv run prospection fiche-offre` | `data/out/fiche-offre.pdf` |
| Phase A measurement | `uv run prospection mesure --depts 21,23,69` | `plans/phaseA-mesures.md` (counts only) + `data/out/mesure/<date>/` (samples to check by hand) |

Options of `fichier`:
- `--periode 2026-11-20:2026-12-31` keeps practices that **appeared in our archive** between two dates.
- `--commande ID` names the output folder and prints the ID on the cover sheet.
- `--opposition file.csv` adds a client-specific opposition list to the common one.
- `--sans-reseau` uses the caches only, with no API or DNS calls.
- `--sans-siret` skips the SIRET lookup.

The command logs the number of distinct sites and the matching price tier (§3.8, hypothesis).

Orders come in through a Tally form: its specification and the mapping from answers to commands are in `docs/formulaire-commande-tally.md`. Payment goes through Stripe payment links, one per amount: see `docs/liens-paiement-stripe.md` and `scripts/stripe-liens.sh` (test mode by default). The interview guide for the 30 demand-test conversations is `docs/script-conversations.md`. The questions to put to the lawyer before the first sale are in `docs/questions-avocat.md`.

The client TOML for `devis-fichier` has a `[client]` (or `[labo]`) section with `nom`, `adresse`, `code_postal`, `commune` and optionally `siret` (see `templates/labo.example.toml`).

### Docker

```bash
docker compose build                                   # add --build-arg WITH_LIBREOFFICE=1 for DOCX letters
docker compose up -d worker                            # archiving every WORKER_INTERVAL_HOURS (default 8)
docker compose run --rm worker fichier --depts 21      # any command, run once
```

The image holds no data: `./data` is mounted on `/data`, and `./plans` on `/app/plans` for `mesure`. Copy `.env.example` to `.env` to set the interval or the user ID. Run either the worker or the systemd timers, not both.

## Local API and worker (plan v5, L1)

The backend runs locally (`plans/plan-v5-local.md`); the Nuxt frontend comes in step L4.

```bash
docker compose up -d --build          # worker + API ; http://localhost:8000/docs
# or without Docker, in two terminals:
uv run prospection api                # http://127.0.0.1:8000/docs
uv run prospection worker             # task queue + archiving every 8 h (--sans-archive, --une-fois)
uv run prospection import             # load data/linkedin/prospects*.csv into the base (--suivi X.xlsx: one-off import of a sheet)
uv run prospection openapi            # re-export api/openapi.json after any API change (a test checks it)
```

- **Business base:** `data/app.sqlite` (prospects, conversations, clients, orders, deliveries, subscriptions, opt-outs, tasks). Personal data: never commit it. Schema changes go through numbered migrations in `store.py`.
- **Conversations live only in the base** (since L3): enter them in the UI or through the API; the XLSX sheet is an export. The old sheet `data/conversations/suivi-conversations.xlsx` was imported once on 22/11/2026; it is read again only with `import --suivi`, and a field filled there then replaces the base value.
- **Import** is idempotent: running it again updates rows and never erases a filled value with an empty cell. Contacts not found yet (`[Prénom]`) are imported with an empty first name.
- **Long jobs** (the 20-line extract: up to 5 minutes the first time because of SIRET lookups) are queued with `POST /v1/taches` and run by the worker; `GET /v1/taches/{id}` gives the status, and produced files are downloaded from `GET /v1/sorties/<path>` (only under `data/out/`).
- **Errors** use `application/problem+json`. CORS allows `CORS_ORIGINS` only (default `http://localhost:3000`). The API listens on 127.0.0.1: local use only before the GO.
- One worker only: the Docker `worker` or `uv run prospection worker`, not both.

### Business API (L3, trimmed)

- **Prospects:** `GET/POST /v1/prospects`, `GET/PATCH/DELETE /v1/prospects/{id}`; `POST /v1/prospects/{id}/messages` returns the LinkedIn invitation, the message after acceptance (zone summary) and the follow-up, to copy by hand; `POST /v1/prospects/{id}/extrait` queues the 20-line extract of the prospect's zone, **only when the prospect replied « extrait »**. A prospect marked `opposition` gets neither, and the refusal is copied to their conversations.
- **Conversations:** `GET/POST /v1/conversations`, `PATCH /v1/conversations/{id}` (fields of the notes sheet, allowed values checked), `GET /v1/conversations/export` (XLSX), `GET /v1/synthese`: the same figures as the sheet's summary and the decision (GO ≥ 3 pre-sales, i.e. quote signed or paid; AJUSTER 1–2; STOP 0 after 30 conversations).
- **Clients and orders:** `GET/POST/PATCH /v1/clients`; `POST /v1/commandes` (client + segment spec; price from the preview, or imposed for a national licence; numbers `C<year>-NNN`), `PATCH` (status `brouillon → devis_envoye → payee → livree`, or `annulee`), `POST /v1/commandes/{id}/devis` (PDF `D<year>-NNN`), `POST /v1/commandes/{id}/produire` (worker task; paid orders only, or `essai=true` for a check file that is not logged). Each production is logged in `livraison` (extraction date, file, sha256, delivered structures).
- **Opt-outs:** `GET/POST /v1/oppositions`, `DELETE` to correct a typo only. They apply to every preview and every file, on top of `data/opposition.csv`.
- **Deferred** (decided 22/11/2026): Stripe test mode (a ready-made payment link is enough for a pre-sale), scheduled subscriptions and alerts (by hand until there is a subscriber; L5), signed download links, follow-up drafts in the API (the CLI produces them from the base).

### Web interface (L4: Nuxt 4 + Nuxt UI 4)

```bash
docker compose up -d --build          # worker + API + interface: http://localhost:3000
# or without Docker (API and worker started as above):
cd frontend && corepack pnpm install && corepack pnpm dev      # http://127.0.0.1:3000
```

- Pages: **Tableau de bord** (GO / AJUSTER / STOP decision, pre-sales and conversations against their targets, per-segment table, objections, archive and worker state, recent appearances), **Configurateur** (replaces the Tally form: zone, period, filters, columns, format, mode, live preview and price, client commitments, order creation), **Commandes** (quote PDF, status, production, delivery log with downloads), **Clients**, **Prospects** (LinkedIn messages with copy buttons; the 20-line extract only after ticking that the prospect replied « extrait »; new conversation; refusal of contact), **Conversations** (the notes sheet of the script, grouped by part, allowed values as lists; XLSX export), **Historique** (events with filters, blocked days, alerts), **Oppositions**.
- The interface only calls the API `/v1`; it holds no business rule. Types come from the contract: after an API change, `uv run prospection openapi` then `corepack pnpm types` in `frontend/`. Reference lists (fields, allowed values, prices) come from `GET /v1/referentiels`.
- Nothing is sent from the interface: messages are copied by hand, files are downloaded and sent by the operator.
- Checks: `corepack pnpm typecheck`; `corepack pnpm test:e2e` runs the Playwright journey (prospect → messages → client → configurator → order → quote → paid → production → delivery) against its own API on port 8001 and a fresh database in `frontend/.e2e-data` (the real `data/app.sqlite` is never touched; uses the installed Google Chrome, `PW_CHANNEL` to change).

### Segment spec, history and preview (L2)

- **Segment spec** (`segment.py`, dossier §3.6): zone (`departements`, `region`, `rayon`, `national` = licence), optional period « apparus entre », filters (structure types, minimum size, status, with phone / e-mail / SIRET, excluded specialties), columns (`standard`, `essentielles` or a list), format, mode (ponctuel, abonnement, alerte + frequency). Its version is written in every delivered file. `POST /v1/segments/valider` normalises a spec; a task of type `fichier` produces the file of a spec.
- **Preview:** `POST /v1/apercu` returns distinct sites, fill rate by source, price (one tier on the total of sites; national = licence on quote) and rows removed by opt-out or filters, on the current extraction, without network calls (≈ 1.5 s, 4 s the first time).
- **History** (`historique.py`, written by the worker after each archive): each RPPS extraction becomes a per-day snapshot in `data/historique/snapshots/` after the safety checks (empty file or a drop of more than 10 % of structures blocks the day, which then does not count as an absence; `historique.debloquer(jour)` after a manual check). The tables `structure`, `praticien_structure`, `evenement`, `ids_vus`, `snapshot` are then rebuilt from all accepted days and published by swapping `data/historique/COURANT` (3 versions kept). Events: `apparu`, `praticien_nouveau`, `demenage`, `contact_modifie`, `disparu` (absent from 3 consecutive extractions), `reapparu`. `GET /v1/historique` (days, blocked days, alerts such as no new extraction for 3 days) and `GET /v1/evenements` (filters by type, dates, départements).

## The file

**Unit.** One row = one RPPS structure: cabinet individuel, cabinet de groupe, société d'exercice or centre de santé. Hospitals, universities and other sectors are out of the perimeter. `groupe_id` groups the structures of one **physical site**: same SIRET, or same normalised address with a street number. Prices and counts use **distinct sites**.

**Contacts.** They are supplied when they exist, each with its source, and are never guessed. An empty cell means no value was found in the official sources. Values are chosen in this order:

1. the structure's own RPPS value;
2. a value **propagated** from another structure of the same site, only when the two structures share a practitioner or a SIRET and the site has a single value;
3. FINESS (health centres);
4. the API Recherche d'entreprises (SIRET only).

Phones are normalised to E.164. Invalid phones, malformed e-mails, MSSanté addresses and domains without an MX record are not delivered. The `*_rpps` columns keep the original RPPS values untouched.

**SIRET lookup.** A SIRET is accepted only when all of these hold:
- there is a single active establishment at the RPPS postal code;
- its address matches (same street number, similar street name; the threshold is a hypothesis);
- the company has **not** opposed commercial reuse of its Sirene data (RGPD art. 21 §2).

**Status and dates.**
- `statut` is relative to the previous archived extract: `nouveau`, `déménagé` or `existant`. Rows that disappeared are not delivered in Phase A; the 2–3 day delay comes in Phase B.
- `apparu_le` is the first archived extract containing the structure; `stock` means it was present when the archive started.

**Opposition.** `data/opposition.csv` is the common list, applied to every export: `;`-separated, with columns `rpps`, `id_structure` and `siret`, and one filled column per line is enough. An opposing practitioner removes every structure where they practise.

```
rpps;id_structure;siret
10101234567;;
;R10100000785250;
```

**BODACC** is archived and measured in `mesure` (plan A3 bis) but **never delivered** at launch.

## Legacy (v2)

`pack`, `phase1` and `devis` (the v2 quote) implement the v2 offer: the per-lab launch pack P1–P5 with per-practice letters, BODACC scoring (`WEIGHTS` in `src/prospection/score.py`) and the call script. The v2 data test is in `plans/phase1-results.md`. Under v4.1:

- the pack is replaced by the configurable file;
- the score is postponed;
- BODACC is measured only;
- the letters become the 3 C1 templates;
- the call script is postponed.

This code is kept until the v4.1 flow has been used for a sale, then removed (plan Phase B). Don't extend it.

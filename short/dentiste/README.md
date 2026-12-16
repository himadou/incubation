# Fichier de cabinets dentaires configurable — production

*Version française : [README.fr.md](README.fr.md).*

These tools produce what the business sells under dossier **v4.7** (`projet.md`, 23/11/2026; product defined in v4.1): a **file of dental practices** for a chosen zone (départements, région, or a radius around a postal code; national only under licence), delivered over the **full perimeter** with indicator columns, contact values with their **source**, a **fill-rate table**, and supporting content (3 template letters, a follow-up sheet, an information and opposition kit). The data comes from public sources: RPPS (Annuaire Santé), FINESS, the Sirene base (API Recherche d'entreprises), the CNAM's Annuaire santé Ameli (phones) and BODACC.

**Where we are.** Phase A (demand test) is built and measured (`plans/phaseA-mesures.md`). Following `plans/plan-v5-local.md`, the full backend (API, worker, SQLite base) and a web interface (Nuxt 4 + Nuxt UI 4) now run **locally only** (steps L1–L4 done; L5 remains). Dossier v4.13 (03/12/2026) plans finer event categories for the client file (`plans/plan-classification-prospection.md`). Dossier v4.12 (29/11/2026) added a **Recrutement** page to find the dental labs to contact around a practice, from the Sirene base ([The Recrutement page](#the-recrutement-page-dental-labs)). The GO still comes from real pre-sales: at least 3 out of 30 conversations. Before the GO and the lawyer: no public deployment, Stripe in test mode only, no online client accounts.

## Quick start

```bash
cp templates/vendeur.example.toml data/vendeur.toml   # once: fill in your details and prices
docker compose up -d --build                          # worker + API + interface
```

- Interface: **http://localhost:3000**
- API and its documentation: http://localhost:8000/docs

Everything listens on 127.0.0.1 only. The first archive download takes about 10 minutes (data.gouv.fr is slow); the worker starts it by itself.

## Setup without Docker

```bash
uv sync                                      # Python 3.12 + dependencies
uv run prospection archive                   # first data download (~10 min)
cp templates/vendeur.example.toml data/vendeur.toml
```

Requirements: [uv](https://docs.astral.sh/uv/); for the interface, Node 24 and pnpm through corepack. PDFs need Pango (preinstalled on most Linux desktops). The editable `.docx` letters need LibreOffice; without it, only the PDFs are generated. The SIRET lookup and the e-mail MX check need network access; their answers are cached in `data/cache/`.

Then, in three terminals:

```bash
uv run prospection api                # http://127.0.0.1:8000/docs
uv run prospection worker             # task queue + archiving every 8 h (--sans-archive, --une-fois)
cd frontend && corepack pnpm install && corepack pnpm dev      # http://127.0.0.1:3000
```

Run one worker only: the Docker `worker` or `uv run prospection worker`, not both (nor the systemd timers alongside).

**Keep the archive running, every day.** RPPS has no installation dates: a practice is "new" only by comparison with earlier extracts, and data.gouv.fr keeps only the latest one. The `apparu_le` column, the period filter and the history depend on this archive (dossier §3.5). Use one of:

- the Docker worker (`docker compose up -d worker`), which checks every `WORKER_INTERVAL_HOURS` (default 2) and downloads only a new publication; it also re-imports the Sirene labs of all France once a week (7 days after the last successful France import, at once if there was none, retried no sooner than 6 h after a failure; not with `--sans-archive`);
- the systemd timers in `deploy/` (see `deploy/README.md`): RPPS checked at 8:00 and 16:00, dentist lines only except for the first extract of each month, kept in full.

**Machine switched off or stopped mid-download.** Docker restarts the worker at boot; it archives the current publication right away and the history continues from the last valid extraction, however long the gap (events then read "entre le X et le Y"). Publications that came out while the machine was off are lost (data.gouv.fr keeps only the latest): only date precision and short-lived events are lost, no practice or practitioner. A partial download resumes only if it belongs to the same publication; every file is checked against the size and sha1 published by data.gouv.fr (a mismatch blocks archiving, unless two full downloads give the same file: it is then archived with `controle_amont = "discordant"`). After a failure, retries come after 15, 30 then 60 min. `GET /v1/etat` → `couverture` (publications archived / published, missed days) is shown on the dashboard.

**Personal data.** Everything generated goes under `data/` (archive, `app.sqlite`, files). It is git-ignored because it holds practitioners' names and addresses. Don't commit it or share it outside a client's delivery.

## Day-to-day work in the interface

| Page | What it is for |
|---|---|
| **Tableau de bord** | GO / AJUSTER / STOP decision, pre-sales and conversations against their targets, per-segment table, objections, archive and worker state, recent appearances |
| **Recrutement** | Dental labs from Sirene around a practice, a postal code or a commune: profile filters with counts, radius, score with its reasons, zone active (new practices nearby), side panel, manual signals, adding labs to Prospects, « Export Excel » of every filtered lab; see [The Recrutement page](#the-recrutement-page-dental-labs) |
| **Prospects** | The prospect list. For each one: the LinkedIn messages with copy buttons; an **extract preview** to check its content at any time (before any message or reply; separate `data/out/apercu-extrait/` folder, files prefixed `APERCU-`, marked « NE PAS ENVOYER »); the 20-line extract to send, only after ticking that the prospect replied « extrait »; a new conversation; refusal of contact; deletion (the prospect's conversations stay, detached; refused for a prospect who refused contact, so the refusal stays known) |
| **Conversations** | The notes sheet of `docs/script-conversations.md`, grouped by part (B to E), allowed values as lists; XLSX export |
| **Configurateur** | Replaces the Tally form: zone, period, filters, columns, format, mode, live preview and price, client commitments, order creation |
| **Commandes** | Quote PDF, status (`brouillon → devis_envoye → payee → livree`), production of the file (paid orders only), delivery log with downloads |
| **Clients** | Client details used on quotes |
| **Historique** | Events for a dental lab(#events-for-a-dental-lab): the « Événement » column and filter show them (administrative ones hidden by default), one figure card each; the RPPS change they come from is shown small under the badge and filterable in « Filtres avancés ». « Labos à proximité » on new, moved or taken-over practices opens Recrutement around them. Events (appearances, new practitioners, moves, contact changes, successions, attachments, detachments, disappearances) with filters, sort by date (default) or by place (communes with the most events first, with their count), « En établissement » badge (the RPPS address names a clinic or hospital: often sessions or an operating theatre rather than a practice, and the switchboard may not know the practitioner, so call their main practice), blocked days, alerts, « Mettre à jour » button (checks first: a task already running, an archived extraction not yet in the history, a failed rebuild, a new ANS publication on data.gouv.fr; launches only what is needed, otherwise says why), XLSX export; meanings in [What a history event means](#what-a-history-event-means) |
| **Oppositions** | Practitioners, structures or SIRETs that refused any contact |

**The local base is the only source** of prospects, conversations, clients and orders (`data/app.sqlite`). The XLSX tracking sheet is an export; edits made in it are not read back.

**Nothing is sent from the interface.** Messages are copied by hand into LinkedIn or a mail client; files are downloaded and sent by the operator. No tracking pixels or tracked links.

A typical sale: Prospects → messages → (reply « extrait ») → extract → conversation, entered in Conversations → Clients → Configurateur → order → quote → payment by Stripe link → mark paid → produce and deliver.

## Command line

The CLI calls the same functions as the API and remains available for every output.

| What | Command | Output |
|---|---|---|
| Moves around a lab | `uv run prospection historique-export --commune 61006 --rayon 40` (also `--france`, `--du`, `--version interne`, `--colonnes-detail a,b`) | `data/out/historique/`: XLSX (sheets À faire, Détail, Guide, Lisez-moi; Guide and Lisez-moi give the measured accuracy of each reliability level, `categories.JUSTESSE_MESUREE`) |
| Presentation for a lab | `uv run prospection presentation --commune 92050 --rayon 40` | `data/out/presentation/<date>-<commune>-<km>km/`: a first message with counts and commune names only (asks to reply « exemple »), a one-page PDF sheet (contents, sources, measured accuracy, limits, launch price), the client export of the zone, the message sent with them (three questions) and a `LISEZMOI.html` for the author. Nothing is sent; the example holds names and phones: lawyer first |
| File for a zone | `uv run prospection fichier --depts 21` or `--rayon 21000:40` | `data/out/fichiers/<commande or zone>/<extract date>/`: CSV + XLSX (sheets Lisez-moi, Cabinets, Remplissage) |
| Extract previews (checking, never sent) | `uv run prospection apercu-extraits [--prospect ID] [--sans-reseau]` | `data/out/apercu-extrait/prospect-<id>-<zone>/<date>/`: `APERCU-extrait-gratuit-….xlsx` + CSV, same content as the extract to send, marked « NE PAS ENVOYER »; prospects who refused contact are skipped |
| Free 20-line extract | `uv run prospection gratuit --dept 21` (or `--rayon`) | `data/out/gratuit/<zone>/<date>/`: extract (18 columns, `vente.EXTRAIT_COLONNES`; rows picked to show the product, fill-rate table computed on the **whole zone**), letter C1 "nouvel installé", empty follow-up sheet |
| Content C1–C3 | `uv run prospection contenus` | `data/out/contenus/<date>/`: 3 letters (PDF + DOCX), follow-up sheet, kit |
| Quote | `uv run prospection devis-fichier <client.toml> --numero D2026-001 --depts 21 [--abonnement]` | `<client dir>/devis/` |
| Conversation tracking sheet (export) | `uv run prospection suivi-conversations` (`--vierge` for an empty 30-row sheet) | `data/out/conversations/suivi-conversations-<date>.xlsx` |
| LinkedIn messages | `uv run prospection messages-linkedin data/linkedin/prospects.csv [--rayon 40]` (model in `templates/prospects-linkedin.example.csv`; `zone` = départements or `CP:km`) | `data/out/linkedin/<date>/`: CSV + Markdown (invitation ≤ 300 characters; message after acceptance = figures of the prospect's zone, no personal data, then "répondez « extrait »"; one follow-up) |
| E-mail follow-ups | `uv run prospection relances-courriel` (reads the base; `--suivi file.xlsx` to read a sheet) | `data/out/relances/<date>/`: one `.eml` draft per e-mail + CSV/Markdown summary |
| Phone follow-ups | `uv run prospection relances-telephone` | `data/out/relances/<date>/relances-telephone.md` + CSV: opening line, answers, voicemail, what to record |
| SMS follow-ups (after a conversation only, mobiles only) | `uv run prospection relances-sms` | `data/out/relances/<date>/relances-sms.md` + CSV (length, encoding, segments) |
| Offer sheet (1 page) | `uv run prospection fiche-offre` | `data/out/fiche-offre.pdf` |
| Sites still without a phone (manual check) | `uv run prospection a-completer --national \| --depts 21 [--centres]` | `data/out/a-completer/<date>/a-completer-<zone>.xlsx` (+ CSV) |
| Phase A measurement | `uv run prospection mesure --depts 21,23,69` | `plans/phaseA-mesures.md` (counts only) + `data/out/mesure/<date>/` (samples to check by hand) |
| Movement accuracy (plan v2, C1) | `uv run prospection evaluer-mouvements [--preparer] [--departs] [--neufs] [--figer NAME] [--bilan]` | `plans/mesure-mouvements.md` (counts only: correct rows, confusion matrix, errors stated as reliable). `--preparer` writes the pairs to check by hand in `data/eval/reference-mouvements.xlsx` with its HTML guide, never over an existing file; `--figer` freezes the current classification in `data/eval/predictions/`, so later verdicts can also judge the older code (`depart` = before plan v2, `v2` = after it); `--departs` writes a second set, every departure and reprise not in the first one, to `data/eval/reference-departs-reprises.xlsx` with its HTML guide (what the file says, Sirene, Ameli, company link; hypothesis from Sirene only); `--neufs` writes a third set, `data/eval/reference-cas-neufs.xlsx`, of pairs never seen by the first two (every move and departure, one pair per sub-type × reliability × Sirene opinion elsewhere), in random order and without hypotheses, to judge the rules drawn from the first verdicts; verdicts of all sets are counted together; `--bilan` also writes `plans/bilan-classement-v2.md` (C6: classes and reliability before / after on the same extractions, reachable rows, what stays ambiguous) |
| Ameli as a second opinion (plan v2, C3) | `uv run prospection mesure-ameli [--arrivees]` | `plans/mesure-ameli.md` (counts only: which source has a new address first, how addresses are written, opinions given to movements). Ameli is fed by the RPPS (CNAM's own description), so it never « confirms »: `ameli` column (both versions since 15/12/2026, to test the format before the lawyer) says « à cette adresse dans Ameli dès le … , avant le registre » (lowest priority: the change may be old), « aussi dans Ameli », « encore à cette adresse » (departure → « à vérifier ») « ancienne adresse » (move → « à vérifier » after more than 2 files) or « Ameli le montre aussi au … » (move or installation whose practitioner is at the new address and at another one in the latest Ameli file: maybe a second site or an address correction, « à vérifier »; author's decision, 16/12/2026). `--arrivees` writes the hidden arrivals Ameli shows to `data/eval/arrivees-ameli.xlsx` with its HTML guide, to check by hand (decision D4). After the review, an arrival Ameli shows at the same address is shown as « Arrivée vue aussi dans Ameli » (Équipe qui s'agrandit, « à vérifier »); the others stay hidden |
| BAN for movements (plan v2, C5) | `uv run prospection ban` | `data/cache/ban/geocodage.json`: geocodes, through the IGN service `data.geopf.fr/geocodage`, only the addresses movements need (moves whose postal code or street type changed, rows without a commune); **only addresses are sent**. Movements read this cache only. Same BAN address point for both addresses → correction (`regle_classement` = `meme_adresse_ban`); unknown commune taken from the BAN point; `distance_adresses_m` in metres, information only. The worker runs it after every history rebuild (task `ban`, a follow-up of `historique`) |
| Sirene for movements (after plan v2) | `uv run prospection sirene` | `data/cache/sirene-mouvements/`: the Sirene establishment of each movement's practice, through the API Recherche d'entreprises (**SIRET only sent**; RPPS SIRET, else the one recovered by the free correction). Movements read this cache only; the worker runs it after every history rebuild (task `sirene`). Sirene (Insee) does not copy the RPPS: an establishment created within the year before the registry at the same address confirms an installation, reprise, second site or move, a closed one confirms a departure, and « probable » becomes « sûr » (author's decision, 15/12/2026); a departure read from the RPPS alone is at most « probable », « sûr » only when Sirene shows it closed (16/12/2026); a doubtful move (same street other number, other street type) whose active establishment has been at the new address for more than 2 years becomes an address correction (administratif), less than 18 months a « probable » move (`regle_classement` `sirene_adresse_ancienne` / `sirene_adresse_recente`); a departure still active becomes « à vérifier ». Columns `sirene` (end of « Détail ») and `siret` (on request) |
| Classification measurements (plan K0) | `uv run prospection mesure-classification` | `plans/mesure-classification.md` (counts only: address matching, events per lab and per month, practitioner arrivals, Ameli week to week) + `data/out/mesure/classification/<date>/` (samples to check by hand) |
| Dental labs (Recrutement page) | `uv run prospection labos import --departements 21` or `--tout-france`; `uv run prospection labos stats [--departements 21]` | rows in `data/app.sqlite` (tables `labo*`); answers cached for the day in `data/cache/recherche-entreprises-labos/<date>/` |
| Import prospects | `uv run prospection import` (`--suivi X.xlsx`: one-off import of a sheet) | rows in `data/app.sqlite` |

Options of `fichier`:
- `--periode 2026-11-20:2026-12-31` keeps practices that **appeared in our archive** between two dates.
- `--commande ID` names the output folder and prints the ID on the cover sheet.
- `--opposition file.csv` adds a client-specific opposition list to the common one.
- `--sans-reseau` uses the caches only, with no API or DNS calls.
- `--sans-siret` skips the SIRET lookup.

The command logs the number of distinct sites and the matching price tier (§3.8, hypothesis).

The client TOML for `devis-fichier` has a `[client]` (or `[labo]`) section with `nom`, `adresse`, `code_postal`, `commune` and optionally `siret` (see `templates/labo.example.toml`).

The same commands run in the container: `docker compose run --rm worker fichier --depts 21`. The image holds no data: `./data` is mounted on `/data`, and `./plans` on `/app/plans` for `mesure`. Add `--build-arg WITH_LIBREOFFICE=1` to `docker compose build` for the DOCX letters. Copy `.env.example` to `.env` to set the interval, the user ID or `CORS_ORIGINS`.

**Other documents.** Interview guide for the 30 conversations: `docs/script-conversations.md`. Payment links, one per amount: `docs/liens-paiement-stripe.md` and `scripts/stripe-liens.sh` (test mode by default). Questions for the lawyer before the first sale: `docs/questions-avocat.md`. The Tally form (`docs/formulaire-commande-tally.md`) is kept as a fallback; the configurator replaces it.

## Local API

FastAPI under `/v1`; the contract is `api/openapi.json` (re-export it with `uv run prospection openapi` after any API change: a test compares it with the code).

- **Errors** use `application/problem+json`. CORS allows `CORS_ORIGINS` only (default `http://localhost:3000,http://127.0.0.1:3000`). Local use only before the GO.
- **Long jobs** (the 20-line extract: up to 5 minutes the first time because of SIRET lookups; file production) are worker tasks: `POST /v1/taches`, then `GET /v1/taches/{id}` for the status; produced files are downloaded from `GET /v1/sorties/<path>` (only under `data/out/`).
- **State and reference lists:** `GET /v1/etat` (last extraction, archive start, worker heartbeat, tasks, alerts: blocked days, last archived RPPS extraction 5 days old or more, last archive failed with its cause), `GET /v1/referentiels` (conversation fields and allowed values, targets, columns, prices) used by the interface.
- **Prospects:** `GET/POST /v1/prospects`, `GET/PATCH/DELETE /v1/prospects/{id}`; `POST /v1/prospects/{id}/messages` returns the LinkedIn invitation, the message after acceptance (zone summary) and the follow-up, to copy by hand; `POST /v1/prospects/{id}/extrait` queues the 20-line extract of the prospect's zone, **only when the prospect replied « extrait »**; with `?apercu=true`, the same content as a preview for checking (separate folder, `APERCU-` prefix, « NE PAS ENVOYER » warning). A prospect marked `opposition` gets neither, and the refusal is copied to their conversations; `DELETE` answers 409 for them, so a re-import cannot make them contactable again.
- **Conversations:** `GET/POST /v1/conversations`, `PATCH /v1/conversations/{id}` (fields of the notes sheet, allowed values checked), `GET /v1/conversations/export` (XLSX), `GET /v1/synthese`: the summary figures and the decision (GO ≥ 3 pre-sales, i.e. quote signed or paid; AJUSTER 1–2; STOP 0 after 30 conversations).
- **Clients and orders:** `GET/POST/PATCH /v1/clients`; `POST /v1/commandes` (client + segment spec; price from the preview, or imposed for a national licence; numbers `C<year>-NNN`), `PATCH` (status `brouillon → devis_envoye → payee → livree`, or `annulee`), `POST /v1/commandes/{id}/devis` (PDF `D<year>-NNN`), `POST /v1/commandes/{id}/produire` (worker task; paid orders only, or `essai=true` for a check file that is not logged). Each production is logged in `livraison` (extraction date, file, sha256, delivered structures).
- **Opt-outs:** `GET/POST /v1/oppositions`, `DELETE` to correct a typo only. They apply to every preview and every file, on top of `data/opposition.csv`.
- **Segment spec** (`segment.py`, dossier §3.6): zone (`departements`, `region`, `rayon`, `national` = licence), optional period « apparus entre », filters (structure types, minimum size, status, with phone / e-mail / SIRET, excluded specialties), columns (`standard`, `essentielles` or a list), format, mode (ponctuel, abonnement, alerte + frequency). Its version is written in every delivered file. `POST /v1/segments/valider` normalises a spec.
- **Preview:** `POST /v1/apercu` returns distinct sites, fill rate by source, price (one tier on the total of sites; national = licence on quote) and rows removed by opt-out or filters, on the current extraction, without network calls. The contact correction is done once over the whole perimeter and reused until its inputs change (new extraction, Ameli or FINESS update, manual contacts, caches): ≈ 20 s for the first preview, then ≈ 0.1 s.
- **History** (`historique.py`, written by the worker after each archive): each RPPS extraction becomes a per-day snapshot in `data/historique/snapshots/` (all perimeter columns, plus `sans-structure.parquet`: practitioners with an activity line without a structure, liberal or empty, and `activites.parquet`: every dentist activity line, used to say in a `disparu` event's `detail` what its practitioners became; snapshots in an older format are rebuilt from the raw archive) after the safety checks (an empty file or a drop of more than 10 % of structures blocks the day, which then does not count as an absence; `historique.debloquer(jour)` after a manual check). The tables `structure`, `praticien_structure`, `evenement`, `ids_vus`, `snapshot` are then rebuilt from all accepted days and published by swapping `data/historique/COURANT` (3 versions kept). Events: `apparu` (a new practice only, dossier v4.11), `rattachee`, `administratif`, `succession`, `praticien_nouveau`, `demenage`, `contact_modifie`, `detachee`, `disparu` (absent from 3 consecutive extractions, with no successor and no detachment in progress), `reapparu`. A structure is `détachée` (dossier v4.10) when it left the RPPS but one of its decision-makers has, at every extraction since, more activity lines without a structure (liberal or empty) than at its last presence: the ANS removed the structure, the practice probably still operates. Status from the first absence, event after 3 extractions; if the decision-maker is later attached to a new structure it is a `succession` whatever the delay, and it becomes `disparu` only when the line without a structure ends with no attachment. A `succession` links a structure that takes over another one (`id_precedent`) when the ANS gives a practice a new identifier, splits a group into one structure per practitioner, or attaches a practitioner to a colleague's structure at the same address: they share a practitioner who is a decision-maker on either side (any practitioner if the old one has none), and the taking-over structure is new within 3 extractions or already exists at the same address. It replaces `apparu` + `disparu`; the old structure gets the status `remplacée`, and a `demenage` is added when the street number or postal code changes. `GET /v1/historique` (days, blocked days, alerts: blocked days, no new archived extraction for 5 days, computed on every read; the ANS does not publish every day, gaps of up to 3 days observed; `echec_publication` when the rebuilds failed since the last success: the page then shows an older version, with a red alert); `POST /v1/historique/mise-a-jour` runs the same checks as the button and returns `action` (`suivre`, `historique`, `archive`, `aucune`), `raison`, `avertissement` and the `tache_id` to follow; and `GET /v1/evenements` (filters by type, dates, départements; `tri=date`, the default, most recent first, or `tri=lieu`: communes with the most events first, then the most recent; place = commune INSEE code, else postal code; `nb_evenements_lieu` counts the events of the place under the same filters, before the limit; `etablissement`: the health establishment named by the address complement, or by an address that starts with it (« rue de l'Hôpital » and « clinique dentaire » do not count), a signal computed on read, not a rule); `GET /v1/evenements/export` returns the rows of the « Mouvements » view, without limit, as an XLSX workbook (see « The « Mouvements » view and the XLSX export »).
- **Business base:** `data/app.sqlite` (prospects, conversations, clients, orders, deliveries, subscriptions, opt-outs, tasks). Schema changes go through numbered migrations in `store.py`. `import` is idempotent: it updates rows and never erases a filled value with an empty cell; contacts not found yet (`[Prénom]`) are imported with an empty first name. The old sheet `data/conversations/suivi-conversations.xlsx` was imported once on 22/11/2026; it is read again only with `import --suivi`, and a field filled there then replaces the base value.
- **Labs (Recrutement):** `GET /v1/labos` (filters, reference point, radius, zone active, sort, page; list + total + facets + `exclus_opposition` + `zone_active` + source), `GET /v1/labos/export` (same parameters: every filtered lab, all pages, in the sort order, as an XLSX workbook with a cover sheet; opposed companies never included), `GET /v1/labos/etat-import`, `GET /v1/labos/{siren}` (fiche), `POST /v1/labos/{siren}/recruter` and `POST /v1/labos/recruter-lot`, `GET/POST /v1/labos/{siren}/signaux`, `DELETE /v1/labos/signaux/{id}`; `POST /v1/labos/import` queues a France-wide import as the worker task `labos_import` (202; an import already queued or running is returned, never doubled). Details in [The Recrutement page](#the-recrutement-page-dental-labs).
- **Deferred** (decided 22/11/2026): Stripe test mode (a ready-made payment link is enough for a pre-sale), scheduled subscriptions and alerts (by hand until there is a subscriber; L5), signed download links, follow-up drafts in the API (the CLI produces them from the base).

## The Recrutement page (dental labs)

The page lists the dental prosthesis labs to contact around a practice (`plans/brief-recrutement-labos.md`, dossier v4.12). It reads a local copy of the Sirene base; the search, the facets and the score are computed by the API on that copy, with no network call.

**Import.** `uv run prospection labos import --departements 21` (or `--tout-france`, or the worker task `labos_import`, or the « Mettre à jour » button of the page) queries the [API Recherche d'entreprises](https://recherche-entreprises.api.gouv.fr/docs/) and keeps the union, by SIREN, of two queries:

- **IDCC 0993** (collective agreement of dental prosthesis labs): the lab is **certain**;
- **NAF 32.50A**: **probable** when the name says dental (`DENTAIRE`, `DENTAL`, `CERAM`, `SMILE`…), or says « prothèse » / « labo » with no other trade; otherwise **à revoir** (orthopaedics, podiatry, optics, hearing aids share the code). A company that is neither certain nor dental by name and is an ETI/GE or has 5 open establishments or more is flagged as a **group** and hidden by default.

Only companies with an **open** establishment in the queried département are kept (the API's département filter also matches closed ones). Missing establishments of a kept company are fetched by a name query. Requests are limited to 7 per second, `Retry-After` is respected, and answers are cached for the day. A re-import is idempotent: changes (headcount band, legal form, open establishments, opposition) go to `labo_changement`, a snapshot of the tracked fields to `labo_historique`, and a lab missing from the new import is marked absent. Measured on 29/11/2026 in Côte-d'Or: 66 companies in NAF 32.50A, 17 in IDCC 0993; 55 kept (17 certain, 6 probable, 28 à revoir, 4 groups), 5 opposed.

**Reference point and radius.** A RPPS structure (`ref_structure`, from the « Labos à proximité » button of the history), a postal code, a commune, or coordinates; radius 1 to 100 km, default 40. There is **no address geocoding**: a structure is placed at its commune centroid, a lab establishment at its Sirene coordinates, else its commune or postal-code centroid (`geocode_niveau`). The distance is the haversine distance to the **nearest open establishment** of the lab; a lab with several establishments counts once. Page links use the API parameter names (`/recrutement?ref_structure=…&rayon_km=40`); the brief's form `/recrutement?evenement=<id_structure>&rayon=40` is accepted too (an event has no id of its own: its point is its RPPS structure).

**Filters and facets.** Univers, groups, headcount band (presets solo / 3–9 / 10–49 / ≥ 50), age, start of an establishment, network (independent or multi-site), holding, legal form, sole trader, cooperative or GIE, ESS, published accounts, turnover and net result, training body, Qualiopi, département, région, postal code, commune, manual signals, recruitment status, headcount trend, zone active. Each facet count applies every other filter but its own, so it equals the number of results you get by ticking it (tested). Presets: « Cœur de cible » (3–9 employees, company, independent), « Labo récent », « Réseau ou groupe », « Solo ou très petit », « Coopérative ou groupement ». The filters live in the URL, so a link can be shared.

**Score.** Points per criterion, weights in `src/prospection/labos_score.toml` (**hypotheses**, to calibrate with the conversations): certain lab, 3–9 employees, company, independent, created less than 5 years ago, zone active (1 point per event, capped at 4), active prospecting signal entered by hand (free trial offer, sales recruitment; capped), positive net result. The fiche and the tooltip show each criterion and its points.

**Zone active.** For each lab, the number of Installation, Reprise d'un cabinet and Nouveau lieu events ([events for a dental lab](#events-for-a-dental-lab); before 01/12/2026: the technical types `apparu`, `demenage`, `succession`, but most successions are paperwork) of the published RPPS history within the radius of one of its establishments, over the last `periode_jours` (default 365). Practices are placed at their commune centroid; events are grouped in a 0.5° grid before the haversine check. The fiche shows counts by type and commune names only. The history starts at its first archived extraction (19/11/2026): before that nothing is known, and the page says so when the period starts earlier. With a short history, almost every lab of a département gets the same count, so the criterion does not separate them yet.

**Headcount trend.** The headcount band of the last two imports: hausse, baisse, stable, or inconnue after a single import (`NN`, non-employer, counts as 0 employees). Sirene updates the band once a year.

**Recruiting.** « Recruter » in the fiche, or a selection and « Ajouter à Prospects », creates a prospect with segment `labo`, the lab name, the nearest establishment (SIRET, postal code, commune), its distance, the reference structure, the motive and the date. There is **no contact name**: the person to contact is found by hand. One prospect per SIREN: a lab already linked (by SIREN, or by a hand-entered SIRET starting with it) is returned untouched. Nothing is sent. The recruitment status (never contacted, in Prospects, conversation, refused contact) is shown in the list and can be filtered.

**Manual signals.** Website, visible CAD/CAM, free trial offer, sales recruitment, sale announcement, listed on Protesia, other: entered by hand from the fiche, with a **mandatory source** (URL or description) and a date. They are never harvested from websites.

**Example requests.**

```bash
# labs within 40 km of a practice of the history, best score first
curl 'http://127.0.0.1:8000/v1/labos?ref_structure=R10100000785250&rayon_km=40'
# core target around a postal code, 3–9 employees, independent companies, nearest first
curl 'http://127.0.0.1:8000/v1/labos?ref_code_postal=21000&tranche=02&tranche=03&reseau=independant&entrepreneur_individuel=false&tri=distance'
# labs with at least 3 practice events within 30 km over 6 months
curl 'http://127.0.0.1:8000/v1/labos?rayon_km=30&periode_jours=180&zone_active_min=3&tri=zone_active'
# the same labs as an Excel workbook (all pages; page and taille ignored)
curl -o labos.xlsx 'http://127.0.0.1:8000/v1/labos/export?ref_code_postal=21000&rayon_km=40&tri=distance'
# fiche with distances from a commune (INSEE code)
curl 'http://127.0.0.1:8000/v1/labos/123456789?ref_commune=21231'
# add a lab to the prospects (201 created, 200 already there)
curl -X POST 'http://127.0.0.1:8000/v1/labos/123456789/recruter' -H 'Content-Type: application/json' \
     -d '{"motif": "nouveau cabinet à 12 km", "distance_km": 12.4}'
# record a signal seen by hand
curl -X POST 'http://127.0.0.1:8000/v1/labos/123456789/signaux' -H 'Content-Type: application/json' \
     -d '{"type": "offre_essai", "source": "https://exemple.fr/offre", "constate_le": "2026-11-20"}'
```

**Limits.**
- Sirene says nothing about the lab's activity or clients: the univers « probable » and « à revoir » need a check, and IDCC 0993 is only declared by employers (a lab without employees has none).
- The headcount band is a yearly Insee estimate; finances exist only for companies that publish their accounts.
- Distances are measured from centroids, not addresses: expect a few kilometres of error in rural communes.
- The zone active depends on the RPPS archive running every day (see [Keep the archive running](#setup-without-docker)).
- The API gives only the current state: trends start with the second import.

**Compliance.**
- Companies that **opposed commercial reuse** of their Sirene data (RGPD art. 21 §2) are imported as a flag only: never listed, never in a fiche (404), never recruited; the page shows only how many were excluded.
- **No director names** are stored or shown: `dirigeants` is removed from the stored answer, only the existence of a holding is kept. For a sole trader, the company name shown is the person's name (that is how Sirene names it).
- No scraping: Sirene through its public API, signals entered by hand with their source.
- Nothing is sent automatically; the page and the API run locally only.
- Prospecting labs from Sirene data (B2B, legitimate interest, information at first contact) is a point for the lawyer (`docs/questions-avocat.md`, question 23).

## Events for a dental lab

A lab manager asks one question: « is this dentist choosing, or reviewing, their suppliers? ». More than half of the history events have no reality on the ground (an identifier changed by the ANS, a company created by the same dentist at the same address…), so events are grouped into 6 categories plus « Administratif » (`categories.py`, one source for the history, the API and the client file). Each one comes with a definition, what the lab can do with it, and an invented example (no real name: the file circulates among clients), in the « Guide » sheet, the first sheet of both workbooks. Priorities are a judgement **hypothesis**, not a measurement.

| Category | Priority | Definition | RPPS events grouped | Count (19/11–01/12/2026) |
|---|---|---|---|---|
| Installation | 1 | A dentist opens their own practice at a new address: first installation, or a collaborator or employee setting up on their own | Nouveau cabinet: first installation, collaborator or employee turned holder at **another** address | 13 |
| Reprise d'un cabinet | 2 | A new holder in an existing practice: its collaborator or employee becomes holder or partner at the **same** address (same postal code and street number, read at the end of the `detail`) | Nouveau cabinet: collaborator or employee turned holder at the same address | 11 |
| Nouveau lieu | 2 | An established dentist moves or opens a second place (second practice, clinic sessions) | Déménagement; Nouveau cabinet « nouveau site » | 50 |
| Équipe qui s'agrandit | 3 | One more practitioner in an existing practice | Nouveau praticien | 9 |
| Départ d'un dentiste | 3 | The structure left the RPPS; the `detail` says what its practitioners became | Disparu | 15 |
| Contact mis à jour | 3 | Phone or e-mail changed | Contact modifié | 37 |
| Administratif | — | Paperwork with nothing changed on the ground; hidden by default | Rattachée, Détachée, Succession, Changement administratif, Réapparu, move from an empty address | 169 |

These categories **are** the events of the interface and of the files: the Historique page shows them in an « Événement » column and filter (all but Administratif by default), as a coloured badge, and as one figure card each; a help icon next to each badge and on each card opens a window (read, then close) with the definition, what the lab can do, what to do, the invented example, what the RPPS shows and what to check (the « En établissement » badge and the « Mettre à jour » button have one too) (`par_categorie` in `GET /v1/historique`); the technical type is the « changement RPPS », shown small under the badge, filterable in « Filtres avancés », and the `changement_rpps` column of the history export (whose `evenement` column is the category). In the API the names stay `categorie` and `type`: `GET /v1/evenements` and `/export` take `categorie` (repeatable), each event carries `categorie`, `categorie_libelle`, `priorite`, `que_faire`; `GET /v1/referentiels` → `categories_evenement` lists them with definitions, examples, `ce_que_montre_le_rpps`, `causes_possibles` and `a_verifier`. The « Guide » sheet of the history export gives, per sub-type, what the lab can do, what the register shows, the possible causes and what to check (`categories.guide_mouvements`). In the client file, the first columns `evenement`, `priorite`, `que_faire` give each structure its highest-priority category among the events of the period (default: the 90 days before the extraction, `fichier.RECENT_JOURS`), the most recent one on a tie; without a published history, `statut` `nouveau` gives Installation and `déménagé` Nouveau lieu; otherwise « Établi ». Départ, Contact mis à jour (decision D3, v4.13: the new number is already in `telephone`) and Administratif are never in the file.

**Sub-types (v4.13, plan `plans/plan-classification-prospection.md`, step K1).** The priority of an event is now that of its sub-type (decision D2, scale of the author's proposal: 1 strong, 2 medium, 3 weak; still a judgement **hypothesis**); a category's priority (table above) is the strongest of its sub-types. Reprise d'un cabinet splits into **Reprise** (the structure where the new holder was a collaborator has left the RPPS: disappeared, replaced or detached) and **Passage au statut de titulaire** (it is still registered), both 2; Nouveau lieu into **Deuxième site** (2: the holder's first practice is still registered) and **Déménagement** (3: address change, or the first practice has left the RPPS); Équipe is **Nouveau praticien** (3). Computed on read from the current status of the origin structure, which `historique.construire` now keeps in `id_precedent` of a « Nouveau cabinet » (history versions published before 04/12/2026 have none: Passage au statut de titulaire and Deuxième site by default). The RPPS never says whether the previous holder leaves: **hypothesis**. The « Guide » sheet has one row per sub-type; the history export has a `sous_type` column; `GET /v1/evenements` and `/export` take `sous_type` (repeatable), each event carries `sous_type`, `sous_type_libelle`, and `priorite` is the sub-type's; `categories_evenement[].sous_types` in `GET /v1/referentiels`. On the Historique page, a « Sous-types » filter (Reprise d'un cabinet and Nouveau lieu), the sub-type under the badge, and the help window of the row's sub-type.

**Occupied address, linked events, reliability (v4.13, step K2).** Each history version has two more tables: `adresse_avant` (for each new practice, the other structures at the same address at the previous extraction) and `lien_evenement` (an arrival and a « Disparu » at the same address within `DELAI_DISPARU` extractions; « Détachée » is left out because the holder still practises). Installation splits into **Nouvelle adresse** (1: no other structure at this address in our archive, which starts on 19/11/2026) and **Adresse déjà occupée** (2); an installation linked to a departure becomes a **Reprise** (a colleague from elsewhere takes over); Départ splits into **Avec successeur** and **Sans successeur** (3). Each event carries `id_evenement` (shared by the linked arrival and departure, stable across rebuilds), `id_ancien_cabinet`, `nb_structures_adresse_avant` and `fiabilite`: `sur` (read as is in the RPPS, not verified on site), `probable` (matched through the address or a time window) or `a_verifier` (weak sign or missing information); rule in `categories.fiabilite`. Count on 19/11–03/12/2026: Nouvelle adresse 9, Adresse déjà occupée 9, Reprise 4, Passage au statut de titulaire 9, Avec successeur 2, Sans successeur 20.

**Arrivals in a team (v4.13, step K3, prudent filter).** A practitioner who joins a structure already present at the previous extraction is an `arrivee` event (table `arrivee` in each version: origin, role, mode, health centre, second place). It is a separate category, « Arrivée dans une équipe (à confirmer) » (priority 3, reliability `a_verifier`), **hidden by default** on the Historique page and **out of the client file** until its filter is validated. Filter applied on read (`historique._ARRIVEE_RETENUE`, a **hypothesis**): arrivals of a practitioner registered without a structure the day before (likely an ANS attachment), from another structure at the same address, of unknown origin, or as an employee of a health centre go to Administratif. A decision-maker new to the RPPS stays « Nouveau praticien ». Count on 19/11–03/12/2026: 480 arrivals, 107 kept. Count on 19/11–03/12/2026 before step K2: Installation 18, Reprise 4, Passage au statut de titulaire 9, Deuxième site 10, Déménagement 48, Nouveau praticien 10.

**Client file detail (v4.13, step K4).** After `que_faire`, each structure carries its retained event: `sous_type`, `id_evenement`, `praticien_concerne` (name only, never the RPPS number), `ancien_cabinet` and `telephone_ancien_cabinet` (the delivered phone if the former practice is still in the perimeter, else its RPPS phone at its last presence), `contexte_exercice`, `fiabilite`, `valide_jusqu_au`. An event counts while it is valid (`categories.VALIDITE_JOURS`, a **hypothesis**: 180 days for installation, reprise and passage au statut de titulaire, 120 for a second site or a new practitioner, 90 for a move); with a period, every event of the period counts. A « Changements » sheet gives one row per valid event of the zone, by priority then date, with the structure's contacts; « Cabinets » stays the full perimeter. The segment spec is now **v2** (filters `evenements`, `sous_types`, `seulement_changements`; a v1 spec is upgraded on read); the configurator has a « Seulement les cabinets avec un changement » box. The free extract shows priorities 1–2 first; the Recrutement active zone counts a reprise linked to a departure once (`id_evenement`).

### The « Mouvements » view and the XLSX export (`plans/plan-export-historique-labo.md`, 14/12/2026)

The Historique page has two views: **« Mouvements »** (default), readable by a lab, and **« Événements RPPS »**, the raw events, to check a case. The export contains the rows of « Mouvements » (`mouvements.py`; `historique.evenements()` is unchanged). Everything is computed on read:

- **Zone**: the lab's commune (postal code, then commune) and a radius; Argentan and 40 km on the first visit, then the last zone used in this browser; « France entière » removes it. Distances are straight lines between commune centres. A row is kept if the old **or** the new address is in the zone; `distance_km` and `dans_zone` are about the current address. When both commune and postal code are unknown, the row is kept with « inconnue ».
- **Commune** left empty by the RPPS: the postal code has a single commune, else the same address, then the same street, elsewhere in the RPPS, else the same address in the Ameli directory (`mouvements.COMMUNE_AMELI = False` turns this last step off; its reuse is a question for the lawyer). Several possible communes: none is chosen, and the distance is measured to the centre of the postal code (« ≈ »). `commune_source` says which rule applied. Measured on 13/12/2026 over 446 useful events: 161 empty, 17 left.
- **Names and phones**: « Dr Prénom NOM » and the practice's name replace RPPS numbers and structure identifiers, also inside `detail`; `telephone` is in national format: the RPPS number, else (plan v2, C4, 15/12/2026) the number of the free correction (Ameli directory, same site, manual check; `telephones.py`, computed without network and kept in `data/cache/telephones-mouvements/` until its inputs change; `mouvements.TELEPHONES_COMPLETES`); `telephone_source` says where it comes from (« RPPS » or the source and its date) and « Lisez-moi » counts the completed numbers; `telephone_info` says why it is missing; `ancien_cabinet`, `telephone_ancien_cabinet` (its last RPPS number, else the completed number when the old practice is still in the perimeter, never for a move on the spot) and `telephone_ancien_cabinet_source`.
- **One practitioner, one move, one row**: RPPS events describing the same move are merged (same practitioner, within 3 extractions). A practice with two holders that moves gives two rows; a structure without a holder (health centre) gives one. A practice is only declared gone after 3 extractions: the existing row is then completed (`complete_le`) and keeps its `id_mouvement`. The per-category cards of the page still count RPPS events, not moves.
- **Departures** are classified by the holder's destination: new address = **Déménagement** (or **Hors zone** beyond the radius); an address where they already practised = **Ferme ce cabinet, exerce ailleurs**; employee, no more activity or unknown place = **Sans successeur**, and `detail` says which. A move from outside into the zone is flagged as a new prospect.
- **Addresses** (plan `plans/plan-amelioration-classement-v2.md`, C2, 15/12/2026): `adresses.comparer` splits both addresses of a move (number, suffix, street type, street name) and returns a decision and a rule (`adresses.REGLES`), written in the `regle_classement` column (end of the « Détail » sheet, API). **Correction**, hence administrative: same address up to spelling or building, « 4 B » → « 4 BIS », number added, suffix added (« 11 » → « 11 bis »), locality name completed. **To check** (stays in « À faire », with a sentence in `detail`): same street and another number **whatever the gap**, different street type (one commune can have both a 14 rue and a 14 place with the same name), same address with another postal code. Otherwise, a move. Rules tuned on 20 hand-checked pairs: few cases. Corrections are applied when any event is read (`historique._corrections`), so they also hold for the client file and the Recrutement active zone. A holder whose practice closes and who was already salaried elsewhere « ferme son cabinet ; reste salarié à … » (no longer « devient salarié »).
- **Administratif** is left out unless asked for (checkbox, `administratif=true`), in the export too; « Lisez-moi » says so.
- **Opt-outs** (common list and database, by RPPS number, structure or SIRET; old and new practice): rows are flagged on the page and in the internal version, **removed** from the client version. An opt-out by SIRET cannot be matched when the RPPS gives no SIRET: « Lisez-moi » of the internal version counts them.

**Action**: each row carries a sentence (`categories.ACTIONS`) with the name, address and number, in two branches when the practice may be a client of the lab (« Si c'est votre client… Sinon… »).

**The workbook** (`export_mouvements.py`; « Export XLSX » button, `GET /v1/evenements/export` or `historique-export`):

- **À faire**: the short view. Departures first, then new places, installations and takeovers, team and arrivals; without contact changes or administrative rows. « votre client ? », « contacté le » and « résultat » are for the lab to fill in.
- **Détail**: every row and column, to check. **Guide**: one row per sub-type, then the three reliability values. **Lisez-moi**: zone, period, filters, number of rows, source, reminder about prospecting, delivered columns.

Settings (`ConfigExport`, the same everywhere): period (everything by default), « À faire » and « Guide » sheets, columns of each sheet. The page keeps the last settings in the browser. Two versions: **client** (default), without opted-out people, usual columns by default; **interne**, every row, every column by default, not to be passed on. Since 15/12/2026 (author's decision, to test the format before the lawyer) **every column can be chosen in both versions**, the RPPS number and `opposition` included (never by default in the client version); an unknown column is refused (422). `fiabilite` is always delivered, and so is `id_mouvement`, in a hidden column: each export is a new file with empty follow-up columns, and this identifier finds a row again from one file to the next.

API: `GET /v1/mouvements` and `GET /v1/evenements/export` take the same filters: those of `/v1/evenements` plus `code_commune` (INSEE code), `rayon_km`, `administratif`; `tri` also accepts `depart` (departures first); the export also takes `version`, `a_faire`, `guide`, `colonnes_a_faire`, `colonnes_detail` (listed in `GET /v1/referentiels` → `export_mouvements`).

## What a history event means

The RPPS never says *why* something changed: an event records what changed between two extractions, and its real cause has to be checked. This table documents the technical types (« changement RPPS », Filtres avancés); the « Guide » sheet of the XLSX export describes the events for a lab instead (see above).

| Event (export label) | What the RPPS shows | Possible causes | What to check |
|---|---|---|---|
| `apparu` (Nouveau cabinet) | A structure never seen in the archive (the first archived extraction is the stock) where a decision-maker becomes a liberal decision-maker at an address where they were not one (v4.11). `detail`: first installation, collaborator or salaried dentist becoming decision-maker, new site of a decision-maker already elsewhere | Practice or health centre opening; young dentist settling; collaborator becoming owner; second site; move while the old site stays open; takeover by a dentist who did not work there (the old structure is then `disparu`) | The RPPS has no opening date: the date is our first extraction containing it. The RPPS registers a company 2 weeks to several months after its Insee creation (measured 26/11/2026). Annuaire des entreprises: SIREN date (for a practice in the practitioner's own name, it is their first installation, not the practice's) |
| `rattachee` (Rattachée) | A structure never seen in the archive whose decision-maker (`rpps`) was registered as liberal **without a structure** at the previous extraction; that line is gone | The ANS attaches a practitioner who was already working to a structure: an old structure (often a company created years ago) or a structure record created for an existing practice. The reverse of `detachee`. About 3,890 liberal dentists have no structure | Not a new practice: delivered with `statut` = existant and `apparu_le` = stock |
| `administratif` (Changement administratif) | A structure never seen in the archive whose decision-maker was already the decision-maker of another structure at the same address (`id_precedent`), which may stay registered | Individual practice turned into a company (SELARL, SELAS), new company for the same practice, new RPPS identifier. Nothing changes on site | Not a new practice: `statut` = existant, `apparu_le` of `id_precedent`. Becomes a `succession` if the old structure later disappears |
| `praticien_nouveau` (Nouveau praticien) | A decision-maker whose RPPS number was in no RPPS line before (v4.11: not salaried, not without a structure, not outside the perimeter) | First RPPS registration (young graduate settling directly), arrival from abroad, return after being struck off. A salaried dentist or collaborator who becomes a decision-maker is not « new »: see `apparu` | Strong but rare signal (5 between 19 and 25/11/2026). The archive starts at its first extraction: a practitioner registered before is never « new » |
| `demenage` (Déménagement) | Street number, street or postal code changed; or the structure taking over (`succession`) is at another address (`detail`: previous address) | Real move; address corrected or completed by the practitioner or the Ordre; group reorganised on another site | Compare with `detail`: a rewritten street name alone is not a move |
| `contact_modifie` (Contact modifié) | The RPPS phone or e-mail of the structure changed (added, removed or new value) | New number or line; secretariat or booking platform; error corrected; number withdrawn | Says nothing about the practice's activity |
| `succession` (Succession) | The structure takes over `id_precedent`, removed shortly before; they share a practitioner | Mostly administrative, nothing changes on site: new RPPS identifier, individual practice turned into a company, group split into one structure per practitioner, practitioner attached to a colleague's structure at the same address, merger. A sale to a dentist who did not work there is **not** a succession (no shared practitioner) | `detail`: same address, other address or merger. The old structure becomes `remplacée`; the new one keeps its appearance date |
| `detachee` (Détachée) | Absent from 3 consecutive extractions, but a decision-maker (`rpps`) is still registered as liberal with an activity without a structure, which appeared in its place | The ANS removed the structure while the practitioner still works: administrative update in progress (change of company, transfer, old company struck off). Real cases: SELARL MAUD COTRET, SELARL DOCTEUR AMELIE REIBEL DOMERGUE, still on annuaire santé Ameli | Ameli or annuaire.sante.fr (RPPS number). Becomes a `succession` if the practitioner is later attached to a new structure, a `disparu` if the activity without a structure ends without one. Delivered with its last-known address |
| `disparu` (Disparu) | Absent from 3 consecutive extractions, with no structure taking over and no decision-maker left without a structure (or at the end of a detachment) | Closure; retirement; death; cessation or suspension; move abroad; switch to salaried work (health centre, hospital); practice sold to a dentist who did not work there (the buyer appears as `apparu`, often at the same address); merger into a structure with no shared practitioner; ANS delay or error | The RPPS does not say which, but `detail` says what its decision-makers became at that extraction: « toujours libéral » elsewhere (one of their sites closed, or a move), « désormais salarié seulement » (switch to salaried work), « plus aucune activité » (retirement, death, striking off, departure). An `apparu` at the same address at the same time suggests a takeover. Ameli may keep the old address for a while. Not delivered in files |
| `reapparu` (Réapparu) | Present again after being declared disappeared (`detail`: number of extractions absent) | Temporary removal or ANS publication error; correction after a report; return after a break (leave, illness, suspension) | A return is never counted as a new practice, so a recent `disparu` can still be undone |

## Backup and restore

Only `data/` is backed up (the code is in Git). `deploy/sauvegarde-simple.sh` packs `data/` into one archive `dentiste-data-AAAA-MM-JJ.tar.gz` and sends it to **Google Drive** through **rclone** (remote `gdrive`, folder `sauvegardes/dentiste-simple/`); rclone checks the MD5 sum after the upload. One file means few Drive requests, so Google's per-minute quota is not a problem. The archive leaves out `data/cache/` (rebuilt on demand) and the live `app.sqlite*` files: the base is copied with SQLite's backup API (consistent while the API and the worker write) and stored as `data/app.sqlite` in the archive. The last 2 archives are kept on Drive (each one holds all of `data/`) (`GARDER_DRIVE`) and the last one in `~/sauvegardes/dentiste-simple/` (`GARDER_LOCAL`). The archive is **not encrypted**: it holds practitioner, prospect and client data, so the Google account must stay private.

```bash
sudo apt install rclone
rclone config                       # new remote « gdrive », type drive, scope drive.file (rclone only sees its own files)
deploy/sauvegarde-simple.sh         # one backup now
deploy/sauvegarde-simple.sh liste   # archives on Drive
cp deploy/prospection-sauvegarde.* ~/.config/systemd/user/ && systemctl --user daemon-reload
systemctl --user enable --now prospection-sauvegarde.timer      # every day at 22:30, catches up if the machine was off
journalctl --user -u prospection-sauvegarde -n 50
```

Restore on another machine: `git clone`, then in the project folder download the archive (Drive web page, or `rclone copy gdrive:sauvegardes/dentiste-simple/dentiste-data-AAAA-MM-JJ.tar.gz .`), `tar -xzf dentiste-data-AAAA-MM-JJ.tar.gz` (recreates `data/`, base included), `uv sync`, `docker compose up -d --build`.

Until 10/12/2026 the backup used restic (`deploy/sauvegarde.sh`, `deploy/restaurer.sh`, repositories `~/sauvegardes/dentiste-restic` and `gdrive:sauvegardes/dentiste-restic`, password `~/.config/prospection/restic-password`); the scripts are kept to read those repositories.

## Checks

```bash
uv run pytest                               # backend tests
cd frontend && corepack pnpm typecheck      # interface types
cd frontend && corepack pnpm test:e2e       # Playwright journeys
```

The Playwright journeys (prospect → messages → client → configurator → order → quote → paid → production → delivery; Recrutement: radius, preset, fiche, zone active, bulk and single recruiting, signal, link back from Prospects, opposed lab never shown) run against their own API on port 8001 and a fresh database in `frontend/.e2e-data`; the real `data/app.sqlite` is never touched. They use the installed Google Chrome (`PW_CHANNEL` to change). The Recrutement journey imports fake labs (`frontend/e2e/labos_essai.py`, no network) and reads the real history through a link. The interface holds no business rule: after an API change, run `uv run prospection openapi` then `corepack pnpm types` in `frontend/`.

## The file

**Unit.** One row = one RPPS structure: cabinet individuel, cabinet de groupe, société d'exercice or centre de santé. Hospitals, universities and other sectors are out of the perimeter. `groupe_id` groups the structures of one **physical site**: same SIRET, or same normalised address with a street number. Prices and counts use **distinct sites**.

**Contacts.** They are supplied when they exist, each with its source, and are never guessed. An empty cell means no value was found in the official sources. Values are chosen in this order:

1. the structure's own RPPS value;
2. a value **propagated** from another structure of the same site, only when the two structures share a practitioner or a SIRET and the site has a single value;
3. FINESS (health centres): the ANS's daily **FINESS – Structures** JSON (archived weekly, open establishments only), or the geolocated extract when it is not archived;
4. the API Recherche d'entreprises (SIRET only);
5. the CNAM's **Annuaire santé Ameli** (phone only; open data, Licence Ouverte 2.0, weekly);
6. a **manual check** recorded in `data/contacts-manuels.csv` (confidence B, see below).

Phones are normalised to E.164. Invalid phones, malformed e-mails, MSSanté addresses and domains without an MX record are not delivered. The `*_rpps` columns keep the original RPPS values untouched.

**Centre operator.** For health centres, `gestionnaire` and `telephone_gestionnaire` give the legal entity that runs the centre (FINESS – Structures) and its **switchboard**. It is not the centre's own line, so it never fills `telephone` and is not counted in phone coverage.

**Manual corrections (`data/contacts-manuels.csv`).** A `;`-separated file kept by hand, created empty (header only) when missing and never overwritten. Each row is a fact someone checked:
- columns: `id_structure` (or `finess` for every structure of a centre), `champ` (`telephone`/`email`), `valeur`, `action` (`ajouter`/`invalider`), `motif`, `source_url`, `reference_autorisation`, `date_verification`, `auteur`, `commentaire`;
- `motif` is one of: `site de l'organisme gestionnaire` (needs `source_url`), `fichier de l'organisme gestionnaire (autorisation écrite)` (needs `reference_autorisation`), `annuaire santé Ameli (rapprochement vérifié à la main)` (an Ameli number rejected by the automatic matching, confirmed by hand), `retour client`, `appel du client`;
- URLs from Google, Pages Jaunes, Doctolib, the Ordre's directory, Facebook or LinkedIn are rejected; so are invalid phones, dates in the future and checks older than 6 months (a hypothesis);
- an added value has confidence B and the lowest priority: an official value always wins, and a disagreement is logged (`manuel_conflits`); `invalider` stops delivering a wrong value without touching the `*_rpps` columns; rejected rows go to `manuel_rejets` with their reason.

`uv run prospection a-completer --depts 21 [--centres]` lists the sites still without a phone in `data/out/a-completer/<date>/`, centres grouped by operator, with the columns to copy into the file after checking. `--national` builds the list for all of France (about 18 s, caches only). Each row has a priority (1: an Ameli number exists but the automatic matching rejected it, see `ameli_candidats`; a `proposition` chosen by a rule (`regle_proposition`) is pre-filled in `valeur` and imported only if you set `confirme` to `oui`, a value you change yourself is imported as is; 2: centre with a known operator; 3: other centre; 4: practice with no published number, client feedback only), a `aide_verification` text and official links (Annuaire des entreprises, FINESS). Fill `valeur`, `motif`, `source_url` or `reference_autorisation`, `date_verification` and `auteur` in the list, then `uv run prospection a-completer --importer <list.xlsx>` appends the filled rows to `data/contacts-manuels.csv` after the same checks (refused rows are listed with their reason; nothing is added twice). Reading operator websites and using operator files are points for the lawyer. `uv run prospection a-completer --mouvements` writes the same list for the practices of the history export's « À faire » rows that have no phone (France, default filters), with the movement first (`mouvement`, `fiabilite`, `praticien_mouvement`, `date_rpps`, `telephone_ancien_cabinet`), plus an HTML guide and no CSV; practices no longer in the current registry are only counted; never written over; same `--importer`.

**Ameli phone lookup.** The Ameli file has no RPPS number. For a structure without an RPPS phone, a practitioner is found by surname + first name + postal code, and the Ameli line is kept only if its address matches the structure's (same rule as the SIRET lookup). A structure that gets several different numbers gets none, except when exactly one of them is a landline and the others are mobiles: the landline is kept. When the RPPS address is empty, the practitioner's single Ameli number in the postal code is kept, unless it is at the address of another of their RPPS structures. Both rules are named in the delivered source (v4.7). Health centres are matched on their FINESS number. The reason for each attempt is in the `ameli_essais` table and in `plans/phaseA-mesures.md`. An accepted number is also propagated within the same strict link when it is the site's only number. Measured on 23/11/2026: where RPPS already has a phone, the Ameli match gives the same number in 88 % of cases. Ameli can supply mobile numbers; reusing this data is a point for the lawyer.

**SIRET lookup.** A SIRET is accepted only when all of these hold:
- there is a single active establishment at the RPPS postal code;
- its address matches (same street number, similar street name; the threshold is a hypothesis);
- the company has **not** opposed commercial reuse of its Sirene data (RGPD art. 21 §2).

**Status and dates.**
- `statut` is relative to the previous archived extract: `nouveau`, `déménagé` or `existant`. Since dossier v4.11, `nouveau` is a new practice only: a structure already in the previous extract where a decision-maker arrives stays `existant`, and so does a structure the history calls `rattachee` (`apparu_le` = stock) or `administratif` (`apparu_le` of the original structure) (`perimetre.prepare`, `historique.requalifiees`). A structure that takes over one of the previous extract (same succession rule as the history) is `existant` at the same address, `déménagé` elsewhere, never `nouveau`; in `diff`, the old one is `remplacé`, not `disparu`. Disappearances are tracked in the history (after 3 consecutive absences); they are not delivered in the file. Detached structures are delivered, as they were at their last presence (address, `*_rpps` values), with `statut` = `détachée`, `derniere_presence_rpps` = that extraction date (also used in `source_et_date` and in the RPPS contact source); they come from the history version published for the same extraction (`perimetre.ajouter_detachees`), none otherwise (warning in the log). A structure that takes over a detached one (the history sees it, `diff.compare(hist_succ=…)`) is `existant` at the same address.
- `apparu_le` is the first archived extract containing the structure, or the structure it takes over at the same address (step by step; successions come from the published history and from the current diff); `stock` means it was present when the archive started. A takeover at another address is a move: the new site keeps its own date.

**Opposition.** It applies to every preview and every export. Two lists are combined: the opt-outs of the base (page Oppositions, `/v1/oppositions`) and `data/opposition.csv`, `;`-separated, with columns `rpps`, `id_structure` and `siret` (one filled column per line is enough). An opposing practitioner removes every structure where they practise.

```
rpps;id_structure;siret
10101234567;;
;R10100000785250;
```

**BODACC** is archived and measured in `mesure` (plan v4, A3 bis) but **never delivered** at launch.

## Legacy (v2)

`pack`, `phase1` and `devis` (the v2 quote) implement the v2 offer: the per-lab launch pack P1–P5 with per-practice letters, BODACC scoring (`WEIGHTS` in `src/prospection/score.py`) and the call script. The v2 data test is in `plans/phase1-results.md`. Under v4.1:

- the pack is replaced by the configurable file;
- the score is postponed;
- BODACC is measured only;
- the letters become the 3 C1 templates;
- the call script is postponed.

This code is kept until the v4.1 flow has been used for a sale, then removed (plan v5, L5). Don't extend it.

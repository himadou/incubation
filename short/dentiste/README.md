# Pack de prospection locale — production

These tools produce what the business sells. The data comes from public RPPS, FINESS and BODACC extracts.

**Dossier v4.1 (`projet.md`, 22/11/2026).** The product is now a **configurable file of dental practices** (zone, period, filters; achat ponctuel, abonnement or alerte) delivered with indicator columns, contact sources and a fill-rate table, plus content templates (§3.3–3.4, §3.7). The plan is `plans/plan-v4.md`; we are in **Phase A** (demand test). The v4.1 commands (`fichier`, `mesure`, the 20-line free extract) are not built yet.

The commands documented below implement the earlier **v2** offer (the per-lab launch pack P1–P5, the quote P6 and the offer sheet). They still work but are **legacy**: see "Legacy (v2)" at the end. The v2 plan is `plans/implementation-plan.md` and the v2 data-test results are in `plans/phase1-results.md`.

## Setup (once)

```bash
uv sync                                      # Python 3.12 + dependencies
uv run prospection archive                   # first data download (~10 min: data.gouv.fr is slow)
cp templates/vendeur.example.toml data/vendeur.toml   # then fill in your details and prices
```

Requirements: [uv](https://docs.astral.sh/uv/). PDFs need Pango (preinstalled on most Linux desktops). The editable `.docx` versions need LibreOffice; without it, only the PDFs are generated.

**Keep the archive running.** New practitioners are found only by comparing successive RPPS extracts, and data.gouv.fr keeps only the latest one. v4.1 processes the data **daily** (dossier §3.5): turn on the timers in `deploy/README.md` (the RPPS timer moves from weekly to daily in plan step A1), or run `uv run prospection archive` every day. Until two extracts exist, every practice shows the status "non comparé".

Everything generated goes under `data/`. It is git-ignored because it holds personal data (practitioners' names and addresses), so don't commit it or share it outside a client's pack.

## Producing the outputs

| What | Command | Output |
|---|---|---|
| Offer sheet (1 page) | `uv run prospection fiche-offre` | `data/out/fiche-offre.pdf` |
| Free offer for one département | `uv run prospection gratuit --dept 21` | `data/out/gratuit/21/<date>/`: CSV of new practitioners plus a sample letter, email and call script |
| Launch pack for a lab | `uv run prospection pack data/clients/<slug>/labo.toml` | `data/clients/<slug>/packs/<date>/` |
| Quote | `uv run prospection devis data/clients/<slug>/labo.toml --numero D2026-001 [--ouverture] [--sans-suivi]` | `data/clients/<slug>/devis/` |
| Phase 1 data test | `uv run prospection phase1 --depts 69,21,23` | `data/out/phase1/<date>/` and `plans/phase1-results.md` |

`gratuit` refuses to run with a single extract, because there are no "new practitioners" to show yet. `--demo` exports the full qualified list instead, labelled as a demonstration.

### A new client lab

1. `mkdir -p data/clients/<slug>` and copy `templates/labo.example.toml` there as `labo.toml`.
2. Fill it in with the lab:
   - its name, address, phone and signatory, plus a one-sentence presentation and its strengths;
   - **`commune_insee`**, the INSEE code of the lab's town (look it up on geo.api.gouv.fr), which is used for the distances;
   - the radius (`rayon_km`), the number of priority letters (`courriers_max`) and the reference prefix (`code_prefixe`).
3. Run `pack`, read `LISEZ-MOI.txt` in the output, proofread the letters, and send the folder to the lab.

### What the pack contains

| File | Document |
|---|---|
| `P1-liste-qualifiee.xlsx` / `.csv` | Every practice in the radius, sorted by priority. The "Lisez-moi" sheet gives the source, date and definitions. |
| `P2-courriers/` | Letters to the top `courriers_max` practices, as PDF to print and DOCX to edit. "Nouvelle installation" goes to new or moved practices, "présentation" to the others. Also the emails to send (practices with a published address only) and a sample email. |
| `P3-script-appel.pdf` | The J+7 call script and answers to objections. |
| `P4-tableau-de-suivi.xlsx` | Follow-up sheet: the J+7 and J+21 dates are calculated from the mailing date. It also has the opposition sheet and the 6 indicators. |
| `P5-kit-rgpd.pdf` | The art. 14 notice, the opposition procedure, the anti-gift rules and a processing-register entry. **Template: have a lawyer validate it before the first campaign.** |

Each practice gets a reference (`PRO-001`, …). The letters ask the dentist to quote it, which is how results are attributed.

### Opposition (practices that must not be contacted again)

Put `data/clients/<slug>/opposition.csv` next to `labo.toml`, `;`-separated, with any one of these columns filled per line:

```
rpps;id_structure;siret
10101234567;;
;R10100000785250;
```

`pack` removes matching practices automatically. Copy in every line the lab records in the "Opposition" sheet of P4 before preparing the next mailing.

## Definitions and limits

- **Unit:** one practice = one address. A practice can group several RPPS structures (an individual practice and a SELARL at the same address).
- **Decision-maker:** a liberal dentist who is a practice owner (titulaire) or partner (associé) in standard care activity. Replacements are excluded. Health centres are kept even though their dentists are salaried.
- **Status:**
  - `nouveau`: a decision-maker absent from the previous extract.
  - `déménagé`: a decision-maker previously listed at another site.
  - `existant`: present before, at the same site.
  - `non comparé`: only one extract is available.
- **Priority score:** a hypothesis with adjustable weights (`WEIGHTS` in `src/prospection/score.py`). It adds:
  - newness,
  - the latest BODACC notice for the practice's company over 12 months (joined through the SIREN),
  - distance,
  - the number of decision-makers,
  - a penalty for practices with a single orthodontist,
  - a bonus for oral surgery.

  Tune the weights with campaign results.
- **BODACC** only covers companies (SEL, SPFPL, SCM). The keyword classification into cabinet / labo / other is a hypothesis.
- **Coverage (measured 22/11/2026, dossier §3.4):** among chirurgien-dentiste activity lines with a structure, RPPS gives a structure phone for **31 %**, an e-mail for **4.4 %** and a site SIRET for **62 %**; "Téléphone 2" is empty. These are activity lines, not distinct practices. The free correction steps of plan A3 (site deduplication, SIRET lookup, FINESS, MX) will be measured per département. No MSSanté addresses and no tracking pixels.

## Legacy (v2)

`pack`, `phase1`, the scoring in `src/prospection/score.py` (`WEIGHTS`, including the BODACC signal), the per-practice letters (P2) and the call script (P3) implement the v2 offer. Under v4.1:

- the per-lab pack is replaced by the configurable file, delivered over the full perimeter;
- the priority score is reduced to size, structure type and status; the elaborate score is postponed;
- BODACC is archived and measured only, never delivered at launch;
- the letters become 3 templates (new practice, group practice, health centre); the call script is postponed.

The legacy code is kept until the v4.1 flow has been used for a sale, then removed (plan Phase B). Don't extend it. The v2 monthly follow-up, the Google Sheets push and the v2 "À ajouter ensuite" items will not be built.

# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this directory is

There is no code here yet. This is a business-validation dossier, written in French, for a business idea: a local prospecting pack plus monthly follow-up, sold to independent dental prosthesis labs (ROME J1410 / RNCP42629). The decision recorded in the dossier is **"GO sous conditions"**: nothing gets built until there are at least 3 pre-sales out of 30 conversations.

- `projet.md` is the source of truth: the verified, versioned dossier (currently v2, 17/11/2026).
- `projet.html` is a pandoc render of `projet.md`. It goes stale whenever `projet.md` is edited.

Sibling projects live in `../` (e.g. `ValiWaste AI`), and a related dentist-lab idea is in `../../quick/dentist/`. Do not touch them unless asked.

## Regenerating the HTML

```bash
pandoc projet.md -s -o projet.html
```

## Editing conventions for `projet.md`

- Write in French, in the same register and terminology already used: GO/NO-GO, pack, suivi, prévente, labo, praticien.
- Every factual claim has a source link (inline or in section 8 "Sources"). Claims without a source must be marked **hypothèse**. Never present an unverified figure as fact.
- Items that could not be verified go in section 7 "Ce qui n'a pas pu être vérifié". When one gets verified, move it out of section 7 and update the status table in section 0 ("Statut des 9 points à vérifier").
- When a correction contradicts an earlier version, record it under "Ce qui a été corrigé pendant l'analyse" (section 0). Do not silently overwrite it. Unresolved contradictions are stated explicitly as unresolved.
- Bump the version and date in the H1 title when making a substantive revision.
- Section structure: 0 executive summary, 1 occupation/certification, 2 candidate ideas, 3 the 13 "format GO" sections (3.1–3.13), 4 ideas visited, 5 revenue scenarios, 6 14-day validation plan, 7 unverified, 8 sources. Keep the numbering consistent and update cross-references when sections move.
- Prices are € HT. Payment-fee calculations use the conservative Stripe rate (2.8% + €0.25, business/premium cards).
- Legal points (anti-cadeaux law L1453-x, RGPD/CNIL, RPPS charter) are flagged "à faire valider par un avocat". Do not turn them into definitive legal advice.

## If/when the MVP gets built (per sections 3.9–3.10)

Planned stack: Python + pandas/DuckDB.
- Data sources: the Annuaire Santé/RPPS open TXT extracts (`|`-separated, UTF-8; the ANS may add columns, so parsing must tolerate new columns), the BODACC API and FINESS.
- Key data facts:
  - RPPS has **no activity start/end dates** and the "Code département" field is empty, so derive the département from the postal code or commune code.
  - The CPS card start date is a poor signal for "new practitioner".
  - New practitioners are therefore detected by **diffing successive archived extracts**, so every extraction must be archived.
- Output: Google Sheets/CSV with the mention "Source : RPPS – <date>". No patient data, no tracking pixels.

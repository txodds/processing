---
name: alps-market-audit
description: Audit a list of ALPS (Lacerta) markets by name or market type ID. Find their SuperOddsTypes, check the TX Elite UI Market Mappings workbook and AHCRobots handlers, explain missing mappings with evidence, and prepare comma-separated SOTs for Fusion Market Finder.
---

# Audit ALPS markets

Use the [ALPS market catalogue](https://github.com/txodds/alps-market-catalogue) as the source of truth for TX metadata. The TX Elite UI Market Mappings workbook is corroborating evidence from the particular copy provided. For market settlement or an explanation of a single market, use [alps-market-explain](../alps-market-explain/SKILL.md).

## Resolve the list

Use the batch helper beside this file (in Claude Code, `${CLAUDE_SKILL_DIR}/market-audit.py`). It loads each relevant sport and the handler export once at the same catalogue commit via authenticated `gh`. Use `--ref` for a historical revision or `--catalogue-dir` for an existing local snapshot. It uses the repository’s shared ALPS lookup and requires Python 3.9+. To read XLSX, use a Python environment with `openpyxl`.

```bash
python3 "${CLAUDE_SKILL_DIR}/market-audit.py" --sport soccer MATCH_1X2 "MATCH 1X2 - EXTRA TIME"
python3 "${CLAUDE_SKILL_DIR}/market-audit.py" --input priorities.csv
python3 "${CLAUDE_SKILL_DIR}/market-audit.py" --input priorities.xlsx --input-sheet Priority --mapping-workbook catalogue.xlsx
```

For CSV, TSV or XLSX, use a header row with `market` (name or ID), `marketTypeId` / `mtid`, or `name` / `market_name`. Add a `sport` column for a mixed list, or pass `--sport` for a single sport. If a sheet has a different layout, read it and extract the original market labels and sports into that format. Keep input order and retain duplicate rows when reporting totals.

The helper matches exact IDs first, then normalised names within the supplied sport, or across supported sports if unspecified. If the helper returns multiple candidates or no candidate, use the original context to confirm a specific ID or show the uncertainty. Preserve periods, team variants and market qualifiers. A similar name is a lead to verify.

## Robot handler source

The helper reads [`robots/handlers.json`](https://github.com/txodds/alps-market-catalogue/blob/main/robots/handlers.json) from the same `txodds/alps-market-catalogue` revision as the sport data. The catalogue’s [export workflow](https://github.com/txodds/alps-market-catalogue/blob/main/.github/workflows/handlers-export.yml) extracts the V2 handler maps from the `ng-dev` and `ng-prod` branches of `txodds/AHCRobots`. The helper uses those branch names as keys in the export and only needs access to the catalogue repository. The export records its generation time and the source commit for each AHCRobots branch.

## Report the evidence

- Give counts from the input rows and list the market → SOT pairs. Each result includes the catalogue lifecycle `state` when resolved. The `marketFinderBySport` lines contain unique SOTs from `active` markets only. Report non-active markets with their state when relevant. If asked for paste-ready input only, provide those lines or say there are no active SOTs to paste.
- For pending rows, distinguish a matched market with empty `txMetadata.sot` from an ambiguous or missing match among current catalogue entries. Cite the catalogue revision and market IDs.
- If a mapping workbook was supplied, cite the file, sheet and row. An empty SOT cell, no matching `mtid` on the supplied sport sheets and no sport sheet are different findings. The helper checks the regular and Planned sheets. If a workbook value differs, mention both values and use the catalogue for the Market Finder list. Verify renamed entries separately before treating them as matches.
- Report handler presence by ID on `ng-dev` and `ng-prod` only when asked or when relevant to a gap. Cite `handlerProvenance` for the export date and source refs. A null branch result means no handler map was available for that sport and branch. Branch presence establishes the exported V2 handler's presence at that ref. Deployment and price visibility require separate evidence.
- For a PM-facing message, use the requested language (en-GB if the user asks for British English), count covered markets out of the total, explain the observed gaps, and include the pairs or paste-ready lines when requested.

For the interactive Fusion Market Finder, provide the SOT line for the operator to paste. If asked how to verify live prices, the catalogue also documents a manual [Market Probe workflow](https://github.com/txodds/alps-market-catalogue#market-probe), which takes market type IDs. The lookup helper only reads catalogue and workbook data.

#!/usr/bin/env python3
"""Resolve a batch of ALPS markets against one catalogue snapshot."""

import argparse
import csv
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


# Resolve the repository path when the skill directory is installed via symlink.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_shared"))
from alps_market_lookup import BRANCHES, REPO, SPORTS, Catalogue


QUERY_COLUMNS = ("market", "markettypeid", "market type id", "mtid", "name", "market name")


def clean(value):
    return "" if value is None else str(value).strip()


def name_key(value):
    value = re.sub(r"\\([^\w\s])", r"\1", clean(value))
    return " ".join(re.sub(r"[_-]+", " ", value).casefold().split())


def sport_key(value):
    key = name_key(value)
    return "american-football" if key == "us football" else key.replace(" ", "-")


def xlsx(path):
    try:
        from openpyxl import load_workbook
    except ImportError as error:
        raise ValueError("XLSX support requires openpyxl in the Python environment") from error
    return load_workbook(path, read_only=True, data_only=True)


def priority_rows(rows, source):
    headers = [name_key(value) for value in next(rows, ())]
    query_columns = [headers.index(key) for key in QUERY_COLUMNS if key in headers]
    if not query_columns:
        raise ValueError(f"{source} needs a market, marketTypeId, mtid or name header")
    sport_column = headers.index("sport") if "sport" in headers else None
    for number, row in enumerate(rows, start=2):
        cells = [clean(value) for value in row]

        def cell(index):
            return cells[index] if index is not None and index < len(cells) else ""

        market = next((cell(index) for index in query_columns if cell(index)), "")
        if market:
            yield market, cell(sport_column), number


def read_priority(path, sheet):
    extension = path.suffix.lower()
    if extension == ".xlsx":
        workbook = xlsx(path)
        try:
            if sheet is None:
                if len(workbook.sheetnames) != 1:
                    raise ValueError("choose an input sheet with --input-sheet: " + ", ".join(workbook.sheetnames))
                sheet = workbook.sheetnames[0]
            return list(priority_rows(workbook[sheet].values, f"{path}:{sheet}"))
        finally:
            workbook.close()
    if extension not in (".csv", ".tsv"):
        raise ValueError("--input requires a .csv, .tsv or .xlsx file")
    if sheet is not None:
        raise ValueError("--input-sheet requires an XLSX input")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(priority_rows(csv.reader(stream, delimiter="\t" if extension == ".tsv" else ","), path))


def read_mapping(path):
    workbook = xlsx(path)
    index = defaultdict(list)
    sheets = []
    try:
        for sheet in workbook:
            sport = sport_key(re.sub(r"\s+planned$", "", sheet.title, flags=re.IGNORECASE))
            if sport not in SPORTS:
                continue
            rows = iter(sheet.values)
            headers = [name_key(value) for value in next(rows, ())]
            sot_column = next((key for key in ("txodds market name (sot)", "txodds market name") if key in headers), None)
            if "mtid" not in headers or sot_column is None:
                raise ValueError(f"{sheet.title} needs mtid and txodds_market_name (SOT) headers")
            sheets.append(sport)
            id_index, sot_index = headers.index("mtid"), headers.index(sot_column)
            for number, row in enumerate(rows, start=2):
                mtid = clean(row[id_index])
                if mtid:
                    index[sport, name_key(mtid)].append({
                        "sheet": sheet.title, "row": number, "mtid": mtid,
                        "sot": clean(row[sot_index]) or None,
                    })
    finally:
        workbook.close()
    if not sheets:
        raise ValueError(f"{path} has no recognised sport sheets")
    return index, set(sheets)


def index_markets(catalogue, sports):
    ids = defaultdict(list)
    names = defaultdict(list)
    for sport in sports:
        for market in catalogue.read_sport(sport)["markets"]:
            if (market.get("txTracking") or {}).get("removedAt"):
                continue
            for mtid in market["marketTypeIds"]:
                ids[sport, mtid.upper()].append((sport, market, [mtid]))
            names[sport, name_key(market["name"])].append((sport, market, market["marketTypeIds"]))
    return ids, names


def audit(catalogue, requests, mapping):
    requested_sports = list(dict.fromkeys(sport for _, sport, _ in requests))
    ids_by_sport, names = index_markets(catalogue, SPORTS if "" in requested_sports else requested_sports)
    sots = defaultdict(dict)
    market_finder_sots = defaultdict(dict)
    results = []
    for query, sport, row in requests:
        item = {"input": query, "inputSport": sport or None, "inputRow": row, "state": None}
        search_sports = (sport,) if sport else SPORTS
        matches = [match for search_sport in search_sports for match in ids_by_sport[search_sport, query.upper()]]
        if not matches:
            key = name_key(query)
            matches = [match for search_sport in search_sports for match in names[search_sport, key]]
        if len(matches) != 1:
            item["status"] = "ambiguous" if matches else "not_found"
            item["candidates"] = [
                {"sport": candidate_sport, "name": market["name"], "marketTypeIds": ids}
                for candidate_sport, market, ids in matches
            ]
        else:
            sport, market, ids = matches[0]
            sot = clean((market.get("txMetadata") or {}).get("sot")) or None
            state = (market.get("status") or {}).get("state")
            item.update(
                status="with_sot" if sot else "missing_sot", sport=sport, name=market["name"],
                marketTypeIds=ids, sot=sot, state=state, cataloguePath=f"catalogue/{sport}.json",
            )
            item["handlers"] = catalogue.handlers_for(sport, ids, BRANCHES)
            if mapping is not None:
                index, covered_sports = mapping
                workbook_rows = {
                    mtid: index.get((sport, name_key(mtid)), []) for mtid in ids
                }
                item["workbook"] = {
                    "sportCovered": sport in covered_sports,
                    "rowsByMarketTypeId": workbook_rows,
                    "differentSotRows": [row for rows in workbook_rows.values() for row in rows if row["sot"] != sot],
                }
            if sot:
                sots[sport][sot] = None
                if state == "active":
                    market_finder_sots[sport][sot] = None
        results.append(item)

    counts = {status: sum(item["status"] == status for item in results)
              for status in ("with_sot", "missing_sot", "not_found", "ambiguous")}
    return {
        "total": len(results), "counts": counts,
        "handlerProvenance": catalogue.handler_provenance,
        "sotsBySport": {sport: list(values) for sport, values in sots.items()},
        "marketFinderBySport": {sport: ",".join(values) for sport, values in market_finder_sots.items()},
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markets", nargs="*", help="market names or IDs; quote each name")
    parser.add_argument("--sport", help="default sport for inputs without one")
    parser.add_argument("--input", type=Path, help="priority list with a market column and optional sport")
    parser.add_argument("--input-sheet", help="sheet if the priority XLSX has multiple sheets")
    parser.add_argument("--mapping-workbook", type=Path, help="optional TX Elite UI Market Mappings XLSX")
    sources = parser.add_mutually_exclusive_group()
    sources.add_argument("--catalogue-dir", type=Path, help="local directory with catalogue/ and robots/")
    sources.add_argument("--ref", help="catalogue branch, tag or commit (default: main)")
    args = parser.parse_args()
    if args.input_sheet and not args.input:
        parser.error("--input-sheet requires --input")
    try:
        requests = [(market, "", None) for market in args.markets if market.strip()]
        if args.input:
            requests.extend(read_priority(args.input, args.input_sheet))
        requests = [(query.strip(), sport_key(sport or args.sport), row) for query, sport, row in requests]
        for sport in {sport for _, sport, _ in requests} | {sport_key(args.sport)}:
            if sport and sport not in SPORTS:
                raise ValueError(f"unknown sport {sport!r}; use " + ", ".join(SPORTS))
        if not requests:
            raise ValueError("provide at least one market")
        mapping = read_mapping(args.mapping_workbook) if args.mapping_workbook else None
        catalogue = Catalogue(args.catalogue_dir, args.ref or "main")
        output = audit(catalogue, requests, mapping)
        output["sources"] = {
            "catalogue": f"https://github.com/{REPO}/tree/{catalogue.revision}" if catalogue.revision
            else str(args.catalogue_dir.resolve()),
            "mappingWorkbook": str(args.mapping_workbook.resolve()) if args.mapping_workbook else None,
        }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"market-audit: {error}\n")


if __name__ == "__main__":
    main()

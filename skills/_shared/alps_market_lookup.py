"""Read one ALPS catalogue revision and join its exported robot handlers."""

import argparse
import json
import subprocess
from urllib.parse import quote


REPO = "txodds/alps-market-catalogue"
HANDLER_MAPS = {
    "soccer": "soccerHandlers",
    "basketball": "basketballHandlers",
    "american-football": "usfootballHandlers",
    "cricket": None,
}
SPORTS = tuple(HANDLER_MAPS)
BRANCHES = ("ng-dev", "ng-prod")


class Catalogue:
    def __init__(self, directory=None, ref="main"):
        self.directory = directory
        self.revision = None
        if directory is None:
            revision = subprocess.check_output(
                ["gh", "api", f"repos/{REPO}/commits/{quote(ref, safe='')}"], text=True,
            )
            self.revision = json.loads(revision)["sha"]
        export = self.read("robots/handlers.json")
        self.handler_provenance = export["provenance"]
        self.handler_branches = tuple(export["branches"])
        self.handler_ids = {
            (branch, key): {entry["id"]: entry["line"] for entry in entries}
            for branch, maps in export["branches"].items()
            for key, entries in maps.items()
        }

    def read(self, path):
        if self.directory is not None:
            return json.loads((self.directory / path).read_text(encoding="utf-8"))
        return json.loads(subprocess.check_output([
            "gh", "api", "-H", "Accept: application/vnd.github.raw+json",
            f"repos/{REPO}/contents/{path}?ref={self.revision}",
        ], text=True))

    def read_sport(self, sport):
        return self.read(f"catalogue/{sport}.json")

    def handlers_for(self, sport, market_ids, branches):
        key = HANDLER_MAPS[sport]
        result = {}
        for market_id in market_ids:
            by_branch = {}
            for branch in branches:
                handlers = self.handler_ids.get((branch, key))
                by_branch[branch] = None if handlers is None else {
                    "present": market_id in handlers,
                    "line": handlers.get(market_id),
                }
            result[market_id] = by_branch
        return result


def explain(catalogue, query, sports):
    # Preserve the explanation command's ASCII uppercasing and per-sport matching.
    query = query.translate(str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    for sport in sports:
        data = catalogue.read_sport(sport)
        exact = [market for market in data["markets"] if query in market["marketTypeIds"]]
        matches = exact or [
            market for market in data["markets"]
            if query in market["name"].replace("\\", "")
            or any(query in market_id for market_id in market["marketTypeIds"])
        ]
        for market in matches:
            robot_mapping = None
            if HANDLER_MAPS[sport] is not None:
                handlers = catalogue.handlers_for(sport, market["marketTypeIds"], catalogue.handler_branches)
                robot_mapping = {
                    market_id: {branch: bool(entry and entry["present"]) for branch, entry in by_branch.items()}
                    for market_id, by_branch in handlers.items()
                }
            yield {
                "sport": data["sport"],
                "sourceDoc": f"{data['sourceRepo']}/blob/main/{data['sourceFile']}",
                "robotMapping": robot_mapping,
                "handlersGeneratedAt": catalogue.handler_provenance["generatedAt"],
                **market,
            }


def main():
    parser = argparse.ArgumentParser(
        prog="market-lookup.sh",
        description="Print each matching ALPS market as JSON with its robot handler mapping.",
    )
    parser.add_argument("query", help="market type ID or a fragment of a market name or ID")
    parser.add_argument("sport", nargs="?", choices=SPORTS, help="sport (default: all)")
    args = parser.parse_args()
    try:
        for market in explain(Catalogue(), args.query, [args.sport] if args.sport else SPORTS):
            print(json.dumps(market, ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"market-lookup.sh: {error}\n")


if __name__ == "__main__":
    main()

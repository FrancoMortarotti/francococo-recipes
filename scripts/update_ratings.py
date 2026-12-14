#!/usr/bin/env python3
"""Fetch star-rating counts from Abacus and write ratings.json.

Reads 5 counters per recipe (francococo/{slug}-s1 .. -s5), throttled well
under Abacus's limit of 30 requests per 10 s per IP. If any read fails,
the existing ratings.json is left untouched. Standard library only.
"""
import glob, json, os, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://abacus.jasoncameron.dev/get/francococo/"
OUT = os.path.join(ROOT, "ratings.json")
DELAY = 0.5  # seconds between requests (~2 req/s, limit is 3 req/s)


def get(key):
    req = urllib.request.Request(API + key, headers={"User-Agent": "francococo-ratings/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return int(json.load(r)["value"])
        except urllib.error.HTTPError as ex:
            if ex.code == 404:
                return 0  # counter never created or expired: no ratings
            if ex.code == 429:
                time.sleep(5 * (attempt + 1)); continue
            if attempt == 3:
                raise
        except Exception:
            if attempt == 3:
                raise
        time.sleep(3 * (attempt + 1))
    raise RuntimeError("rate limited: " + key)


def main():
    slugs = sorted(os.path.splitext(os.path.basename(f))[0]
                   for f in glob.glob(os.path.join(ROOT, "data", "recipes", "*.json")))
    old = {}
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as fh:
            old = json.load(fh).get("ratings", {})
    ratings = {}
    try:
        for s in slugs:
            counts = []
            for i in range(1, 6):
                counts.append(get(f"{s}-s{i}"))
                time.sleep(DELAY)
            ratings[s] = counts
    except Exception as ex:
        print(f"Fetch failed ({ex}); leaving ratings.json unchanged.", file=sys.stderr)
        return 0
    if ratings == old:
        print("No change.")
        return 0
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump({"ratings": ratings}, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(f"Updated ratings.json for {len(ratings)} recipes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

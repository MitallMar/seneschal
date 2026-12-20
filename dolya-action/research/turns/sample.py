"""Build a local, de-identified sample from the public Steamworks API. No API key.
Usage: python -I -B -X utf8 sample.py <directory outside the repository> [--early]
The Helpful order is mutable. New runs never replace the snapshot used for coding.
"""
import datetime as dt
import html
import json
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request

GAMES = {
    "BG": (1086940, "Baldur’s Gate 3"), "DO": (435150, "Divinity: Original Sin 2"),
    "SO": (1096530, "Solasta: Crown of the Magister"), "PF": (1184370, "Pathfinder: Wrath of the Righteous"),
    "RT": (2186680, "Warhammer 40,000: Rogue Trader"), "WL": (719040, "Wasteland 3"),
    "WT": (1527950, "Wartales"), "BB": (365360, "Battle Brothers"),
    "DD": (262060, "Darkest Dungeon"), "EX": (1903340, "Clair Obscur: Expedition 33")
}
LANG = {"R": "russian", "E": "english"}
BASE = "https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/"
START = int(dt.datetime(2025, 12, 20, tzinfo=dt.timezone.utc).timestamp())
END = int(dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc).timestamp()) - 1
N = 5

def fetch(app, lang, positive, early):
    query = dict(appid=app, languages=[lang], filter=0, review_type=1 if positive else 2,
                 day_range=0, date_range_start=START, date_range_end=END,
                 purchase_type=0, playtime_min_hours=5, num_per_page=100,
                 use_review_quality=True, filter_offtopic_activity=True)
    if early:
        del query["playtime_min_hours"]
        query["playtime_max_hours"] = 5
    arg = urllib.parse.urlencode({"input_json": json.dumps(query, separators=(",", ":"))})
    with urllib.request.urlopen(BASE + "?" + arg, timeout=30) as res:
        data = json.load(res)["response"]
    return data["reviews"]

def clean(s):
    s = html.unescape(s)
    s = re.sub(r"\[/?[A-Za-z][^]\n]{0,150}\]", " ", s)
    s = re.sub(r"https?://\S+", " ", s)
    return " ".join(s.split())

def main(folder, early):
    folder = Path(folder).resolve()
    if folder.is_relative_to(Path(__file__).resolve().parents[3]):
        raise ValueError("Keep the unquoted working sample outside the public repository.")
    folder.mkdir(exist_ok=True, parents=True)
    seen = set()
    for key, (app, _) in GAMES.items():
        if early and key not in ("BG", "DO", "PF", "SO", "RT"):
            continue
        for code, lang in LANG.items():
            for vote in ("+", "-"):
                prefix = ("H-" if early else "") + key + code + vote
                dest = folder / (prefix + ".json")
                if dest.exists():
                    saved = json.loads(dest.read_text(encoding="utf-8"))
                    seen.update(r["text"] for r in saved)
                    continue
                rows = fetch(app, lang, vote == "+", early)
                take = []
                for rank, row in enumerate(rows, 1):
                    assert row["language"] == lang and bool(row["voted_up"]) == (vote == "+")
                    assert START <= row["timestamp_created"] <= END
                    body = clean(row["review"])
                    mins = row["author"].get("playtime_at_review", 0)
                    eligible = (30 <= mins < 300 and 100 <= len(body) <= 1200
                                if early else 200 <= len(body) <= 2000)
                    if body in seen or not eligible:
                        continue
                    seen.add(body)
                    day = dt.datetime.fromtimestamp(row["timestamp_created"], dt.timezone.utc).date()
                    take.append({"key": prefix+str(len(take)+1), "rank": rank, "date": str(day), "text": body})
                    if early:
                        take[-1]["minutes"] = mins
                    if len(take) == (2 if early else N):
                        break
                print(prefix, len(rows), len(take), sum(len(x["text"]) for x in take), flush=True)
                if not take and not early:
                    raise RuntimeError(f"Too few eligible reviews in {prefix}")
                with dest.open("x", encoding="utf-8") as f:
                    json.dump(take, f, ensure_ascii=False, indent=1)
                time.sleep(1.6)

if __name__ == "__main__":
    main(sys.argv[1], '--early' in sys.argv[2:])

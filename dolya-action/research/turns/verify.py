"""Offline checks for the research, optional comparison against the local review sample."""
import argparse
import csv
from collections import Counter
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent
GAMES = "BG DO SO PF RT WL WT BB DD EX".split()
THEMES = "NTBEFUP"
DOCS = "README GAMES REVIEWS MAP PROBE START CHECK".split()


def need(test, message):
    if not test:
        raise ValueError(message)


def read_data():
    with (ROOT / 'reviews.csv').open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def stats(rows, col, theme):
    return sum(theme in r[col] for r in rows)


def table(s):
    return [[c.strip() for c in line.strip("|").split("|")]
            for line in s.splitlines() if line.startswith("|")]


def verify(rows, texts, src=None):
    expected = [g + lang + vote + str(i) for g in GAMES
                for lang in "ER" for vote in "+-"
                for i in range(1, 5 if g + lang + vote == 'WLR-' else 6)]
    need([r['sample'] for r in rows] == expected, 'Unexpected allocation or order')
    count, seen_rank = 0, {}
    for r in rows:
        key = r['sample']
        for field in ['praise', 'criticism']:
            v = r[field]
            need(set(v) <= set(THEMES) and len(set(v)) == len(v), 'Bad tag ' + key)
        need(r['summary_ru'] and not r.get(None), 'Missing or malformed note ' + key)
        rank = int(r['rank'])
        need(seen_rank.get(key[:4], 0) < rank <= 100, 'Rank ' + key)
        seen_rank[key[:4]] = rank
        count += bool(r['praise'] or r['criticism'])
    mixed = sum(bool(r['praise'] and r['criticism']) for r in rows)
    need((count, mixed) == (158, 57), 'Summary counts')
    need(sum('T' in r['praise'] and bool(set('PUF') & set(r['criticism'])) for r in rows) == 15,
         'Combined points')
    for theme in 'PUF':
        need({r['sample'][:2] for r in rows if theme in r['criticism']} == set(GAMES), 'Topic breadth')
    early_groups = {row[0] for row in table(texts["START"]) if row[0].startswith("H-")}
    target_groups = {'H-'+g+l+v for g in GAMES[:5] for l in "ER" for v in "+-"} - {"H-SOR+"}
    need(early_groups == target_groups, 'Early groups')
    if src:
        items = [r for f in Path(src).glob('*.json')
                 for r in json.loads(f.read_text(encoding="utf-8"))]
        need(len(items) == len({r['text'] for r in items}) == len(rows), 'Snapshot duplicates')
        need({r['key']: r['rank'] for r in items} ==
             {r['sample']: int(r['rank']) for r in rows}, 'Snapshot rank mismatch')
        need(all(200 <= len(r['text']) <= 2000 and '2025-12-20' <= r['date'] <= '2026-12-19'
                 for r in items), 'Out of scope')
        extra = [r for f in (Path(src).parent / 'early').glob('*.json')
                 for r in json.loads(f.read_text(encoding="utf-8"))]
        need(len(extra) == 38 and {r["key"] for r in extra} ==
             {s+n for s in early_groups for n in ('1','2')}, 'Early sample')
        need(len({r['text'] for r in items + extra}) == 237, 'Duplicate across groups')
        need(all(100 <= len(r['text']) <= 1200 and '2025-12-20' <= r['date'] <= '2026-12-19'
                 and 30 <= r['minutes'] < 300 for r in extra), 'Early sample out of scope')
    review = table(texts['REVIEWS'])
    header = review[0]
    need(len(header) == 5, 'Review table')
    for code, cells in zip(THEMES, review[2:9], strict=True):
        want = [stats(rows, col, code) for col in ['praise', 'criticism']]
        want += [stats([r for r in rows if r['sample'][3] == sign], 'criticism', code)
                 for sign in '+-']
        need(cells[0].startswith(code + ' ·') and cells[1:] == list(map(str, want)), 'Counts ' + code)
    for game in GAMES:
        game_rows = [r for r in rows if r['sample'].startswith(game)]
        want = [game, str(len(game_rows))]
        want += [f"{stats(game_rows, 'praise', c)} / {stats(game_rows, 'criticism', c)}"
                 for c in THEMES]
        need(want in review, game + ' missing or counts differ')
    need([stats([r for r in rows if r['sample'][2] == lang], 'criticism', code)
          for code in 'PUF' for lang in 'RE'] == [25, 17, 18, 19, 23, 16], 'Language totals')
    examples = set(re.findall(r"(?<!H-)\b[A-Z]{2}[ER][+−-]\d\b", " ".join(texts.values()).replace("−", "-")))
    need(examples.issubset(set(expected)), 'Unknown sample reference')
    cards = [c for c in table(texts['MAP']) if c[0].isdigit()]
    need([int(c[0]) for c in cards] == list(range(1, 31)), 'Card IDs')
    headings = re.findall(r"^## ([A-Z]{2}) ·", texts['GAMES'], re.M)
    need(headings == GAMES, 'Game chapters')
    counts, matched = Counter(), 0
    for card in cards:
        need(len(card) == 5, 'Malformed card')
        games = set(re.findall(r'\[([A-Z]{2})\]\(https://', card[2]))
        need(games <= set(GAMES), 'Invalid game in ' + card[0])
        counts.update(games)
        matched += bool(games)
    need(matched == 28 and all(f'{g} — {counts[g]}' in texts['MAP'] for g in GAMES), 'Card totals')
    linked = set()
    for doc, text in texts.items():
        need('\ufffd' not in text and '](@' not in text and 'codex://' not in text, 'Encoding or link '+doc)
        for link in re.findall(r'\]\(([^)]+)\)', text):
            bits = urlsplit(link)
            if bits.scheme:
                need(bits.scheme == 'https' and bits.hostname and not bits.username, link)
                linked.add(link)
            else:
                p = (ROOT / unquote(bits.path)).resolve()
                need(p.is_relative_to(ROOT.parents[2]) and p.is_file(), link)
                if bits.fragment.startswith('L'):
                    end = int(bits.fragment.split('-')[-1].removeprefix('L'))
                    need(end <= len(p.read_text(encoding='utf-8-sig').splitlines()), link)
    cases = table(texts['PROBE'])
    blocks = [r for r in cases if r[0].isdigit() and len(r) == 5]
    need(len(blocks) == 5, 'Cover table')
    for i, block in enumerate(blocks):
        need(list(map(int,block[:4])) == [i, min(i,1), min(i,2), min(i,3)], 'Cover example')
    times = [r for r in cases if r[0].isdigit() and len(r) == 3]
    need([int(r[0]) for r in times] == [0,1,6], 'Time rows')
    for q, _, duration in times:
        minutes, sec = divmod(20 + 4*(5*8+6*1.5+int(q)*3), 60)
        need(duration == f'{minutes:.0f} мин {sec:.0f} с', 'Time example')
    print(f'OK · {len(rows)} reviews · {count} tagged · {mixed} mixed · {len(cards)} decisions · '
          f'{len(headings)} games · {len(linked)} distinct external URLs · {len(examples)} cited review IDs')
    if src:
        print('Local sample matched, also checked 38 early texts. All 237 texts distinct.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot')
    args = parser.parse_args()
    verify(read_data(), {n: (ROOT / (n+'.md')).read_text(encoding='utf-8-sig') for n in DOCS},
           args.snapshot)

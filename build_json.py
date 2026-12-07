#!/usr/bin/env python3
"""Build the machine-readable companions to trainers.csv.

Both files are derived from data already in the repo. Nothing is invented, and
the counts are asserted against the numbers the site actually renders.

  trainers.json   the CSV as JSON, plus `days_behind` = last_announcement minus
                  last_verified, so a consumer does not have to redo the date maths
  freshness.json  exactly the trainers whose page shows the "behind the game"
                  notice: the site's patch-classified announcements with a gap of
                  30 days or more (90 of them). This is the same set as
                  freshness.html, so the JSON and the page cannot disagree.

`days_behind` is null when the game has no matched Steam app id. It is negative
when the trainer was verified after the game's last announcement.

Usage: python3 freshness/build_json.py [path/to/trainers.csv]
"""
import csv, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CSV = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'dataset', 'trainers.csv')
THRESHOLD = 30          # matches the notice renderer in hello.php
EXPECTED = 90           # the figure printed on freshness.html and in the footers


def iso(s):
    s = (s or '').strip()
    try:
        return datetime.date.fromisoformat(s.replace('.', '-'))
    except ValueError:
        return None


def days(a, b):
    return (b - a).days if (a and b) else None


def main():
    rows = list(csv.DictReader(open(CSV, encoding='utf-8')))
    out = []
    for r in rows:
        rec = {k: (v if v != '' else None) for k, v in r.items()}
        for k in ('options', 'post_id', 'steam_appid'):
            if rec.get(k) is not None and str(rec[k]).strip().isdigit():
                rec[k] = int(rec[k])
        rec['days_behind'] = days(iso(r.get('last_verified')), iso(r.get('last_announcement')))
        out.append(rec)

    today = datetime.date.today().isoformat()
    meta = {
        'dataset': 'PC Game Trainer Dataset',
        'version': 2,
        'generated': today,
        'rows': len(out),
        'source': 'https://gamecheats.alwaysdata.net/',
        'licence': 'MIT. Game titles and cheat names belong to their publishers and trainer authors.',
        'fields_note': (
            'days_behind = last_announcement - last_verified, in days. Null when the game has no '
            'matched Steam app id (exact name match only). A negative value means the trainer was '
            'verified after the last announcement. Nothing in this file is estimated.'
        ),
        'docs': 'https://prometeusz99009.github.io/pc-game-trainer-dataset/',
    }
    p1 = os.path.join(ROOT, 'dataset', 'trainers.json')
    json.dump({'$schema': './trainers.schema.json', 'meta': meta, 'trainers': out},
              open(p1, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # The notice map is the same source the pages render from: post_id -> the
    # announcement the catalogue classifies as a patch, plus the gap in days.
    nm = json.load(open(os.path.join(HERE, 'notice_map.json'), encoding='utf-8'))
    by_pid = {str(r.get('post_id')): r for r in out}
    behind = []
    for pid, v in nm.items():
        rec = by_pid.get(pid)
        if rec is None:
            continue
        gap = (iso(v['n']) - iso(v['v'])).days if (iso(v['n']) and iso(v['v'])) else None
        if gap is None or gap < THRESHOLD:
            continue
        rec = dict(rec)
        rec.update({'notice_versions': v.get('v'), 'notice_announcement': v.get('n'),
                    'notice_title': v.get('t'), 'days_behind': gap})
        behind.append(rec)
    behind.sort(key=lambda t: t['days_behind'], reverse=True)

    if len(behind) != EXPECTED:
        raise SystemExit(f'expected {EXPECTED} rows behind a patch, computed {len(behind)} — '
                         f'do not publish until freshness.html agrees')

    gaps = sorted(t['days_behind'] for t in behind)
    import statistics
    med = int(statistics.median(gaps) + 0.5)      # half-up: matches freshness.html (215)
    fresh = {
        'meta': {
            'what': 'Trainers whose page carries a "behind the game" notice: the catalogue '
                    'classified the game\'s latest Steam announcement as a patch/hotfix/version '
                    'note, and it landed 30 or more days after the build the trainer was verified '
                    'against. Identical set to freshness.html.',
            'generated': today,
            'threshold_days': THRESHOLD,
            'rows_considered': len(out),
            'matched_to_steam': sum(1 for t in out if t['days_behind'] is not None),
            'behind_a_patch': len(behind),
            'median_days_behind': med,
            'source_csv': 'https://raw.githubusercontent.com/prometeusz99009/pc-game-trainer-dataset/main/trainers.csv',
            'method': 'Steam storesearch exact-name match -> ISteamNews announcements, compared '
                      'with the date each trainer page says the build was verified.',
        },
        'trainers': behind,
    }
    p2 = os.path.join(ROOT, 'dataset', 'freshness.json')
    json.dump(fresh, open(p2, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'{len(out)} rows -> {p1} ({os.path.getsize(p1)} B)')
    print(f'{len(behind)} behind a patch, median {med} d -> {p2} ({os.path.getsize(p2)} B)')


if __name__ == '__main__':
    main()

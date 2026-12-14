#!/usr/bin/env python3
"""Build a machine-readable dataset of every trainer page on gamecheats.

Each page carries five facts that a reader copies by hand today: the game,
the option count, the game version the trainer targets, the last-verified
date and the archive filename. This turns 409 pages into one CSV so scripts,
spreadsheets and consoles can query them without scraping HTML.

Output: trainers.csv and trainers.json, written next to this script.
Runs on a plain Python 3 with curl available - no third-party packages.

Refreshed automatically by .github/workflows/refresh.yml (daily cron), so the
CSV in this repo is never more than a day behind the live pages.
"""
import csv
import json
import re
import subprocess
import sys
import time

import os

SITE = 'https://gamecheats.alwaysdata.net'
OUT = os.path.dirname(os.path.abspath(__file__))


def fetch_all():
    """Fetch every post, one page at a time.

    The host drops roughly one request in twenty with a 503, and that used to
    end the loop silently: a 200-row CSV got written over a 409-row one. Every
    page is retried, and a page that still fails aborts the run rather than
    producing a short file.
    """
    posts = []
    page = 1
    while page <= 10:
        u = (f'{SITE}/wp-json/wp/v2/posts?per_page=100&page={page}'
             '&_fields=id,title,link,content,date,modified')
        d = None
        for attempt in range(6):
            r = subprocess.run(['curl', '-s', '--max-time', '120', u],
                               capture_output=True).stdout.decode('utf-8', 'ignore')
            try:
                d = json.loads(r)
            except Exception:
                d = None
            if isinstance(d, list):
                break
            time.sleep(4 + attempt * 3)
        if d is None:
            sys.exit(f'page {page} failed after 6 attempts — refusing to write a short file')
        if not d:
            break
        posts += d
        print(f'  page {page}: +{len(d)}', flush=True)
        if len(d) < 100:
            break
        page += 1
    return posts


def text_of(html):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', html)).strip()


def parse(post):
    c = post.get('content', {}).get('rendered', '')
    # &middot; is an entity in the raw markup; decode it before matching separators
    import html as _html
    txt = _html.unescape(text_of(c))
    title = text_of(post['title']['rendered'])

    # Two page shapes exist:
    #   old: "14 Options · Game Version: v1 · Last Updated: 2026.12.09"
    #   new: "Current file: last updated 2026.12.09, 0.99MB, built for game version v1.03-v2.5.x+"
    #       plus "The file carries 46 cheat options"
    opts = re.search(r'\b(\d{1,3})\s*Options\s*·', txt)
    if not opts:
        opts = re.search(r'\b(\d{1,3})\s+cheat options\b', txt)
    ver = re.search(r'Game Version:\s*(.+?)\s*·\s*Last Updated', txt)
    if not ver:
        ver = re.search(r'built for game version\s+(.+?)\.\s', txt)
    upd = re.search(r'Last Updated:\s*(\d{4}\.\d{2}\.\d{2})', txt)
    if not upd:
        upd = re.search(r'last updated\s+(\d{4}\.\d{2}\.\d{2})', txt)
    size = re.search(r'the\s+([\d.]+ ?[KMG]B)\s+file', txt)
    if not size:
        size = re.search(r',\s*([\d.]+ ?[KMG]B),', txt)
    fname = re.search(r'file is named\s+([A-Za-z0-9._\-]+\.zip)', txt)
    if not fname:
        fname = re.search(r'\b([A-Za-z0-9][A-Za-z0-9._\-]{3,90}\.zip)\b', txt)
    if not fname:
        # New-format pages link to the source rather than naming a local archive.
        arc = re.search(r'<li><strong>Archive:</strong>\s*([^<]+)</li>', c)
        if arc:
            fname = re.search(r'([A-Za-z0-9._\-]+)', arc.group(1))

    # Option names. Two page shapes exist:
    #   A) a "Options and What They Do" section listing each cheat as <li>
    #   B) the cheats named inline in the intro sentence ("includes X, Y and Z")
    import html as _h
    names = []
    sec = re.search(r'Options and What They Do</h2>(.*?)(?:<h2|<div class="trainer-info)', c, re.S)
    if sec:
        for li in re.findall(r'<li>(.*?)</li>', sec.group(1), re.S):
            n = _h.unescape(text_of(li))
            n = re.split(r'\s+(?:keeps|lets|removes|makes|prevents|stops|sets|allows|turns|gives|disables|'
                         r'toggles|freezes|unlocks|adds|multiplies|changes|edits|restores|bypasses)\b', n)[0]
            n = n.strip(' .;:—–-')
            if 2 < len(n) < 60:
                names.append(n)
    if not names:
        # Shape C: hotkey table rendered as <span class="trainer-key">Key</span> &ndash; Name
        pairs = re.findall(r'<span class="trainer-key">[^<]+</span>\s*&ndash;\s*([^<]+)', c)
        for p_ in pairs:
            n = _h.unescape(p_).strip(' .')
            if 2 < len(n) < 60:
                names.append(n)
    if not names:
        m = re.search(r'includes?\s+([A-Z][^.]{6,220}?)(?:\.|$)', txt)
        if m:
            for part in re.split(r',\s*|\s+and\s+', m.group(1)):
                part = part.strip(' .')
                if 3 < len(part) < 44:
                    names.append(part)

    return {
        'game': re.sub(r'\s*Trainer\s*$', '', title).strip(),
        'options': int(opts.group(1)) if opts else (len(names) or ''),
        'game_version': ver.group(1).strip() if ver else '',
        'last_verified': upd.group(1) if upd else '',
        'archive': fname.group(1) if fname else '',
        'size': size.group(1) if size else '',
        'option_list': '; '.join(dict.fromkeys(names))[:600],
        'url': post['link'],
        'post_id': post['id'],
        'published': post['date'][:10],
    }


def main():
    posts = fetch_all()
    if not posts:
        sys.exit('no posts fetched')
    print(f'fetched {len(posts)} posts', flush=True)
    rows = [parse(p) for p in posts]
    # keep only real trainer entries: every one carries an option count in its
    # summary bar. Guides, the statistics page and the dataset page itself do
    # not, and they are not trainers.
    all_rows = len(rows)
    rows = [r for r in rows if isinstance(r['options'], int)]
    if all_rows != len(rows):
        print(f'  dropped {all_rows - len(rows)} non-trainer posts')
    rows.sort(key=lambda r: r['game'].lower())
    with open(f'{OUT}/trainers.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    json.dump(rows, open(f'{OUT}/trainers.json', 'w'), indent=1, ensure_ascii=False)
    have_opts = sum(1 for r in rows if isinstance(r['options'], int))
    have_ver = sum(1 for r in rows if r['game_version'])
    have_file = sum(1 for r in rows if r['archive'])
    print(f'rows: {len(rows)}')
    print(f'  with option count : {have_opts}')
    print(f'  with game version : {have_ver}')
    print(f'  with archive name : {have_file}')
    print(f'  total options     : {sum(r["options"] for r in rows if isinstance(r["options"], int))}')


if __name__ == '__main__':
    main()

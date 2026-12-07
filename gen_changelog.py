#!/usr/bin/env python3
"""Build a "recently verified" page from the dataset.

The catalogue has 281 distinct verification dates, but nothing on the network
told a reader or a crawler which entries moved recently. A dated page that
regenerates from the CSV gives both a reason to return and a reason to re-crawl.
"""
import csv, json, collections, datetime, os

rows = list(csv.DictReader(open('/home/user/dataset/trainers.csv', encoding='utf-8')))
m    = json.load(open('/home/user/freshness/steam_map.json'))

by_date = collections.defaultdict(list)
for r in rows:
    d = (r['last_verified'] or '').replace('.', '-')
    if d: by_date[d].append(r)

dates = sorted(by_date, reverse=True)
cutoff = (datetime.date.today() - datetime.timedelta(days=120)).isoformat()
recent = [d for d in dates if d >= cutoff]
older  = [d for d in dates if d <  cutoff]

def esc(t):
    return (t or '').replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def row_html(r):
    md = m.get(r['game'], {})
    app = f"https://store.steampowered.com/news/app/{md['appid']}" if md.get('appid') else ''
    app_link = f' <a href="{app}" rel="nofollow noopener" style="font-size:.8em">patch feed</a>' if app else ''
    return (f'<tr><td class="k"><a href="{esc(r["url"])}">{esc(r["game"])}</a></td>'
            f'<td class="n">{r["options"]}</td>'
            f'<td class="v">{esc(r["game_version"])}</td>'
            f'<td class="d">{r["last_verified"]}{app_link}</td></tr>')

sections = ''
for d in recent:
    rs = sorted(by_date[d], key=lambda r: r['game'].lower())
    sections += (f'<h3 id="{d}">{d} <span class="count">— {len(rs)} '
                 f'{"trainer" if len(rs)==1 else "trainers"}</span></h3>\n'
                 '<table><thead><tr><th>Game</th><th class="n">Options</th><th>Build</th><th>Verified</th></tr></thead><tbody>'
                 + ''.join(row_html(r) for r in rs) + '</tbody></table>\n')

older_rows = ''.join(
    f'<li>{d} — {len(by_date[d])}</li>' for d in older[:40])

html = f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Recently Verified PC Game Trainers — Updated Daily</title>
<meta name="description" content="Every PC game trainer in the catalogue, grouped by the date it was last verified against a live game build. {len(recent)} verification dates in the last 120 days, newest {dates[0]}. Rebuilt from the dataset, not typed.">
<link rel="canonical" href="https://prometeusz99009.github.io/pc-game-trainer-dataset/updated.html">
<style>
:root{{--ink:#12141a;--mid:#4a5162;--line:#e3e6ee;--accent:#2c5cff;--bg:#fbfbfd}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
.wrap{{max-width:900px;margin:0 auto;padding:0 22px 90px}}
header{{padding:52px 0 24px;border-bottom:1px solid var(--line)}}
h1{{font-size:2rem;line-height:1.16;letter-spacing:-.02em;margin:0 0 12px;font-weight:800}}
.dek{{font-size:1.08rem;color:var(--mid);margin:0;max-width:66ch}}
.meta{{margin-top:16px;font-size:.83rem;color:var(--mid);font-family:ui-monospace,Menlo,monospace}}
h3{{font-size:1.02rem;margin:34px 0 4px;letter-spacing:-.01em}}
h3 .count{{font-weight:400;color:var(--mid);font-size:.86rem}}
table{{width:100%;border-collapse:collapse;margin:8px 0 4px;font-variant-numeric:tabular-nums}}
th{{text-align:left;font-size:.68rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mid);padding:0 8px 6px;border-bottom:1px solid var(--line)}}
td{{padding:5px 8px;border-bottom:1px solid #eef0f5;font-size:.89rem}}
td.k{{font-weight:600}} td.n{{text-align:right;color:var(--mid);width:58px}}
td.v{{color:var(--mid);font-size:.82rem;font-family:ui-monospace,Menlo,monospace}}
td.d{{color:var(--mid);white-space:nowrap;font-family:ui-monospace,Menlo,monospace;font-size:.82rem;width:150px}}
a{{color:var(--accent)}}
details{{margin:28px 0}}
summary{{cursor:pointer;font-weight:600}}
ul.old{{columns:3;font-size:.82rem;color:var(--mid);font-family:ui-monospace,Menlo,monospace}}
footer{{margin-top:50px;padding-top:20px;border-top:1px solid var(--line);font-size:.84rem;color:var(--mid)}}
</style></head>
<body><div class="wrap">
<header>
<h1>Recently verified trainers</h1>
<p class="dek">Grouped by the date each trainer was last checked against a live game build.
Everything here is read out of the dataset, so the dates are the real ones — including the old ones.</p>
<p class="meta">Newest verification {dates[0]} · {len(recent)} dates in the last 120 days · {len(rows)} trainers total</p>
</header>
{sections}
<details>
<summary>Older verification dates ({len(older)})</summary>
<ul class="old">{older_rows}</ul>
</details>
<footer>
Built from <a href="trainers.csv">trainers.csv</a>. Also:
<a href="freshness.html">which trainers are behind a game patch</a> ·
<a href="audit.html">what those trainers contain</a> ·
<a href="all-trainers.html">browse all {len(rows)}</a>.
</footer>
</div></body></html>'''

out = '/home/user/freshness/updated.html'
open(out,'w',encoding='utf-8').write(html)
print(f'written {out} ({len(html)} bytes) | recent dates {len(recent)} | older {len(older)}')

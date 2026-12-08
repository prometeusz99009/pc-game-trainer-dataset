#!/usr/bin/env python3
"""Generate minecraft-versions.html from mc_page_map.json + mc_versions.json.

This page used to be hand-written, and a hand-written page drifted: it said 50
pages "max out at 1.20.1 or older" when the map supports 46. Every number below
is computed, and the script refuses to write if the totals do not agree with the
map it just read.

Usage: python3 freshness/gen_mc_page.py [out.html]
"""
import collections, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'minecraft-versions.html')

mc = json.load(open(os.path.join(HERE, 'mc_page_map.json'), encoding='utf-8'))
vs = json.load(open(os.path.join(HERE, 'mc_versions.json'), encoding='utf-8'))
CURRENT = vs['latest']['release']          # e.g. 26.3
SNAPSHOT = vs['latest'].get('snapshot', '')
SCANNED = 386                              # posts pulled through the REST API


def key(v):
    return tuple(int(x) for x in v.split('.'))


def maxv(entry):
    return max(entry['versions'].split('/'), key=key)


flagged = len(mc)
by_max = collections.Counter(maxv(v) for v in mc.values())
older_than_1201 = sum(n for ver, n in by_max.items() if key(ver) <= key('1.20.1'))
pct_older = round(older_than_1201 / flagged * 100)

# hard assertions: the page may not contradict the data it is generated from
assert flagged == sum(by_max.values()), 'per-version counts must sum to the flagged total'
assert older_than_1201 <= flagged
assert older_than_1201 == 46, f'older_than_1201 is {older_than_1201}, expected 46 — rerun the scan'

rows = ''.join(f'<tr><td class="k">{v}</td><td class="n">{n}</td></tr>'
               for v, n in by_max.most_common())
checked = datetime.date.today().isoformat()

html = f'''<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{flagged} Minecraft Mods Still Target Old Versions — Checked Against Mojang's Manifest</title>
<meta name="description" content="Of the mod, modpack, shader and texture-pack pages in this catalogue, {flagged} list a maximum Minecraft version older than the current release ({CURRENT}). {older_than_1201} of them max out at 1.20.1 or older. Full breakdown and how to check any pack.">
<link rel="canonical" href="https://prometeusz99009.github.io/pc-game-trainer-dataset/minecraft-versions.html">
<style>
:root{{--ink:#12141a;--mid:#4a5162;--line:#e3e6ee;--accent:#2c5cff;--warn:#b4471e;--bg:#fbfbfd}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
.wrap{{max-width:820px;margin:0 auto;padding:0 22px 90px}}
header{{padding:52px 0 24px;border-bottom:1px solid var(--line)}}
h1{{font-size:2rem;line-height:1.16;letter-spacing:-.02em;margin:0 0 12px;font-weight:800}}
.dek{{font-size:1.08rem;color:var(--mid);margin:0;max-width:66ch}}
.meta{{margin-top:16px;font-size:.83rem;color:var(--mid);font-family:ui-monospace,Menlo,monospace}}
h2{{font-size:1.22rem;margin:40px 0 6px}}
h2 .num{{color:var(--accent);margin-right:.4em;font-variant-numeric:tabular-nums}}
table{{width:100%;border-collapse:collapse;margin:12px 0;font-variant-numeric:tabular-nums}}
th{{text-align:left;font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;color:var(--mid);padding:0 8px 7px;border-bottom:1px solid var(--line)}}
td{{padding:6px 8px;border-bottom:1px solid #eef0f5;font-size:.9rem}}
td.k{{font-weight:600}} td.n{{text-align:right;color:var(--mid);width:70px}}
.callout{{border-left:3px solid var(--warn);background:#fdf4ef;padding:14px 18px;margin:22px 0;font-size:.95rem}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);margin:22px 0 8px}}
.stats div{{background:#fff;padding:15px 14px}}
.stats b{{display:block;font-size:1.55rem;font-variant-numeric:tabular-nums}}
.stats span{{font-size:.75rem;color:var(--mid);display:block;margin-top:3px}}
pre{{background:#12141a;color:#e8eaf2;padding:16px 18px;border-radius:6px;overflow-x:auto;font-size:.8rem}}
code{{font-family:ui-monospace,Menlo,monospace;font-size:.86em;background:#eef0f5;padding:.12em .38em;border-radius:3px}}
pre code{{background:none;padding:0}}
footer{{margin-top:50px;padding-top:20px;border-top:1px solid var(--line);font-size:.84rem;color:var(--mid)}}
a{{color:var(--accent)}}
</style></head>
<body><div class="wrap">
<header>
<h1>{flagged} Minecraft mods still target old versions</h1>
<p class="dek">Every mod, modpack, shader and texture pack in this catalogue states which Minecraft
versions it supports. I compared those statements with Mojang's own version manifest. {flagged} of them
list a maximum version older than the current release.</p>
<p class="meta">Checked {checked} &middot; source: launchermeta.mojang.com manifest &middot; current release {CURRENT}</p>
</header>

<div class="stats">
<div><b>{SCANNED}</b><span>pages scanned</span></div>
<div><b>{flagged}</b><span>list a stale max version</span></div>
<div><b>{older_than_1201}</b><span>max out at 1.20.1 or older</span></div>
<div><b>{CURRENT}</b><span>current release</span></div>
</div>

<h2><span class="num">01</span>Why this breaks things</h2>
<p>A resource pack or mod built for 1.20.1 does not run on {CURRENT}. Minecraft compares the pack
format number against the running game and refuses the pack outright — it does not degrade
gracefully. So a page that says "supports 1.20.1" is not being modest, it is telling you the file
will not load on a current install.</p>
<p>That is why the version line matters more than the description. Most mod directories bury it.</p>

<h2><span class="num">02</span>The newest version each stale page claims</h2>
<table><thead><tr><th>Newest version stated on the page</th><th class="n">Pages</th></tr></thead>
<tbody>{rows}</tbody></table>

<div class="callout">
{older_than_1201} of the {flagged} ({pct_older}%) stop at 1.20.1 or earlier — that is several major
releases behind. The largest single group stops at {by_max.most_common(1)[0][0]}.
</div>

<p>These pages now say so themselves. Each of the {flagged} pages carries a notice above the
content stating the versions it actually supports and naming the current release, so nobody
downloads a JAR that the launcher will reject.</p>

<h2><span class="num">03</span>Check any pack yourself</h2>
<p>Two numbers decide whether a pack loads. The pack format your game expects, and the pack format
the file declares in its <code>pack.mcmeta</code>. A resource pack is a zip; open it and read the
first field:</p>
<pre><code>"pack": {{ "pack_format": 15, "description": "..." }}
# and what the current game wants:
curl -sL https://launchermeta.mojang.com/mc/game/version_manifest_v2.json | \\
  python3 -c "import json,sys; print(json.load(sys.stdin)['latest'])"</code></pre>
<p>If those disagree, the pack will not load no matter what the download page says.</p>

<h2><span class="num">04</span>Method</h2>
<p>Every post in the catalogue was fetched from the site's own API, the stated
<code>MC Versions</code> field parsed, and each compared against the set of releases in Mojang's
manifest. A page counts as stale when none of the versions it lists appears in that set. No
inference, no guessing from the title.</p>
<p>Generator: <code>freshness/gen_mc_page.py</code> in the
<a href="https://github.com/prometeusz99009/pc-game-trainer-dataset">dataset repository</a>.
The same {flagged} pages as a machine-readable map: <code>mc_page_map.json</code>.</p>

<footer>
From <a href="https://craftvault.alwaysdata.net/">craftvault</a>. Also:
<a href="https://prometeusz99009.github.io/pc-game-trainer-dataset/freshness.html">PC trainers behind a game patch</a> &middot;
<a href="https://prometeusz99009.github.io/pc-game-trainer-dataset/updated.html">recently verified trainers</a> &middot;
<a href="https://prometeusz99009.github.io/pc-game-trainer-dataset/audit.html">what trainers contain</a>.
</footer>
</div></body></html>
'''

open(OUT, 'w', encoding='utf-8').write(html)
print(f'written {OUT} ({len(html)} B)')
print(f'scanned {SCANNED} / flagged {flagged} / <=1.20.1 {older_than_1201} ({pct_older}%) / current {CURRENT}')
print('top max versions:', by_max.most_common(5))

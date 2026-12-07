#!/usr/bin/env python3
"""Scan every craftvault post for the Minecraft versions it claims, and flag any
that do not include a currently-supported release.

Mojang's manifest gives the current release. A mod stating only 1.9.4 / 1.8.9 will
not load on 26.3, and the page does not say that anywhere. This produces the map;
the notice renderer lives in the hello layer.
"""
import json, os, re, subprocess, time, csv

OUT = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://craftvault.alwaysdata.net'
STATE = os.path.join(OUT, 'mc_page_map.json')

def current_releases():
    mc = json.load(open(os.path.join(OUT, 'mc_versions.json')))
    keep = {mc['latest']['release']}
    for v in mc['recent'][:8]:
        keep.add(v['id'])
    return keep

def main():
    keep = current_releases()
    posts = []
    page = 1
    while page <= 6:
        u = f'{SITE}/wp-json/wp/v2/posts?per_page=100&page={page}&_fields=id,link,title,content'
        for attempt in range(5):
            r = subprocess.run(['curl','-s','--max-time','120',u], capture_output=True).stdout.decode('utf-8','ignore')
            try:
                d = json.loads(r)
            except Exception:
                d = None
            if isinstance(d, list): break
            time.sleep(3 + attempt*3)
        if not isinstance(d, list) or not d: break
        posts += d
        print(f'  page {page}: +{len(d)}', flush=True)
        if len(d) < 100: break
        page += 1

    out = {}
    for p in posts:
        c = p['content']['rendered']
        t = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c))
        m = re.search(r'MC Versions?:\s*([0-9][0-9./ ]*)', t)
        if not m: continue
        stated = re.findall(r'\d+\.\d+(?:\.\d+)?', m.group(1))[:6]
        if not stated: continue
        if any(s in keep for s in stated):
            continue
        out[str(p['id'])] = {'link': p['link'], 'versions': '/'.join(stated)}
    json.dump(out, open(STATE,'w'), indent=0, ensure_ascii=False)
    print(f'\n{len(posts)} posts scanned, {len(out)} do not list a current release')
    print('current releases:', sorted(keep))

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Check craftvault mod pages against Mojang's published Minecraft version manifest.

Craftvault states "MC Versions: 26.3 / 26.2 / 26.1.2" on every mod page. If Mojang's
manifest lists a newer release, that sentence is out of date and the mod may not load
on a current install. The manifest is public JSON, no key:
  https://launchermeta.mojang.com/mc/game/version_manifest_v2.json
"""
import json, os, re, subprocess, csv, sys

MANIFEST = 'https://pixelloot.github.io/mojang-api/v2/version_manifest.json'
FALLBACK = 'https://launchermeta.mojang.com/mc/game/version_manifest_v2.json'
OUT = os.path.dirname(os.path.abspath(__file__))

def fetch(url):
    r = subprocess.run(['curl','-sL','--max-time','40',url], capture_output=True).stdout
    try:
        return json.loads(r)
    except Exception:
        return None

def latest():
    for u in (FALLBACK, MANIFEST):
        d = fetch(u)
        if d and 'latest' in d:
            return d['latest'], d
    return None, None

if __name__ == '__main__':
    latest_meta, full = latest()
    if not latest_meta:
        sys.exit('could not read Mojang manifest')
    print('Mojang latest:', latest_meta)
    rel = [v for v in full['versions'] if v['type']=='release'][:12]
    print('recent releases:', [v['id'] for v in rel])
    json.dump({'latest':latest_meta,'recent':rel}, open(os.path.join(OUT,'mc_versions.json'),'w'), indent=1)

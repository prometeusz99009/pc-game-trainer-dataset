#!/usr/bin/env python3
"""Resolve each trainer's game to a Steam appid, then compare the game's last
announcement date to the trainer's last-verified date.

Why this matters: a trainer page is only useful if it targets the build the player
is running. The three sites store a "last verified" date but never compare it to
anything. Steam's public announcement feed is the cheapest external evidence of
when a game last changed, and it needs no API key.

Output: freshness/steam_map.json  +  freshness/stale.csv
"""
import csv, json, os, re, subprocess, sys, time

OUT = os.path.dirname(os.path.abspath(__file__))
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131 Safari/537.36'

def get(url, tries=3):
    for t in range(tries):
        r = subprocess.run(['curl','-s','-A',UA,'--max-time','30',url], capture_output=True).stdout
        if r: return r.decode('utf-8','ignore')
        time.sleep(1.5*(t+1))
    return ''

def search(term):
    """Steam store search; no key required."""
    j = get('https://store.steampowered.com/api/storesearch/?term=%s&l=english&cc=us'
            % subprocess.run(['python3','-c','import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))',term],
                             capture_output=True).stdout.decode().strip())
    try:
        d = json.loads(j)
    except Exception:
        return []
    return [i for i in d.get('items',[]) if i.get('type')=='app']

def norm(s):
    s = s.lower()
    s = re.sub(r'[™®©]', '', s)
    s = re.sub(r'\b(the|a|an)\b', ' ', s)
    s = re.sub(r'[^a-z0-9]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()

def best_match(game, items):
    """Exact normalised name wins; otherwise no match. Guessing here would
    attach the wrong game's patch feed to a trainer, which is worse than a gap."""
    g = norm(game)
    for it in items:
        if norm(it['name']) == g:
            return it
    return None

def last_announcement(appid):
    j = get('https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid=%s&count=20&maxlength=1&feeds=steam_community_announcements' % appid)
    try:
        items = json.loads(j)['appnews']['newsitems']
    except Exception:
        return None, None
    if not items:
        return None, None
    items.sort(key=lambda x: -x['date'])
    import datetime
    d = datetime.datetime.fromtimestamp(items[0]['date'], datetime.UTC).date().isoformat()
    return d, items[0]['title']

def main():
    rows = list(csv.DictReader(open('/home/user/dataset/trainers.csv', encoding='utf-8')))
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(rows)
    cache_path = os.path.join(OUT, 'steam_map.json')
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    done = 0
    for r in rows:
        g = r['game']
        if g in cache: continue
        if done >= limit: break
        items = search(g)
        m = best_match(g, items)
        rec = {'matched': False}
        if m:
            seen, title = last_announcement(m['id'])
            rec = {'matched': True, 'appid': m['id'], 'steam_name': m['name'],
                   'steam_last_announcement': seen, 'steam_last_title': title}
        cache[g] = rec
        done += 1
        if done % 25 == 0:
            json.dump(cache, open(cache_path,'w'), indent=0, ensure_ascii=False)
            print(f'  {done} resolved, {sum(1 for v in cache.values() if v["matched"])} matched', flush=True)
        time.sleep(0.25)
    json.dump(cache, open(cache_path,'w'), indent=0, ensure_ascii=False)
    matched = sum(1 for v in cache.values() if v.get('matched'))
    print(f'done: {len(cache)} games, {matched} matched to Steam ({matched/max(1,len(cache))*100:.0f}%)')

if __name__ == '__main__':
    main()

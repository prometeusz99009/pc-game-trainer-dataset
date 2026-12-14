#!/usr/bin/env python3
"""Publish one post a day to Bluesky from the newest gamecheats trainer pages.

Runs inside GitHub Actions: nothing to install locally, nothing to keep awake.
The account handle and app password live in repository secrets, never in code.

Design rules, deliberately conservative:
  * one post per day, never a burst
  * never the same page twice (a state file in the repo records what was sent)
  * no hashtag stuffing, no @-mentions, no follow farming
  * a plain sentence and one link, which is what a person would write
"""
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

SITE = 'https://gamecheats.alwaysdata.net'
STATE = pathlib.Path(__file__).with_name('posted.json')
PDS = 'https://bsky.social'


def http(url, data=None, headers=None, method=None):
    hdrs = {'User-Agent': 'trainer-social-bot/1.0'}
    if headers:
        hdrs.update(headers)
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            raw = r.read().decode('utf-8', 'ignore')
            return r.status, (json.loads(raw) if raw.strip().startswith(('{', '[')) else raw)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'ignore')[:300]


def newest_pages(limit=25):
    """Newest trainer posts, straight from the site's own REST API."""
    out = []
    page = 1
    while page <= 3 and len(out) < limit:
        code, d = http(f'{SITE}/wp-json/wp/v2/posts?per_page=20&page={page}'
                       '&_fields=id,title,link,date,content')
        if code != 200 or not isinstance(d, list):
            break
        for p in d:
            title = p['title']['rendered']
            link = p['link']
            if '/trainer/' in link and title.rstrip().endswith('Trainer'):
                out.append(p)
            if len(out) >= limit:
                break
        page += 1
        time.sleep(1)
    return out


def facts_from(html):
    """Pull the four figures the page already states, no invention."""
    import re
    txt = re.sub(r'<[^>]+>', ' ', html or '')
    txt = re.sub(r'\s+', ' ', txt)
    facts = {}
    m = re.search(r'(\d{1,3})\s+cheat options', txt)
    if m:
        facts['options'] = m.group(1)
    m = re.search(r'built for game version\s+(.+?)(?:\.|$)', txt)
    if m:
        facts['version'] = m.group(1).strip()[:30]
    m = re.search(r'last updated\s+(\d{4}\.\d{2}\.\d{2})', txt)
    if m:
        facts['updated'] = m.group(1)
    return facts


def compose(page):
    import html as htmlmod
    import re
    game = re.sub(r'\s*Trainer$', '', htmlmod.unescape(page['title']['rendered'])).strip()
    f = facts_from(page['content']['rendered'])

    bits = []
    if f.get('options'):
        bits.append(f"{f['options']} options")
    if f.get('version'):
        bits.append(f"game version {f['version']}")
    if f.get('updated'):
        bits.append(f"file updated {f['updated']}")

    if bits:
        text = f"{game} trainer: {', '.join(bits)}."
    else:
        text = f"{game} trainer is up, with the file details on the page."
    text += " Single-player only."
    return text, page['link'], game


def login():
    ident = os.environ.get('BSKY_HANDLE', '').strip()
    pw = os.environ.get('BSKY_APP_PASSWORD', '').strip()
    if not ident or not pw:
        print('missing BSKY_HANDLE / BSKY_APP_PASSWORD secrets')
        return None
    code, d = http(f'{PDS}/xrpc/com.atproto.server.createSession',
                   {'identifier': ident, 'password': pw},
                   {'Content-Type': 'application/json'})
    if code != 200 or not isinstance(d, dict) or 'accessJwt' not in d:
        print('login failed:', code, d)
        return None
    return d


def rich_text_with_link(text, url):
    """Bluesky shows a link card only if the URL is a real facet, not bare text."""
    b = text.encode('utf-8')
    start = b.find(url.encode('utf-8'))
    if start < 0:
        return {'text': text}
    return {
        'text': text,
        'facets': [{
            'index': {'byteStart': start, 'byteEnd': start + len(url.encode('utf-8'))},
            'features': [{'$type': 'app.bsky.richtext.facet#link', 'uri': url}],
        }],
    }


def main():
    force = '--force' in sys.argv
    posted = json.loads(STATE.read_text()) if STATE.exists() else {'sent': []}
    sent = set(posted.get('sent', []))

    sess = login()
    if not sess:
        sys.exit(1)

    pages = newest_pages()
    if not pages:
        print('no pages returned from the site')
        sys.exit(1)

    fresh = [p for p in pages if p['link'] not in sent]

    # Only post pages whose SOURCE file was updated recently. Announcing a
    # trainer last touched in 2023 as news is the spam pattern this avoids.
    def recent(p):
        f = facts_from(p['content']['rendered'])
        u = f.get('updated', '')
        if not u:
            return False
        try:
            import datetime
            d = datetime.date(*map(int, u.split('.')))
        except Exception:
            return False
        return (datetime.date.today() - d).days <= max_days

    max_days = int(os.environ.get('BSKY_MAX_AGE_DAYS', '45'))
    fresh = [p for p in fresh if recent(p)]

    if not fresh and not force:
        print(f'nothing worth posting: no page updated in the last {max_days} days')
        return

    page = fresh[0]
    text, url, game = compose(page)
    record_text = f'{text}\n{url}'

    code, d = http(f'{PDS}/xrpc/com.atproto.repo.createRecord',
                   {
                       'repo': sess['did'],
                       'collection': 'app.bsky.feed.post',
                       'record': {
                           '$type': 'app.bsky.feed.post',
                           'text': record_text,
                           'createdAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                           'langs': ['en'],
                           **rich_text_with_link(record_text, url),
                       },
                   },
                   {'Content-Type': 'application/json',
                    'Authorization': f"Bearer {sess['accessJwt']}"})

    if code != 200:
        print('post failed:', code, d)
        sys.exit(1)

    uri = d.get('uri', '')
    print('posted:', game)
    print('  text:', record_text.replace('\n', ' | ')[:150])
    print('  uri :', uri)

    sent.add(url)
    posted['sent'] = sorted(sent)[-500:]
    posted['last'] = {'game': game, 'url': url, 'uri': uri,
                      'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    STATE.write_text(json.dumps(posted, indent=2))


if __name__ == '__main__':
    main()

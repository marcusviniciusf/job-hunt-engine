"""Merge manually verified observations from multiple sources into a local ledger."""
import argparse
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
import re
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urlencode
from urllib.request import urlopen
from collect_ats import write_atomic


def key(url):
    p = urlsplit(url)
    if p.scheme != 'https' or not p.hostname or p.username or p.password:
        raise ValueError('Expected a public HTTPS job URL')
    host = 'job-boards.greenhouse.io' if p.hostname == 'boards.greenhouse.io' else p.hostname
    path = p.path.rstrip('/')
    if host in ('jobs.ashbyhq.com', 'jobs.lever.co', 'job-boards.greenhouse.io'):
        return host + path.removesuffix('/application').removesuffix('/apply')
    if host.endswith('.inhire.app') and path.startswith('/vagas/'):
        return host + '/'.join(path.split('/')[:3])
    params = sorted((k, v) for k, v in parse_qsl(p.query) if not k.startswith('utm_'))
    return host + path + ('?' + urlencode(params) if params else '')


class RemotarLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get('href') or ''
        host = urlsplit(href).hostname or ''
        if tag == 'a' and href.startswith('https://') and any(
            host == domain or host.endswith('.' + domain)
            for domain in ('inhire.app', 'gupy.io', 'ashbyhq.com', 'greenhouse.io', 'lever.co', 'workable.com', 'careers-page.com')
        ):
            self.links.add(href)


def resolve(url):
    p = urlsplit(url)
    if p.hostname != 'remotar.com.br' or p.scheme != 'https' or not p.path.startswith('/job/'):
        raise ValueError('Expected a Remotar job URL')
    parser = RemotarLinks()
    with urlopen(url, timeout=15) as response:
        html = response.read(3000000).decode('utf8', errors='replace')
    parser.feed(html)
    for url in re.findall(r'"externalLink"\s*:\s*"(https://[^"]+)"', html):
        parser.handle_starttag('a', [('href', url)])
    return sorted(parser.links)


def merge(history, records, now):
    # Resolve mirrors before grouping so the order of sources cannot decide status.
    aliases = {}
    groups = {}
    legacy_urls = set()
    records = [dict(raw) for raw in records]
    for row in records:
        if 'br' in row:
            if row.setdefault('eligible', row['br']) != row['br']:
                raise ValueError('Conflicting br and eligible fields')
            legacy_urls.add(key(row['url']))
            del row['br']
        for field in ('company', 'title', 'url', 'source', 'status', 'eligible', 'fit', 'evidence'):
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(field)
        if row['status'] not in ('active', 'pending', 'closed'):
            raise ValueError('status')
        uid = key(row['url'])
        if row.get('alias'):
            alias = key(row['alias'])
            if alias != uid and aliases.setdefault(alias, uid) != uid:
                raise ValueError('Ambiguous alias')

    def canonical(uid):
        seen = set()
        while uid in aliases:
            if uid in seen:
                raise ValueError('Circular alias')
            seen.add(uid)
            uid = aliases[uid]
        return uid

    for row in records:
        groups.setdefault(canonical(key(row['url'])), []).append(row)
    baseline = not history
    changes = {}
    for alias in sorted(aliases):
        if alias in history:
            previous = history.pop(alias)
            current = history.setdefault(canonical(alias), previous.copy())
            current['sources'] = sorted(set(previous['sources'] + current['sources']))
            current['first_seen'] = min(previous['first_seen'], current['first_seen'])

    for uid, rows in groups.items():
        old = dict(history.get(uid, {}))
        if 'br' in old:
            old.setdefault('eligible', old['br'])
        legacy = 'br' in old or any(key(item['url']) in legacy_urls for item in rows)
        verified = [r for r in rows if r['status'] != 'pending']
        # Prefer direct official URLs over mirrors among equally verified reports.
        row = min(verified or rows, key=lambda r: (
            key(r['url']) != uid, json.dumps(r, sort_keys=True)))
        conflicts = [field for field in ('status', 'eligible', 'fit')
                     if len({r[field] for r in verified}) > 1]
        current = dict(old)
        if conflicts:
            current.update(row)
            current.update(status='pending', eligible='unknown', fit='review',
                           evidence='Conflicting reports: ' + ', '.join(conflicts))
            current['conflicting_reports'] = sorted(
                [{k: r[k] for k in ('source', 'status', 'eligible', 'fit', 'evidence', 'url')}
                 for r in verified], key=lambda r: json.dumps(r, sort_keys=True))
        elif verified or not old or (old['status'] == 'pending' and not old.get('conflicting_reports')):
            current.update(row)
            current.pop('conflicting_reports', None)
        if legacy:
            current['br'] = current['eligible']
        current.pop('source', None)
        current['sources'] = sorted(set(old.get('sources', [])) | {r['source'] for r in rows})
        current.setdefault('first_seen', now)
        current['last_seen'] = now
        current['last_check'] = 'pending' if conflicts else row['status']
        current['last_evidence'] = current['evidence'] if conflicts else row['evidence']
        if verified and not conflicts:
            current['verified_at'] = now
        if not old:
            changes[uid] = 'baseline' if baseline else 'new'
        elif any(current.get(f) != old.get(f) for f in ('status', 'eligible', 'fit', 'terms', 'last_check')):
            changes[uid] = 'changed'
        else:
            changes[uid] = 'repeated'
        history[uid] = current
    return changes


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remotar')
    parser.add_argument('--input', type=Path)
    parser.add_argument('--history', type=Path, default=Path('work/history.json'))
    args = parser.parse_args()
    if args.remotar:
        print(json.dumps(resolve(args.remotar)))
    elif args.input:
        history = json.loads(args.history.read_text()) if args.history.exists() else {}
        changes = merge(history, json.loads(args.input.read_text()), datetime.now(timezone.utc).isoformat())
        write_atomic(args.history, history)
        print(json.dumps(changes, ensure_ascii=False, indent=2))
    else:
        parser.error('Supply --input or --remotar')

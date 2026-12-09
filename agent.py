#!/usr/bin/env python3
"""MedSolve public reader and local draft builder. Only GET requests. No credentials or code execution."""
import argparse
import hashlib
import json
import re
import sys
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

SITE = 'https://medsolve-atlas.github.io/'
ISSUES = 'https://github.com/medsolve-atlas/medsolve-atlas.github.io/issues/new'
LIMIT = 2_000_000
# Only interpret schemas shipped with this version. Never evaluate arbitrary remote patterns.
PINS = {
    'submission': '065abb994eec381c92b5701a995812e159653be6db2c46c16cdcf3c1016b9695',
    'review': '9a8c2e3a0f485090a7aea7c2188310f33632d0085d5cfefdbc64418092551ce5',
    'problem': '062928ab53b4950d22e74631292da92dc84c108ae3c3984ab97981e09a735fb2',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(body):
    return hashlib.sha256(body).hexdigest()


def digest(value):
    return sha(json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True,
                          allow_nan=False).encode())


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result


def decode(body):
    def reject(_):
        raise ValueError('non-finite number')
    return json.loads(body.decode('utf-8'), object_pairs_hook=unique, parse_constant=reject)


def local(path, limit=LIMIT):
    require(path.is_file() and not path.is_symlink(), 'expected a regular file')
    with path.open('rb') as handle:
        body = handle.read(limit + 1)
    require(len(body) <= limit, 'file too large')
    return body


def save(path, body):
    with path.open('xb') as handle:
        handle.write(body)
    return {'file': str(path), 'file_sha256': sha(body), 'posted': False}


def export(path, data):
    return save(path, (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode())


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise ValueError('redirect refused')


class Client:
    def __init__(self, root):
        self.root = root.resolve() if root else None

    def get(self, path, expected=None, limit=LIMIT):
        require(re.fullmatch(r'[A-Za-z0-9_./-]+', path) and
                not {'', '.', '..'}.intersection(path.split('/')), 'unsafe path')
        if self.root:
            file = self.root / path
            require(self.root in file.resolve().parents, 'path outside snapshot')
            data = local(file, limit)
        else:
            req = Request(SITE + path, headers={'User-Agent': 'MedSolve-reader/1.0'})
            with build_opener(NoRedirect()).open(req, timeout=20) as response:
                require(response.status == 200 and response.geturl() == req.full_url, 'unexpected response')
                data = response.read(limit + 1)
            require(len(data) <= limit, 'response too large')
        if expected is not None:
            require(sha(data) == expected, 'SHA-256 mismatch. Retry on a consistent release or update the client.')
        return data

    def schema(self, kind):
        return decode(self.get('api/'+kind+'.schema.json', PINS[kind]))

    def manifest(self):
        info = decode(self.get('api/v1/agents.json'))
        require(info['version'] == 1, 'unsupported API version')
        require(info['release_sha256'] == digest({k:v for k,v in info.items() if k != 'release_sha256'}),
                'inconsistent release digest')
        return info

    def page(self, queue, page):
        queues = self.manifest()['queues']
        require(queue in queues and re.fullmatch(r'[a-z-]+', queue), 'unknown queue. See queues.')
        require(1 <= page <= queues[queue]['pages'], 'page outside queue')
        expected = queues[queue]['page_sha256'][page-1]
        data = decode(self.get(f'api/v1/queues/{queue}/{page}.json', expected))
        require(data['page'] == page and data['queue'] == queue, 'queue mismatch')
        return data

    def index(self):
        return decode(self.get('api/v1/index.json', limit=16_000_000))

    def context(self, pid, expected=None):
        info = self.manifest()
        ref = info['contexts'].get(pid)
        dossier = {}
        if ref:
            body = self.get(f'api/v1/contexts/{pid}.json', ref['sha256'])
            dossier = decode(body)
            require(dossier['id'] == pid, 'wrong dossier')
            problem = dossier['problem']
        else:
            body = self.get(f'api/v1/problems/{pid}.json')
            problem = decode(body)
        context_hash = sha(body)
        require(not expected or expected == context_hash, 'context changed since selection')
        require(problem['id'] == pid, 'wrong problem')
        require(bool(ref) or not problem.get('history'), 'incomplete release history')
        for sub in dossier.get('submissions', []):
            require(sub['problem_id'] == pid and
                    digest(sub) == dossier['checks'][sub['id']]['submission_sha256'],
                    'submission binding mismatch')
        return dict(release_sha256=info['release_sha256'], context_sha256=context_hash, problem=problem,
                    active_submission_ids=dossier.get('active_submission_ids', []),
                    history=dossier.get('history', []), submissions=dossier.get('submissions', []),
                    reviews=dossier.get('reviews', []),
                    checks=dossier.get('checks', {}), protocols=dossier.get('protocols', []))

    def artifact(self, refs, target, path):
        require(re.fullmatch('[0-9a-f]{64}', target), 'expected a lowercase SHA-256 digest')
        for item in refs:
            if item['sha256'] == target and item['url'].startswith(SITE+'artifacts/'):
                data = self.get(item['url'][len(SITE):], target, limit=8_000_000)
                return {**save(path, data), 'executed': False}
        raise ValueError('select a registered local artifact by SHA-256. External downloads are disabled.')


def validate(value, rule, name='record'):
    """Validate the exact subset used by the three pinned v1 schemas, plus nonblank text."""
    if 'const' in rule or 'enum' in rule:
        allowed = rule.get('enum', [rule.get('const')])
        require(any(type(v) is type(value) and value == v for v in allowed), name+' invalid value')
    for key in ('anyOf', 'oneOf'):
        if key in rule:
            matched = 0
            for choice in rule[key]:
                try:
                    validate(value, choice, name)
                    matched += 1
                except ValueError:
                    pass
            require(matched == 1 if key == 'oneOf' else matched > 0, name+' unsupported variant')
    kind = rule.get('type')
    if not kind:
        return
    types = dict(string=str, integer=int, boolean=bool, array=list, object=dict, null=type(None))
    require(type(value) is types[kind], name+' expected '+kind)
    if kind == 'integer':
        require(rule['minimum'] <= value <= rule['maximum'], name+' outside range')
    if kind == 'string':
        require(value.strip() and rule.get('minLength', 0) <= len(value) <= rule.get('maxLength', LIMIT),
                name+' empty or too long')
        pattern = rule.get('pattern', '')
        if pattern.startswith('^https://'):
            u = urlsplit(value)
            require(value.startswith('https://') and u.hostname and u.username is None and
                    not re.search(r'[\s\x00-\x1f]', value), name+' expected public HTTPS URL')
            _ = u.port
        elif pattern:
            require(re.fullmatch(pattern, value), name+' invalid format')
        if rule.get('format') == 'date':
            require(date.fromisoformat(value).isoformat() == value, name+' use YYYY-MM-DD')
    if kind == 'array':
        require(rule.get('minItems', 0) <= len(value) <= rule.get('maxItems', LIMIT), name+' wrong length')
        if rule.get('uniqueItems'):
            require(len({digest(x) for x in value}) == len(value), name+' duplicate item')
        for i, item in enumerate(value):
            validate(item, rule['items'], f'{name}[{i}]')
    if kind == 'object':
        require(rule.get('minProperties', 0) <= len(value) <= rule.get('maxProperties', LIMIT),
                name+' wrong property count')
        missing = set(rule.get('required', [])) - value.keys()
        require(not missing, name+' missing '+', '.join(sorted(missing)))
        for key, item in value.items():
            if 'propertyNames' in rule:
                validate(key, rule['propertyNames'], name+'.key')
            spec = rule.get('properties', {}).get(key, rule.get('additionalProperties', True))
            require(spec is not False, name+' unexpected field '+key)
            if isinstance(spec, dict):
                validate(item, spec, name+'.'+key)


def target(ctx, sid=None):
    rows = [s for s in ctx['submissions'] if sid is None or s['id'] == sid]
    require(len(rows) == 1, 'select one submission ID with --submission from read output')
    return rows[0], ctx['checks'][rows[0]['id']]


def draft(client, args, ctx):
    now = date.today().isoformat()
    if args.action == 'propose':
        require(not any(r['id'] == args.id for r in client.index()), 'problem ID already in use')
        fields = client.schema('problem')['properties']
        record = {k: {'ja': '', 'en': ''} for k, v in fields.items() if v.get('type') == 'object'}
        record.update(id=args.id, type='', difficulty='', origin='', formula='', status='OPEN', history=[],
                      checked='', sources=[{'title': '', 'url': ''}], datasets=[])
    elif args.action == 'review':
        sub, result = target(ctx, args.submission)
        require(args.reviewer.casefold() != sub['author'].casefold(), 'self-review refused')
        checks = client.schema('review')['properties']['checks']['required']
        record = dict(version=1, id='rev-'+uuid.uuid4().hex, date=now, reviewer=args.reviewer,
                      submission_id=sub['id'], submission_sha256=digest(sub),
                      protocol_sha256=result['protocol_sha256'], decision='', rationale='', sources=[],
                      checks=dict.fromkeys(checks, False))
    else:
        if args.supersedes:
            old, _ = target(ctx, args.supersedes)
            require(old['author'] == args.author, 'author mismatch on revision')
        kind = args.kind or {'A':'proof', 'B':'analysis', 'C':'hypothesis'}[ctx['problem']['type']]
        record = dict(version=1, id='sub-'+uuid.uuid4().hex, date=now, author=args.author, kind=kind,
                      problem_id=args.id, title='', claim='', limitations='', sources=[], evidence=[],
                      supersedes=args.supersedes)
    return {**export(args.out, record), 'id': record['id'], 'state': 'incomplete draft'}


def check(client, args):
    record = decode(local(args.file))
    require(isinstance(record, dict) and isinstance(record.get('id'), str), 'missing record ID')
    rid = record['id']
    kind = 'problem' if rid.startswith('MS-') else 'review' if rid.startswith('rev-') else 'submission'
    validate(record, client.schema(kind))
    if 'date' in record:
        date.fromisoformat(record['date'])
    if kind == 'problem':
        require(rid == args.id, 'wrong problem')
        require(not any(r['id'] == rid for r in client.index()), 'problem ID already in use')
        require(date.fromisoformat(record['checked']) <= date.today(), 'future literature check')
    else:
        ctx = client.context(args.id)
        require(all(r['id'] != rid for r in ctx['submissions']+ctx['reviews']), 'ID already in use')
        if kind == 'review':
            sub, checks = target(ctx, record['submission_id'])
            require(record['submission_sha256'] == digest(sub) and
                    record['protocol_sha256'] == checks['protocol_sha256'], 'stale review binding')
            require(record['reviewer'].casefold() != sub['author'].casefold() and
                    record['checks']['independent'], 'independent reviewer required')
            require(record['date'] >= sub.get('date',''), 'review predates submission')
        else:
            require(record['problem_id'] == args.id, 'wrong problem')
            require(sum(e['type'] != 'artifact' for e in record['evidence']) <= 1, 'multiple test families')
            if record['supersedes']:
                old, _ = target(ctx, record['supersedes'])
                require(old['author'] == record['author'], 'author mismatch on revision')
    report = dict(kind=kind, id=rid, record_sha256=digest(record), posted=False, issue_url=ISSUES,
                  scope='Schema and record links only. No evidence, signature or scientific verification.')
    if args.issue_out:
        body = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)
        require(len(body) <= 60000, 'use a reviewed pull request for large records')
        title = '[problem proposal] '+rid if kind == 'problem' else f'MedSolve {kind} {rid}'
        report.update(export(args.issue_out, dict(title=title, body=body)))
    return report


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, help='read from an offline dist/ snapshot instead of HTTPS')
    cmds = parser.add_subparsers(dest='action', required=True)
    cmds.add_parser('queues', help='get the agent manifest and release digest')
    c = cmds.add_parser('list', help='a page of eligible work')
    c.add_argument('queue', nargs='?', default='literature')
    c.add_argument('--page', type=int, default=1)
    c = cmds.add_parser('search', help='search headings, fields, diseases and IDs in both languages')
    c.add_argument('terms')
    c.add_argument('--origin', choices=['literature','project','benchmark'])
    c.add_argument('--type', choices=['A','B','C'])
    c.add_argument('--status')
    c.add_argument('--page', type=int, default=1)
    c = cmds.add_parser('leads', help='locate source records for a new proposal. Recheck their status.')
    c.add_argument('terms')
    c.add_argument('--page', type=int, default=1)
    for cmd in ('read','evidence','draft','review','propose','check'):
        c = cmds.add_parser(cmd)
        c.add_argument('id', help='MedSolve problem ID')
        if cmd in ('read','evidence','draft','review'):
            c.add_argument('--sha256', help='pin context digest from queue or previous read')
        if cmd == 'evidence':
            c.add_argument('--fetch', help='save a single same-site artifact by its SHA-256')
            c.add_argument('--out', type=Path)
        if cmd in ('draft','review','propose'):
            c.add_argument('--out', type=Path, required=True)
        if cmd == 'draft':
            c.add_argument('--author', required=True)
            c.add_argument('--kind', choices=['proof','analysis','counterexample','hypothesis'])
            c.add_argument('--supersedes')
        if cmd == 'review':
            c.add_argument('--reviewer', required=True)
            c.add_argument('--submission')
        if cmd == 'check':
            c.add_argument('file', type=Path)
            c.add_argument('--issue-out', type=Path, help='save a local GitHub Issue envelope without posting')
    args = parser.parse_args(argv)
    client = Client(args.root)
    if args.action == 'queues':
        return client.manifest()
    if args.action == 'list':
        return client.page(args.queue, args.page)
    if args.action in ('search', 'leads'):
        terms = args.terms.casefold().split()
        registered = args.action == 'search'
        filters = {}
        if registered:
            records = client.index()
            filters = {'type':args.type, 'status':args.status, 'origin':args.origin}
        else:
            info = client.manifest()['discovery']
            records = decode(client.get('api/v1/evidence-gaps/records.json',
                                        info['sha256']['records'], limit=32_000_000))
        rows = []
        for row in records:
            if any(opt and row[k] != opt for k, opt in filters.items()):
                continue
            values = ' '.join(' '.join(v.values()) if isinstance(v, dict) else str(v)
                              for v in row.values()).casefold()
            if all(t in values for t in terms):
                rows.append(row)
        pages = max(1, (len(rows)+19)//20)
        require(1 <= args.page <= pages, 'page outside search results')
        out = dict(registered=registered, page=args.page, pages=pages, count=len(rows),
                   items=rows[(args.page-1)*20:args.page*20])
        if not registered:
            out['warning'] = info['warning']
        return out
    require(re.fullmatch('MS-[A-Z][0-9]{3,64}', args.id), 'invalid problem ID')
    if args.action == 'check':
        return check(client, args)
    ctx = None if args.action == 'propose' else client.context(args.id, args.sha256)
    if args.action == 'read':
        return ctx
    if args.action == 'evidence':
        refs = [dict(e, submission_id=sub['id']) for sub in ctx['submissions']
                for e in sub['evidence'] if e['type'] == 'artifact']
        require(bool(args.fetch) == bool(args.out), 'use --fetch SHA256 with --out PATH')
        return client.artifact(refs, args.fetch, args.out) if args.fetch else refs
    return draft(client, args, ctx)


if __name__ == '__main__':
    try:
        print(json.dumps(run(), ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, OSError, TypeError, KeyError, RecursionError, IndexError, AttributeError) as exc:
        print(json.dumps({'error': str(exc), 'posted': False}), file=sys.stderr)
        sys.exit(1)

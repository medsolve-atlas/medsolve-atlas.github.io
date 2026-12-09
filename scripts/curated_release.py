"""Prepare a reviewed batch in a disposable Git checkout. No network or push."""
from datetime import date, timedelta
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import sys

import admit_literature as gate
from verify import ROOT, read, MAX_REGISTRY, write_json

WEB = ROOT / "dist"
LIMIT = 44000
BATCH = 8
ALLOWED = {"dist/data/problems.json", "dist/data/statuses.json", "dist/data/browse.json",
           "dist/data/formulas.json", "dist/api/v1/index.json", "dist/api/v1/manifest.json",
           "dist/api/v1/agents.json", "dist/docs/release-tests.json", "dist/downloads/medsolve-source.zip"}


def eligible(path, today):
    gate.verify_existing(ROOT, today)
    gate.check(path.stat().st_size <= LIMIT, "oversized batch")
    batch = gate.load(path)
    batch = batch if isinstance(batch, list) else [batch]
    gate.check(1 <= len(batch) <= BATCH, "invalid batch size")
    known = gate.gate.known_problems()
    fresh, ids = [], set()
    for packet in batch:
        p = packet["problem"]
        pid = p["id"]
        gate.check(re.fullmatch("MS-L[0-9]{3,12}", pid) and pid not in ids, "invalid or repeated ID")
        ids.add(pid)
        if pid in known:
            receipt = read(ROOT / "provenance/ai-curation" / (pid+".json"))
            gate.check(packet == {"problem": known[pid], **receipt}, "conflicting ID or receipt")
            continue
        checked = date.fromisoformat(p["checked"])
        gate.check(today - timedelta(days=1) <= checked <= today, "recheck stale packet")
        gate.inspect(packet, checked, known)
        fresh.append(packet)
        known[pid] = p
    return fresh


def old_map():
    return {p['id']: p for p in read(WEB/'data/problems.json', MAX_REGISTRY)}


def assert_records(old, now, ids):
    gate.check(set(now) == set(old) | ids and not set(old) & ids, 'unexpected registry change')
    gate.check(all(old[k] == now[k] for k in old), 'previous record changed')
    for pid in ids:
        p = now[pid]
        gate.check(p["status"] == "OPEN" and p["origin"] == "literature" and p["history"] == []
                   and p["curationUrl"] == "api/v1/curation/"+pid+".json", 'bad projection')


def git(*args):
    return subprocess.check_output(['git',*args], cwd=ROOT).decode()


def assert_paths(ids):
    allowed = set(ALLOWED)
    for pid in ids:
        for prefix in ("catalog/", "provenance/ai-curation/", "dist/api/v1/curation/", "dist/api/v1/problems/"):
            allowed.add(prefix + pid + ".json")
    changed = (git("diff", "--name-only", "-z", "HEAD") + git("ls-files", "--others", "--exclude-standard", "-z")).split("\0")
    for path in filter(bool, changed):
        gate.check((path in allowed or re.fullmatch(r'dist/api/v1/queues/(proof|literature|all)/[1-9][0-9]*\.json',path))
                   and (ROOT/path).is_file() and not (ROOT/path).is_symlink(), "unexpected changes outside catalog")
    gate.check(not any(p.is_symlink() for p in WEB.rglob('*')), "unsafe site file")
    gate.check(sum(f.stat().st_size for f in WEB.rglob('*') if f.is_file()) < 950000000, "site size hold")


def generate(batch, today):
    gate.check(not git("status","--porcelain"), "clean source checkout required")
    old = old_map()
    ids = {x['problem']['id'] for x in batch}
    formulas = read(WEB/'data/formulas.json', MAX_REGISTRY)
    for packet in batch:
        gate.append(ROOT,packet['problem']['id'],packet)
    gate.verify_existing(ROOT, today)
    def run(*args):
        subprocess.run([sys.executable,*args], cwd=ROOT, check=True, timeout=180)
    run("scripts/build.py","--date",today.isoformat())
    now = old_map()
    assert_records(old, now, ids)
    # Keep existing formula renderings byte-for-byte on changes in Pandoc releases.
    rendered = read(WEB/'data/formulas.json', MAX_REGISTRY)
    gate.check(set(formulas) == set(old) and set(rendered) == set(now), "formula coverage")
    write_json(WEB/'data/formulas.json', {k:formulas.get(k, v) for k,v in rendered.items()})
    for packet in batch:
        pid=packet['problem']['id']
        receipt=read(WEB/now[pid]['curationUrl'])
        gate.check(receipt == {k:packet[k] for k in ('audit','review')},'mismatched public receipt')
    run('scripts/test_release.py')
    counts=read(WEB/'docs/release-tests.json')['counts']
    gate.check(set(counts)=={'passed'} and counts['passed'] >= 100, 'tests incomplete')
    run('scripts/package_source.py')
    assert_paths(ids)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--date',required=True,type=date.fromisoformat)
    ap.add_argument('--build',action='store_true')
    args=ap.parse_args()
    try:
        batch=eligible(args.file,args.date)
        if batch and args.build:
            generate(batch,args.date)
        print(json.dumps({"new":[x['problem']['id'] for x in batch],"build":bool(batch and args.build)}))
        if os.getenv('GITHUB_OUTPUT'):
            with open(os.environ['GITHUB_OUTPUT'],'a') as stream:
                print('new='+('true' if batch else 'false'),file=stream)
        return 0
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError,OSError,subprocess.SubprocessError) as exc:
        print('Hold: '+ (str(exc) if isinstance(exc,gate.Hold) else 'input, build or release check failed'))
        return 1

if __name__=='__main__':
    sys.exit(main())

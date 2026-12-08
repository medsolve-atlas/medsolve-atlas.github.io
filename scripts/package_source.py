#!/usr/bin/env python3
"""Create a deterministic, runnable source distribution including generated assets."""
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[1]
ALLOWED_DIRS={'catalog','provenance','dist','protocols','scripts','tests','reviews','submissions','trust','evidence','registrations'}
ALLOWED_FILES={'README.md','LICENSE','AGENTS.md','SKILL.md','.gitignore','SECURITY.md'}

def files():
    for f in sorted(ROOT.rglob('*')):
        r=f.relative_to(ROOT)
        if not f.is_file() or f.is_symlink() or (r.parts[0] not in ALLOWED_DIRS and r.as_posix() not in ALLOWED_FILES):
            continue
        if '__pycache__' in r.parts or r.parts[:2]==('dist','downloads') or f.suffix in {'.pyc','.pem','.key'}:
            continue
        yield r,f

if __name__=='__main__':
    out=ROOT/'dist/downloads/medsolve-source.zip'; out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for path,f in files():
            entry=zipfile.ZipInfo('medsolve/'+path.as_posix(),(2026,1,1,0,0,0))
            entry.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(entry,f.read_bytes())
    print(out.name,out.stat().st_size)

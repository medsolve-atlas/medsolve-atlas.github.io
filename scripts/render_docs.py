"""Render the bundled Markdown for mobile browsers. No remote fonts or runtime."""
from html import escape
from pathlib import Path
import subprocess

WEB=Path(__file__).resolve().parents[1]/'dist'
for md in sorted([*(WEB/'docs').glob('*.md'),*(WEB/'api').glob('*.md')]):
    title=md.read_text().splitlines()[0].lstrip('# ').strip()
    html=subprocess.run(['pandoc','-f','gfm','-t','html5',str(md)],check=True,text=True,capture_output=True).stdout
    md.with_suffix('.html').write_text(f'<!DOCTYPE html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)} · MedSolve</title><link rel="stylesheet" href="../docs/reader.css"><body><nav><a href="../index.html">MedSolve</a>　/　<a href="{md.name}">Markdown</a></nav><main>{html}</main></body></html>\n')

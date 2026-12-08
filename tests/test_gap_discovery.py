"""Ensure the source index stays traceable and separate from adjudicated research."""
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import unittest

DIST=Path(__file__).resolve().parents[1]/'dist'

class Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags={}
    def handle_starttag(self,tag,attrs):
        item=dict(attrs)
        if tag=='meta':
            k=item.get('name') or item.get('property')
            if k:self.tags.setdefault(k,[]).append(item.get('content'))

class Discovery(unittest.TestCase):
    def test_index_and_provenance(self):
        path=DIST/'api/v1/evidence-gaps'
        records=json.loads((path/'records.json').read_text())
        manifest=json.loads((path/'manifest.json').read_text())
        counts=Counter(x['source'] for x in records)
        self.assertEqual(manifest['records'],len(records))
        self.assertEqual(manifest['sources'],dict(counts))
        ids={x['id'] for x in records}
        self.assertEqual(len(ids),len(records))
        self.assertFalse(any(x.startswith('MS-') for x in ids))
        self.assertEqual(set(counts),{'SBU','SBU archive','DUETs'})
        for r in records:
            self.assertLessEqual(r['date'],manifest['as_of'])
            if r['source']=='DUETs':
                self.assertLessEqual(r['date'],'2016-03-10')
                self.assertEqual(r['need'],'archive')
            else:
                self.assertTrue(r['url'].startswith(('https://www.sbu.se/sv/publikationer/','https://www.sbu.se/en/publications/')))
        profiles=json.loads((path/'pico.json').read_text())
        self.assertTrue(set(profiles)<=ids)
        self.assertTrue(all(not i.startswith('DUETS-') for i in profiles))
    def test_social_metadata(self):
        parser=Head();parser.feed((DIST/'index.html').read_text())
        self.assertEqual(parser.tags['twitter:card'],['summary_large_image'])
        self.assertEqual(parser.tags['twitter:image'],parser.tags['og:image'])
        base='https://medsolve-atlas.github.io/'
        url,=parser.tags['og:image']
        self.assertTrue(url.startswith(base))
        image=(DIST/url[len(base):]).read_bytes()
        self.assertEqual(image[:8],b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II',image[16:24]),(1200,600))

#!/usr/bin/env python3
"""Prepare a finite certificate from a participant's own transcription of Bisgaard et al., Tables 2 and 4."""
import hashlib
import importlib.util
import itertools
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def read_input(path):
    spec=importlib.util.spec_from_file_location('registered_table_reader',ROOT/'dist/docs/check-audiograms.py')
    reader=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    rows=reader.read_curves(path)
    masks=[sum(1<<i for i,(x,y) in enumerate(zip(left,right)) if abs(x-y)>20) for left,right in itertools.combinations(rows,2)]
    return reader.enumerate_subsets(rows),masks

def certificate(path):
    result,masks=read_input(path)
    protocol=json.loads((ROOT/'protocols/MS-E001.json').read_bytes())
    if result['input_sha256']!=protocol['table_sha256'] or masks!=protocol['pair_separation_masks']:
        raise ValueError('transcription or derived masks differ from the registered input')
    return [{'type':'finite_erasure_cover','table_sha256':result['input_sha256'],'witness_hz':result['example_hz'],
             'minimum':result['optimum'],'feasible_counts':result['feasible_by_size']}]

if __name__=='__main__':
    if len(sys.argv)!=2:
        sys.exit('Usage: python3 scripts/prepare_audiogram_proof.py LOCAL_TABLE_JSON')
    print(json.dumps(certificate(Path(sys.argv[1])),indent=2))

#!/usr/bin/env python3
"""Run project regression tests and write a machine-readable, repeatable report."""
from collections import Counter
import io
import json
from pathlib import Path
import platform
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
class Recorded(unittest.TextTestResult):
    def __init__(self, *args):
        super().__init__(*args); self.checks=[]
    def addSuccess(self, test):
        self.checks.append({'test':test.id(), 'status':'passed'});super().addSuccess(test)
    def addSkip(self, test, reason):
        self.checks.append({'test':test.id(), 'status':'skipped','reason':reason});super().addSkip(test,reason)
    def addFailure(self, test, err):
        self.checks.append({'test':test.id(),'status':'failed'});super().addFailure(test,err)
    def addError(self, test, err):
        self.checks.append({'test':test.id(),'status':'error'});super().addError(test,err)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'))
    result=unittest.TextTestRunner(resultclass=Recorded,verbosity=1).run(suite)
    if not result.wasSuccessful():sys.exit(1)
    manifest=json.loads((ROOT/'dist/api/v1/manifest.json').read_text())
    out={'release_date':manifest['as_of'],'python':platform.python_version(),'platform':platform.system(),'counts':dict(Counter(c['status'] for c in result.checks)),'checks':sorted(result.checks,key=lambda c:c['test'])}
    (ROOT/'dist/docs/release-tests.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out['counts']))

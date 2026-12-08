import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import import_issue as intake

class ModeratedIntake(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        root=Path(self.temp.name); self.base=root
        for rel in ['dist/data/problems.json','trust/actors.json']:
            dest=root/rel; dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy(intake.ROOT/rel,dest)
        actors_file=root/'trust/actors.json'
        actors=json.loads(actors_file.read_text())
        actors['Codex']['intake_account']='qa-fixture-user'
        actors_file.write_text(json.dumps(actors))
        self.sub=json.loads((intake.ROOT/'submissions/sub-8445b2215f455e4db291b16e1070f6a1.json').read_text())
        self.url='https://github.com/'+intake.REPO+'/issues/2'
        self.root_patch=patch.object(intake,'ROOT',root);self.root_patch.start();self.addCleanup(self.root_patch.stop)
    def receipt(self,login='qa-fixture-user'):
        return SimpleNamespace(stdout=json.dumps({'body':'```json\n'+json.dumps(self.sub)+'\n```','author':{'login':login},'url':self.url}))
    def run_import(self,receipt):
        with patch.object(intake.subprocess,'run',return_value=receipt):
            return intake.import_issue(2,'qa-fixture-user','Codex')
    def test_idempotent_receipt(self):
        self.assertEqual(self.run_import(self.receipt()),self.run_import(self.receipt()))
        self.assertEqual(len(list((self.base/'submissions').glob('*.json'))),1)
    def test_mismatched_identity(self):
        with self.assertRaises(ValueError):self.run_import(self.receipt('another-account'))
    def test_changed_immutable_issue(self):
        self.run_import(self.receipt());self.sub['title']='Changed claim title'
        with self.assertRaises(ValueError):self.run_import(self.receipt())

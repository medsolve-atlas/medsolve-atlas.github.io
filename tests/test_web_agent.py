"""End-to-end checks of the one-file client against local static release data only."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

WEB = Path(__file__).resolve().parents[1]/'dist'
spec = importlib.util.spec_from_file_location('web_agent', WEB/'agent.py')
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


class AgentReader(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        guard = patch.object(app, 'build_opener', side_effect=AssertionError('offline network access'))
        guard.start()
        self.addCleanup(guard.stop)

    def call(self, *args):
        return app.run(['--root',str(WEB), *map(str,args)])

    def test_bounded_discovery_and_pins(self):
        info = self.call('queues')
        self.assertEqual(info['counts']['problems'],info['queues']['all']['count'])
        page = self.call('list','literature')
        self.assertLessEqual(len(page['items']),20)
        item = page['items'][0]
        ctx = self.call('read', item['id'], '--sha256',item['sha256'])
        self.assertEqual(ctx['problem']['origin'],'literature')
        self.assertEqual(ctx['problem']['status'],'OPEN')
        with self.assertRaises(ValueError):
            self.call('read',item['id'],'--sha256','0'*64)
        with self.assertRaises(ValueError):
            self.call('list','literature','--page','0')
        self.assertTrue(self.call('search','がん')['registered'])
        self.assertFalse(self.call('leads','dementia')['registered'])

    def test_evidence_and_no_overwrites(self):
        item = self.call('evidence','MS-O001')[0]
        output = self.tmp/'artifact'
        result = self.call('evidence','MS-O001','--fetch',item['sha256'],'--out',output)
        self.assertFalse(result['executed'])
        self.assertEqual(app.sha(output.read_bytes()),item['sha256'])
        with self.assertRaises(FileExistsError):
            self.call('evidence','MS-O001','--fetch',item['sha256'],'--out',output)
        with self.assertRaises(ValueError):
            self.call('evidence','MS-O001','--fetch','0'*64,'--out',self.tmp/'missing')
        with self.assertRaises(ValueError):
            app.Client(WEB).artifact([dict(item,url='https://other.example/artifacts/a')],item['sha256'],output)

    def test_review_is_unattested_and_bound_to_prior_work(self):
        ctx = self.call('read','MS-O001')
        sid = ctx['active_submission_ids'][0]
        options = ['review','MS-O001','--submission',sid,'--out',self.tmp/'review.json']
        with self.assertRaises(ValueError):
            self.call(*options,'--reviewer','cOdEx')
        self.call(*options,'--reviewer','test-fixture')
        file = self.tmp/'review.json'
        record = json.loads(file.read_bytes())
        self.assertFalse(any(record['checks'].values()))
        record.update(rationale='Local test only', decision='under_review', sources=['https://example.org'])
        file.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            self.call('check','MS-O001',file)
        record['checks']['independent'] = True
        file.write_text(json.dumps(record))
        self.assertFalse(self.call('check','MS-O001',file)['posted'])
        record['submission_sha256'] = '0'*64
        file.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            self.call('check','MS-O001',file)

    def test_submission_handoff_and_private_credentials(self):
        file, out = self.tmp/'submission.json', self.tmp/'issue.json'
        self.call('draft','MS-O001','--author','test-fixture','--out',file)
        with self.assertRaises(ValueError):
            self.call('check','MS-O001',file)
        record = json.loads(file.read_bytes())
        record.update(title='Test',claim='Local test',limitations='Fixture',sources=['https://example.org'])
        file.write_text(json.dumps(record))
        result = self.call('check','MS-O001',file,'--issue-out',out)
        self.assertFalse(result['posted'])
        self.assertEqual(json.loads(json.loads(out.read_bytes())['body']),record)
        record['sources'] = ['https://user:password@example.org/']
        file.write_text(json.dumps(record))
        with self.assertRaises(ValueError):
            self.call('check','MS-O001',file)

    def test_new_problem_and_id_conflict(self):
        file = self.tmp/'proposal.json'
        with self.assertRaises(ValueError):
            self.call('propose','MS-O001','--out',file)
        pid = 'MS-Z9988776655'
        self.call('propose',pid,'--out',file)
        draft = json.loads(file.read_bytes())
        self.assertEqual(draft['checked'],'')
        with self.assertRaises(ValueError):
            self.call('check',pid,file)
        example = self.call('read','MS-O001')['problem']
        record = {k:example[k] for k in draft}
        record.update(id=pid,status='OPEN',history=[])
        file.write_text(json.dumps(record))
        output = self.tmp/'issue.json'
        self.call('check',pid,file,'--issue-out',output)
        self.assertEqual(json.loads(output.read_bytes())['title'],'[problem proposal] '+pid)

    def test_path_redirect_and_json_rejections(self):
        for path in ('../secrets','/etc/passwd','x/../x','x?query','https://example.org/'):
            with self.assertRaises(ValueError):
                app.Client(WEB).get(path)
        with self.assertRaises(ValueError):
            app.NoRedirect().redirect_request()
        for body in (b'{"a":1,"a":2}',b'NaN'):
            with self.assertRaises(ValueError):
                app.decode(body)
        with self.assertRaises(ValueError):
            self.call('read','MS-O001/..')


if __name__ == '__main__':
    unittest.main()

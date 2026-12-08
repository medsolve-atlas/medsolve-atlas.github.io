"""Reproduce the MS-O001 interval and protect the original partial-protocol review binding."""
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import verify as v


class JointRadiusInterval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.catalog = {'MS-O001': {'type': 'A'}}
        for name in ('MS-O001.json', 'MS-O001.exact.json'):
            v.write_json(self.root/'protocols'/name, v.read(v.ROOT/'protocols'/name))
        self.old = v.read(v.ROOT/'submissions/sub-2bb01ebd94fc4df985304ea9eb88a3b6.json')
        self.ev = {'type': 'dual_jsr_interval', 'left_weights': ['173205081', '100000000'],
                   'lower': '84641016/100000000', 'upper': '84641017/100000000'}
        self.sub = {**self.old, 'id': 'sub-jsrfixture', 'evidence': [self.ev]}
        self.review = {'decision': 'solved', 'checks': {k: True for k in v.CHECKS}}

    def assess(self, sub):
        return v.assess(sub, self.catalog, self.root)

    def test_old_receipt_and_review_binding_stay_valid(self):
        result = self.assess(self.old)
        self.assertEqual(result['protocol_sha256'], 'a712a52f4d91d4cf87213a617d7fe96e44f4d903a9f50c2a682cce1716ae876e')
        self.assertEqual(result['submission_sha256'], 'edb5914dccbd2212ee18226411a4e56ff2d41ddb1f0cb4a229a28412d5018703')
        self.assertTrue(result['deterministic_check']['passed'])
        self.assertEqual(result['deterministic_check']['upper_bound'], '9/10')
        self.assertTrue(result['cap_partial'])
        self.assertFalse(result['allow_solved'])
        review = dict(self.review, version=1, id='rev-jsrfixture', reviewer='Fixture',
                      submission_id=self.old['id'], submission_sha256=result['submission_sha256'],
                      protocol_sha256=result['protocol_sha256'], date=self.old['date'],
                      rationale='Synthetic regression fixture', sources=self.old['sources'])
        v.check_review(review, self.old, result)
        exact = self.assess(self.sub)
        with self.assertRaises(v.Invalid):
            v.check_review({**review, 'submission_id': self.sub['id'], 'submission_sha256': exact['submission_sha256']}, self.sub, exact)

    def test_interval_residuals_and_review_gate(self):
        result = self.assess(self.sub)
        check = result['deterministic_check']
        self.assertTrue(check['passed'])
        self.assertEqual(check['width'], '1/100000000')
        self.assertEqual(check['lower_characteristic_value'], '-163871/156250000000000')
        self.assertEqual(check['left_residuals'], [
            ['155407377/100000000', '4/5'], ['330127180407377/100000000', '5358987/4']])
        self.assertEqual(Fraction(check['lower_bound']), Fraction(self.ev['lower']))
        self.assertEqual(Fraction(check['upper_bound']), Fraction(self.ev['upper']))
        self.assertTrue(result['allow_solved'])
        self.assertFalse(result['cap_partial'])
        self.assertEqual(v.decision(self.sub, result, [], 'A'), ('SUBMITTED', 0))
        a = (self.review, 'group A')
        b = (self.review, 'group B')
        self.assertEqual(v.decision(self.sub, result, [a, a], 'A'), ('UNDER REVIEW', 0))
        self.assertEqual(v.decision(self.sub, result, [a, b], 'A'), ('SOLVED', 5))
        for key in ('reproduced', 'scope', 'independent'):
            incomplete = {**self.review, 'checks': {**self.review['checks'], key: False}}
            self.assertEqual(v.decision(self.sub, result, [a, (incomplete, 'group B')], 'A'), ('UNDER REVIEW', 0))

    def test_rejected_enclosures_earn_no_credit(self):
        for change in ({'lower': self.ev['upper'], 'upper': self.ev['lower']},
                       {'lower': '4/5'}, {'upper': '1'}, {'left_weights': ['1','2']},
                       {'lower': '84641017/100000000', 'upper': '84641018/100000000'}):
            with self.subTest(change=change):
                sub = {**self.sub, 'evidence': [{**self.ev, **change}]}
                result = self.assess(sub)
                self.assertFalse(result['deterministic_check']['passed'])
                for claim in ('solved', 'verified', 'partial'):
                    pair = [({**self.review, 'decision': claim}, group) for group in ('one','two')]
                    self.assertEqual(v.decision(sub, result, pair, 'A'), ('UNDER REVIEW', 0))

    def test_model_binding_and_positive_weight(self):
        with self.assertRaises(v.Invalid):
            self.assess({**self.sub, 'evidence': [{**self.ev, 'left_weights': ['0', '1']}]})
        with self.assertRaises(v.Invalid):
            self.assess({**self.sub, 'kind': 'analysis'})
        sidecar = self.root/'protocols/MS-O001.exact.json'
        protocol = v.read(sidecar)
        protocol['matrices'][0][0][0] = '1'
        v.write_json(sidecar, protocol)
        with self.assertRaises(v.Invalid):
            self.assess(self.sub)
        base = self.root/'protocols/MS-O001.json'
        changed = v.read(base)
        changed['matrices'] = protocol['matrices']
        v.write_json(base, changed)
        with self.assertRaises(v.Invalid):
            self.assess(self.sub)


if __name__ == '__main__':
    unittest.main()

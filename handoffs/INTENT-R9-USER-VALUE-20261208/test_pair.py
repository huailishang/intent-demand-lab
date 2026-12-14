"""Synthetic engineering fixtures only. No actual participant observations."""
import json,tempfile,unittest
from pathlib import Path
from pair_trial import compare
class PairChecks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.m=Path(self.tmp.name)/'m';self.j=Path(self.tmp.name)/'j'
    def fixture(self,p,mode,kind='participant',pair='fixture',case='synthetic contract test',order=None,consent='explicit_local_trial',complete=True):
        rows=[{'type':'start','mode':mode,'kind':kind,'pair':pair,'case':case,'order':order or ('first' if mode=='manual' else 'second'),'consent':consent}]
        if mode=='joint':rows.append({'type':'terminal','state':{'route':'self_service'}})
        if complete:rows.append({'type':'outcome','seconds':10 if mode=='manual' else 8,'self_report':{'repeat_confirmations':1,'irrelevant_questions':None,'key_omissions':0,'rework':0,'decision':'fixture only'}})
        p.write_text('\n'.join(json.dumps(r) for r in rows),encoding='utf8')
    def test_valid_fixture_is_observation_only(self):
        self.fixture(self.m,'manual');self.fixture(self.j,'joint')
        r=compare(self.m,self.j);self.assertEqual(r['status'],'OBSERVATION_ONLY_PENDING_EVALUATOR')
        self.assertEqual(r['manual_minus_joint']['seconds'],2);self.assertIsNone(r['manual_minus_joint']['irrelevant_questions'])
    def test_mismatch(self):
        self.fixture(self.m,'manual');self.fixture(self.j,'joint',case='different')
        with self.assertRaises(ValueError):compare(self.m,self.j)
    def test_synthetic_rejected(self):
        self.fixture(self.m,'manual',kind='synthetic');self.fixture(self.j,'joint',kind='synthetic')
        with self.assertRaises(ValueError):compare(self.m,self.j)
    def test_incomplete_rejected(self):
        self.fixture(self.m,'manual');self.fixture(self.j,'joint',complete=False)
        with self.assertRaises(ValueError):compare(self.m,self.j)
    def test_consent_rejected(self):
        self.fixture(self.m,'manual');self.fixture(self.j,'joint',consent=None)
        with self.assertRaises(ValueError):compare(self.m,self.j)
    def test_same_order_rejected(self):
        self.fixture(self.m,'manual');self.fixture(self.j,'joint',order='first')
        with self.assertRaises(ValueError):compare(self.m,self.j)
if __name__=='__main__':unittest.main(verbosity=2)

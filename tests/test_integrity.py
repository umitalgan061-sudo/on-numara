import unittest,tempfile,pathlib,json
from engine import *
from research_integrity import *
class IntegrityTests(unittest.TestCase):
 def test_coverage_no_fake_denominator(self):
    c=connect(':memory:');seed(c);cv=coverage(draws(c));self.assertIsNone(cv[0]['expected_nominal']);self.assertEqual(sum(r['found'] for r in cv),13);c.close()
 def test_memory_idempotent(self):
    c=connect(':memory:');seed(c);a=analysis(descriptive(c));self.assertEqual(a,analysis(descriptive(c)));self.assertEqual(len(research_memory(c,a)),1);self.assertEqual(len(research_memory(c,a)),1);self.assertEqual(model_gate(draws(c))['trained'],False);c.close()
 def test_release_guard(self):
    c=connect(':memory:');seed(c);s={'draws':draws(c),'pool':{'summary':{'size':37,'minimum':5,'maximum':41}}};self.assertTrue(release_guard(s,s))
    with self.assertRaises(ValueError):release_guard(s,dict(s,draws=s['draws'][1:]))
    c.close()
 def test_conflict_numbers_hidden(self):
    c=connect(':memory:');ingest(c,'2025-01-01',1,list(range(1,23)),'x','official_direct');ingest(c,'2025-01-02',1,list(range(1,23)),'x','official_direct');self.assertTrue(all(r['numbers']==[] for r in draws(c)));c.close()
 def test_hash(self):
    c=connect(':memory:');seed(c);self.assertEqual(len(evidence(c)),26);self.assertEqual(len(evidence(c)[0]['observation_sha256']),64);c.close()

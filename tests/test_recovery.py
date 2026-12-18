import unittest
from engine import connect,draws,eligible,seed
from archive_recovery import parse_month,load_historical
from research_integrity import model_gate
class RecoveryTests(unittest.TestCase):
 def test_import_real_staged_facts(self):
    c=connect(':memory:');seed(c);a=load_historical(c);load_historical(c)
    self.assertGreaterEqual(a['rows'],21);self.assertEqual([r['number'] for r in draws(c) if r['day'].startswith('2002-')],list(range(1,22)));self.assertEqual(len(draws(c)),13+a['rows']);self.assertEqual(draws(c)[0]['day'],'2002-08-12');self.assertEqual(len(eligible(c)),0);c.close()
 def test_parse_month_fixture(self):
    html='<article><a>12 Ağustos 2002 Çekiliş 1</a><p>10 bilen: 3 kolon · 23.107,15 ₺</p><ul>'+''.join(f'<li>{n}</li>' for n in range(1,23))+'</ul><a>İkramiyeler</a></article>'
    a=parse_month(html,2002,8,'https://example.test')
    self.assertEqual(len(a),1);self.assertEqual(a[0]['nums'],list(range(1,23)))
 def test_bad_layout(self):
    with self.assertRaises(ValueError):parse_month('<p>12 Ağustos 2002 Çekiliş 1</p> 5 6 İkramiyeler',2002,8,'https://example.test')
 def test_model_gate(self):
    a=model_gate([]);self.assertFalse(a['trained']);self.assertEqual(a['final_test'],0)

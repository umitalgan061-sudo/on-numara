import unittest
from source_evidence import parse_archive, compare

class EvidenceTests(unittest.TestCase):
    def html(self, rows, year=2002):
        def tr(cells): return '<tr>'+''.join('<td>'+str(x)+'</td>' for x in cells)+'</tr>'
        return f'<h2>{year}</h2><table>'+tr(['Hft']+[f'T{i}' for i in range(1,23)])+''.join(tr(r) for r in rows)+'</table>'

    def test_parse_and_match_does_not_verify(self):
        nums=list(range(1,23))
        rows,rejected=parse_archive(self.html([[1]+nums,[2]+list(range(2,24)),[3]+[1]*22]))
        self.assertEqual((len(rows),rejected),(2,1))
        state={'draws':[{'day':'2002-08-12','number':1,'numbers':nums,'status':'SINGLE_SOURCE'}]}
        result=compare(rows,state)
        self.assertEqual(result['counts'],{'NUMBERS_MATCH_DATE_UNCHECKED':1,'UNDATED_ARCHIVE_ONLY':1})
        self.assertEqual(result['promoted'],0)
        self.assertFalse(result['date_verified'])
        self.assertEqual(state['draws'][0]['status'],'SINGLE_SOURCE')

    def test_duplicate_and_conflict(self):
        nums=list(range(1,23)); other=list(range(2,24))
        rows,_=parse_archive(self.html([[1]+nums,[1]+other,[2]+other,[3]+nums]))
        result=compare(rows,{'draws':[
            {'day':'2002-08-12','number':1,'numbers':nums,'status':'SINGLE_SOURCE'},
            {'day':'2002-08-19','number':2,'numbers':nums,'status':'SINGLE_SOURCE'},
            {'day':'2002-08-26','number':3,'numbers':[],'status':'CONFLICTED'}]})
        self.assertEqual(result['counts'],{'AMBIGUOUS_ID':1,'NUMBERS_DIFFER':1,'LOCAL_CONFLICT':1})

    def test_reject_wrong_layout(self):
        with self.assertRaises(ValueError): parse_archive('<h2>2002</h2><table><tr><td>1</td></tr></table>')

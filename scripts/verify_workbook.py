"""Check generated workbook row identities, statuses and all numbers against JSON."""
import sys, pathlib,json,zipfile,xml.etree.ElementTree as ET
def check(path,state):
    ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        workbook=ET.fromstring(z.read('xl/workbook.xml'))
        sheets=workbook.findall('.//m:sheet',ns); names=[x.attrib['name'] for x in sheets]
        assert len(names)>=36
        index=names.index('Tum_Cekilisler')+1
        strings=ET.fromstring(z.read('xl/sharedStrings.xml'))
        ss=[''.join(t.text or '' for t in si.findall('.//m:t',ns)) for si in strings.findall('m:si',ns)]
        root=ET.fromstring(z.read(f'xl/worksheets/sheet{index}.xml'))
        actual=[]
        for row in root.findall('.//m:sheetData/m:row',ns)[1:]:
            cells={}
            for cell in row.findall('m:c',ns):
                v=cell.find('m:v',ns)
                if v is None:continue
                col=''.join(c for c in cell.attrib['r'] if c.isalpha())
                cells[col]=ss[int(v.text)] if cell.attrib.get('t')=='s' else int(float(v.text))
            nums=[cells[chr(68+i)] for i in range(22) if chr(68+i) in cells]
            actual.append((cells['A'],cells.get('B'),cells['C'],nums))
        expected=[(r['day'],r['number'],r['status'],r['numbers']) for r in state['draws']]
        assert actual==expected, 'Excel archive mismatch'
        return len(names)
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'public')
    state=json.loads((p/'state.json').read_text(encoding='utf8'))
    print('Workbook verified:',check(p/'On_Numara_Master_Database.xlsx',state),'sheets',len(state['draws']),'draws')

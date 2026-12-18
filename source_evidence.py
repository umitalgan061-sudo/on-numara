"""Review-only cross-source audit. Number agreement is not proof of independence."""
import argparse, collections, datetime, hashlib, json, pathlib, re, urllib.parse, urllib.request, urllib.robotparser, urllib.error
from html.parser import HTMLParser

SOURCE = 'https://lotobil.com/On-Numara-Butun-Sonuc-Listesi'
AGENT = 'OnNumaraResearch/0.4'
MAX_BYTES = 8_000_000

class ArchiveTable(HTMLParser):
    """Read only explicit year labels and rows from Hft/T1..T22 tables."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.year = None
        self.in_row = False
        self.cell = None
        self.cells = []
        self.active = False
        self.rows = []
        self.rejected = 0
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script','style'): self.hidden += 1
        if self.hidden: return
        if tag == 'table': self.active = False
        if tag == 'tr':
            self.in_row = True
            self.cells = []
        if self.in_row and tag in ('td','th'): self.cell = []

    def handle_data(self, data):
        if self.hidden: return
        if self.cell is not None:
            self.cell.append(data)
        elif not self.in_row and re.fullmatch(r'20[0-9]{2}', data.strip()):
            self.year = int(data.strip())
            self.active = False

    def handle_endtag(self, tag):
        if tag in ('script','style'):
            self.hidden = max(0, self.hidden-1)
            return
        if self.hidden: return
        if tag in ('td','th') and self.cell is not None:
            self.cells.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr' and self.in_row:
            self.in_row = False
            cells = self.cells
            if len(cells)==1 and re.fullmatch(r'20[0-9]{2}', cells[0]):
                self.year = int(cells[0])
                self.active = False
            elif [x.casefold() for x in cells] == ['hft'] + [f't{i}' for i in range(1,23)]:
                self.active = self.year is not None
            elif self.active and cells:
                if len(cells)!=23 or any(not re.fullmatch(r'[0-9]{1,4}', x) for x in cells):
                    self.rejected += 1
                    return
                number, *nums = map(int,cells)
                if number < 1 or len(set(nums))!=22 or any(n<1 or n>80 for n in nums):
                    self.rejected += 1
                    return
                self.rows.append({'year':self.year, 'number':number, 'numbers':sorted(nums)})
        if tag == 'table': self.active = False

def parse_archive(html):
    parser = ArchiveTable()
    parser.feed(html)
    if not parser.rows:
        raise ValueError('No recognizable year-labelled On Numara result rows')
    return parser.rows, parser.rejected

def compare(archive, state):
    indexed = collections.defaultdict(set)
    for r in archive:
        indexed[(r['year'],r['number'])].add(tuple(r['numbers']))
    local = collections.defaultdict(list)
    for r in state['draws']:
        if r.get('number') is not None:
            local[(int(r['day'][:4]),r['number'])].append(r)
    results = []
    for key in sorted(set(indexed)|set(local)):
        alternatives = indexed.get(key,set())
        candidates = local.get(key,[])
        if len(alternatives)>1 or len(candidates)>1: status = 'AMBIGUOUS_ID'
        elif not candidates: status = 'UNDATED_ARCHIVE_ONLY'
        elif not alternatives: status = 'NO_ALTERNATE_ROW'
        elif not candidates[0].get('numbers') or candidates[0].get('status')=='CONFLICTED': status = 'LOCAL_CONFLICT'
        elif tuple(sorted(candidates[0]['numbers'])) in alternatives: status = 'NUMBERS_MATCH_DATE_UNCHECKED'
        else: status = 'NUMBERS_DIFFER'
        results.append({'year':key[0],'number':key[1], 'status':status,
                        'local_dates':[r['day'] for r in candidates],
                        'alternate_numbers':[list(x) for x in sorted(alternatives)]})
    return {'status':'REVIEW_ONLY_NOT_VERIFICATION',
            'source':SOURCE,'source_independence':'UNKNOWN',
            'date_verified':False,'promoted':0,
            'counts':dict(collections.Counter(r['status'] for r in results)), 'results':results}

class SourceError(Exception):
    def __init__(self,status,message):
        super().__init__(message)
        self.status=status

def fetch():
    """Fail closed if robots or access is unavailable; no bypass."""
    robot = urllib.robotparser.RobotFileParser()
    def read(url,limit):
        req=urllib.request.Request(url,headers={'User-Agent':AGENT})
        with urllib.request.urlopen(req,timeout=25) as response:
            final=urllib.parse.urlsplit(response.geturl())
            if final.scheme!='https' or final.hostname not in ('lotobil.com','www.lotobil.com'):
                raise ValueError('Unexpected source redirect')
            data=response.read(limit+1)
        if len(data)>limit: raise ValueError('Source exceeds byte limit')
        return data
    try:
        policy=read('https://lotobil.com/robots.txt',500_000).decode('utf-8')
    except (urllib.error.URLError, ValueError, UnicodeError, TimeoutError) as exc:
        raise SourceError('POLICY_UNCONFIRMED',str(exc)) from exc
    robot.parse(policy.splitlines())
    if not robot.can_fetch(AGENT,SOURCE):
        raise SourceError('ACCESS_DISALLOWED','Source disallowed by robots.txt')
    try:
        return read(SOURCE,MAX_BYTES)
    except urllib.error.HTTPError as exc:
        status='RATE_LIMITED' if exc.code==429 else 'ACCESS_DISALLOWED' if exc.code in (401,403) else 'SOURCE_UNAVAILABLE'
        raise SourceError(status,str(exc)) from exc
    except (urllib.error.URLError, ValueError, TimeoutError) as exc:
        raise SourceError('SOURCE_UNAVAILABLE',str(exc)) from exc

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--state',type=pathlib.Path,required=True)
    p.add_argument('--html',type=pathlib.Path,help='Optional previously obtained source HTML')
    p.add_argument('--output',type=pathlib.Path,default=pathlib.Path('archive-audit/source-evidence.json'))
    a=p.parse_args()
    state=json.loads(a.state.read_text(encoding='utf-8'))
    failure=False
    try:
        raw=a.html.read_bytes() if a.html else fetch()
        if len(raw)>MAX_BYTES: raise ValueError('Source exceeds byte limit')
        try:
            rows,rejected=parse_archive(raw.decode('utf-8-sig'))
        except (ValueError, UnicodeError) as exc:
            raise SourceError('FORMAT_CHANGED',str(exc)) from exc
        report=compare(rows,state)
        report.update(source_sha256=hashlib.sha256(raw).hexdigest(),
                      source_rows=len(rows),rejected_rows=rejected)
    except (SourceError, OSError, ValueError) as exc:
        failure=True
        report={'source':SOURCE,'status':getattr(exc,'status','PARSE_FAILED'),
                'error':str(exc),'source_independence':'UNKNOWN','promoted':0,
                'date_verified':False,'results':[]}
    report.update(dataset_sha256=state.get('dataset_sha256'),
                  retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  mode='local_html' if a.html else 'network')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.output.with_suffix('.tmp')
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(a.output)
    print(json.dumps({k:v for k,v in report.items() if k!='results'},ensure_ascii=False))
    if failure: raise SystemExit(1)

if __name__=='__main__': main()

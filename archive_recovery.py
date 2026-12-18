"""Historical research facts, explicitly not official verification."""
import json,pathlib,datetime,re,hashlib,urllib.request,urllib.robotparser,time
from html.parser import HTMLParser
from engine import ingest,validate,ROOT
SOURCE='https://www.lotobak.com.tr'
AGENT='OnNumaraResearch'
MONTHS=('Ocak','Şubat','Mart','Nisan','Mayıs','Haziran','Temmuz','Ağustos','Eylül','Ekim','Kasım','Aralık')
class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.hidden=0
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style'):self.hidden+=1
    def handle_endtag(self,tag):
        if tag in ('script','style') and self.hidden:self.hidden-=1
    def handle_data(self,data):
        if not self.hidden and data.strip():self.parts.append(data.strip())
def parse_month(html,year,month,url):
    p=PageText();p.feed(html);text=' '.join(p.parts)
    title=re.compile(r'(?<!\d)(\d{1,2})\s+'+MONTHS[month-1]+r'\s+'+str(year)+r'\s+Çekiliş\s+(\d+)\b')
    headers=list(title.finditer(text));out={}
    for i,m in enumerate(headers):
        chunk=text[m.end():headers[i+1].start() if i+1<len(headers) else len(text)]
        end=re.search(r'\bİkramiyeler\b',chunk)
        if not end:continue
        match=re.search(r'(?<!\d)((?:\d{1,2}\s+){21}\d{1,2})\s*$',chunk[:end.start()])
        if not match:continue
        nums=list(map(int,match.group(1).split()))
        if not validate(nums):continue
        day=datetime.date(year,month,int(m.group(1))).isoformat()
        record=dict(day=day,number=int(m.group(2)),nums=sorted(nums),source=url,origin='lotobak_mpi_archive_derived')
        if day in out and out[day]!=record:raise ValueError('Ambiguous draw '+day)
        out[day]=record
    if not out:raise ValueError('No valid draw cards; layout review required')
    return sorted(out.values(),key=lambda r:r['day'])
def load_historical(c,path=None):
    raw=pathlib.Path(path or ROOT/'data'/'historical_observations.json').read_bytes()
    rows=json.loads(raw)
    for r in rows:
        if r['origin']!='lotobak_mpi_archive_derived' or not r['source'].startswith(SOURCE+'/sonuclar/on-numara/arsiv/') or not validate(r['nums']) or not '2002-08-12'<=r['day']<'2020-08-03':
            raise ValueError('Unapproved historical observation')
        ingest(c,**r)
    c.commit()
    return {'rows':len(rows),'sha256':hashlib.sha256(raw).hexdigest(),'origin':'derived historical source; not official verification'}
def recover_year(year,output,month_only=None):
    if not 2002<=year<=2012:raise ValueError('Only documented Lotobak coverage 2002–2012')
    out=pathlib.Path(output);out.mkdir(parents=True,exist_ok=True)
    robot=urllib.robotparser.RobotFileParser(SOURCE+'/robots.txt')
    with urllib.request.urlopen(urllib.request.Request(robot.url,headers={'User-Agent':AGENT}),timeout=20) as r:robot.parse(r.read(500000).decode('utf8').splitlines())
    reports=[];all_rows=[]
    months=range(8,13) if year==2002 else range(1,12) if year==2012 else range(1,13)
    if month_only is not None:
        if month_only not in months:raise ValueError('Month outside documented coverage')
        months=(month_only,)
    for month in months:
        url=f'{SOURCE}/sonuclar/on-numara/arsiv/{year}/{month:02}/'
        file=out/f'{year}-{month:02}.json'
        if file.exists():
            item=json.loads(file.read_text(encoding='utf8'))
            if item.get('status')=='COLLECTED':reports.append(item);all_rows.extend(item['records']);continue
        item={'url':url,'status':'FAILED'}
        try:
            if not robot.can_fetch(AGENT,url):raise PermissionError('robots.txt disallows collection')
            time.sleep(max(2,robot.crawl_delay(AGENT) or 0))
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':AGENT}),timeout=20) as r:raw=r.read(2000001)
            if len(raw)>2000000:raise ValueError('Page size limit')
            rows=parse_month(raw.decode('utf8'),year,month,url)
            item.update(status='COLLECTED',raw_sha256=hashlib.sha256(raw).hexdigest(),retrieved_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),records=rows)
            all_rows.extend(rows)
        except PermissionError as e:item.update(status='BLOCKED',error=str(e))
        except Exception as e:item['error']=str(e)
        temp=file.with_suffix('.tmp');temp.write_text(json.dumps(item,ensure_ascii=False,indent=2),encoding='utf8');temp.replace(file);reports.append(item)
    report={'year':year,'collected':len(all_rows),'months_collected':sum(r['status']=='COLLECTED' for r in reports),'months_attempted':len(reports),'status':'STAGED_NOT_VERIFIED','months':reports}
    (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'observations.json').write_text(json.dumps(all_rows,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:v for k,v in report.items() if k!='months'},ensure_ascii=False))
    return report
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--year',type=int,default=2002);p.add_argument('--output',default='archive-audit/historical');a=p.parse_args()
    result=recover_year(a.year,a.output)
    if not result['collected']:raise SystemExit(1)

"""Fail closed before touching Firebase; skip identical scheduled snapshots."""
import sys,pathlib,json,urllib.request,os
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from research_integrity import release_guard
new=json.loads(pathlib.Path('public/state.json').read_text(encoding='utf8'))
with urllib.request.urlopen('https://on-numara.web.app/state.json',timeout=20) as r:old=json.load(r)
release_guard(old,new)
same=(old.get('archive',{}).get('sha256')==new['archive']['sha256'] and old.get('release_version')==new.get('release_version') and old['draws']==new['draws'])
skip=os.environ.get('GITHUB_EVENT_NAME')=='schedule' and same
with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('publish='+str(not skip).lower()+'\n')
print('Archive guard passed; '+('unchanged scheduled snapshot, skip release' if skip else 'publish permitted'))

"""Fail closed before touching Firebase; skip identical scheduled snapshots."""
import sys,pathlib,json,urllib.request,os
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from research_integrity import release_guard, publish_decision
new=json.loads(pathlib.Path('public/state.json').read_text(encoding='utf8'))
with urllib.request.urlopen('https://on-numara.web.app/state.json',timeout=20) as r:old=json.load(r)
release_guard(old,new)
publish=publish_decision(old,new,os.environ.get('GITHUB_EVENT_NAME',''))
with open(os.environ['GITHUB_OUTPUT'],'a') as f:f.write('publish='+str(publish).lower()+'\n')
print('Archive guard passed; '+('publish permitted' if publish else 'unchanged scheduled snapshot, skip release'))

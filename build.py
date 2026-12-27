"""Build the portable HTML file from the reviewed local catalogue."""
import json,re
from pathlib import Path
from monitor import ROOT as root, read, official, targets
db=json.loads((root/'data.json').read_text(encoding='utf-8'))
ids={r['id'] for r in db['records']}
assert len(ids)==len(db['records'])
for r in db['records']:
 assert re.fullmatch('[a-z0-9-]+',r['id'])
 assert official(r['src']) and (not r['url'] or official(r['url'])),r['id']
 assert set(r['cat'])<=set('UPFO') and set(r['topics'])==set(r['cat'])
 assert set(r.get('same',[]))<=ids
 for page,loc,subject,summary in r.get('notes',[]):
  assert r['url'] and r['check']=='PDF retrieved' and 0<page<=r['pages'] and all([loc,subject,summary])
 for term,pages in r.get('hits',{}).items():
  assert all(0<n<=r['pages'] for n in pages)
 for name,ix,url,date in r.get('volume',[]):assert official(ix) and official(url)
for group in db['groups'].values():assert set(group)<=ids
from datetime import date
dbmap={r['id']:r for r in db['records']}
for r in db['records']:
 assert len(r.get('notes',[]))==len(r.get('info',[]))
 if r.get('sha'):assert re.fullmatch('[a-f0-9]{64}',r['sha'])
 for i in r.get('info',[]):
  assert i['scope'].strip() and i['type'].strip()
  for k,p,text in i['links']:
   assert dbmap[k]['url'] and 1<=p<=dbmap[k]['pages'] and text.strip(),(r['id'],k)
state=read('state.json')
reviews=read('reviews.json')
assert set(reviews)<={x['key'] for x in state['events']},'Review key missing from event history'
for e in state['events']:
 assert official(e['src']) and official(e['url'])
 assert re.fullmatch('[a-f0-9]{24}',e['key'])
 if e['key'] in reviews:
  v=reviews[e['key']]
  assert v['reviewer'].strip() and date.fromisoformat(v['date']) and v['reason'].strip()
  assert v['record'] in ids and dbmap[v['record']]['url']==e['url']
  if e['kind']=='PDF changed':assert dbmap[v['record']]['sha']==e['new'] or not e['present']
  if e['kind']=='PDF unavailable' and e['present']:raise ValueError('Cannot clear an unavailable PDF while unavailable.')
  e['review']=v
state['targets']=[r['id'] for r in targets(db['records'])]
db['monitor']=state
(root.parent/'site').mkdir(exist_ok=True)
raw=json.dumps(db,separators=(',',':'),ensure_ascii=False).replace('<',r'\u003c')
tpl=(root/'template.html').read_text(encoding='utf-8')
assert tpl.count('DATA_HERE')==1
(root.parent/"site"/"index.html").write_text(tpl.replace('DATA_HERE',raw),encoding='utf-8')
print(len(ids),'records,',sum(len(r.get('notes',[])) for r in db['records']),'notes,',len(db['groups']),'timelines')

# Portable editorial worksheets, deliberately excluded from the Pages artifact.
import csv
folder=root.parent/'exports'
folder.mkdir(exist_ok=True)
def save_table(filename,rows):
 def cell(v):
  s=str(v)
  return "'"+s if re.match(r'^\s*[=+@-]',s) else s
 with (folder/filename).open('w',encoding='utf-8-sig',newline='') as file:
  out=csv.writer(file)
  for row in rows:out.writerow([cell(v) for v in row])
register=[['Entry','Category codes','Title','Scope','Context','Paraphrase','Locator','PDF page','NMC page link','Original title','Date','NMC index','Related page links','Baseline SHA-256']]
ledger=[['Record','Category codes','Original title','Date','NMC source','NMC file','NMC index','Retrieval','PDF pages','Page-linked entries','Source note','Baseline SHA-256']]
for r in db['records']:
 ledger.append([r['id'],r['cat'],r['title'],r['date'],r['origin'],r['url'],r['src'],r['check'],r.get('pages',''),len(r.get('notes',[])),r['note'],r.get('sha','')])
 for no,(n,m) in enumerate(zip(r.get('notes',[]),r.get('info',[])),1):
  page,locator,subject,summary=n
  refs=' | '.join(f"{description} {dbmap[k]['url']}#page={p}" for k,p,description in m['links'])
  register.append([f"{r['id'].upper()}-{no:02d}",r['cat'],subject,m['scope'],m['type'],summary,locator,page,r['url']+'#page='+str(page),r['title'],r['date'],r['src'],refs,r['sha']])
save_table('source-catalogue.csv',ledger)
save_table('provision-register.csv',register)
save_table('file-checks.csv',[ledger[0]]+[line for line in ledger[1:] if not line[-1] or dbmap[line[0]].get('recovered') or re.match('Invalid|Date discrepancy',line[-2])])

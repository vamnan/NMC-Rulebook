"""Prepare a local editorial draft, then explicitly apply it after source review."""
from monitor import read, write, ROOT, digest, fetch, official
from datetime import date,datetime
from pathlib import Path
import json,subprocess,sys,argparse,re

def iso(s):
 for fmt in ('%d %b %Y','%d/%m/%Y','%Y-%m-%d'):
  try:return datetime.strptime(s,fmt).date().isoformat()
  except ValueError:pass
 return ''
def check(value,message):
 if not value:raise ValueError(message)
def draft(e,d):
 record=next((r for r in d['records'] if r['url']==e['url']),None)
 if not record:
  record=dict(id='n'+digest(e['url'].encode())[:12],title=e['title'],date=iso(e['date']),url=e['url'],src=e['src'],origin='NMC monitored listings',kind='Notice',cat='O',topics={'O':['Further notices & references']},note='Listing only. Review the original for conditions.',ref='',check='Link only')
 if e['kind']=='Listing edited':
  record['title']=e['title']
  if iso(e['date']):record['date']=iso(e['date'])
 return dict(key=e['key'],reviewer='',date=date.today().isoformat(),reason='',confirm=False,record=record)
def apply(doc,e,d,verify=True):
 check(doc['confirm'] is True,'Set confirm to true only after checking the source')
 r=doc['record'];uid=r['id'];rev=read('reviews.json');watch=read('watch.json')
 check(e['key'] not in rev,'Previously reviewed')
 check(doc['reviewer'].strip() and doc['reason'].strip() and date.fromisoformat(doc['date']),'Complete review details')
 check(r['url']==e['url'] and official(r['url']) and official(r['src']),'Document URL or index is invalid')
 check(r['cat'] and set(r['cat'])==set(r['topics']) and set(r['cat'])<=set('UPFO'),'Match categories and topics')
 check(r['title'].strip() and (not r['date'] or re.fullmatch(r'\d{4}',r['date']) or date.fromisoformat(r['date'])),'Check title and date')
 existing=next((x for x in d['records'] if x['id']==uid),None)
 check((existing and existing['url']==r['url']) or (not existing and not any(x['url']==r['url'] for x in d['records'])),'ID conflict')
 check(e['kind']!='PDF unavailable' or not e['present'],'Wait for recovery before closing')
 if e['kind']=='PDF changed' and e['present'] or (r.get('notes') and not existing):
  check(verify,'PDF verification required')
  body=fetch(r['url'],uid,None,65000000)
  check(b'%PDF-' in body[:1024],'NMC did not return a PDF')
  sha=digest(body)
  if e['kind']=='PDF changed':check(sha==e['new'],'PDF has changed again. Rescan.')
  r.update(sha=sha,check='PDF retrieved')
  for k in ['codes','hits','ocr','recovered','same']:r.pop(k,None)
  for entry in d['records']:
   if uid in entry.get('same',[]):
    entry['same'].remove(uid)
    if not entry['same']:del entry['same']
 if existing:
  check(len(r.get('notes',[]))>=len(existing.get('notes',[])),'Keep stable entry numbers')
  existing.clear();existing.update(r)
 else:d['records'].append(r)
 if e['present']:
  if e['kind'] in ('New listing','Listing edited'):watch[e['url']]={k:e[k] for k in ('title','src','date')}
  if e['kind']=='Absent from index':watch.pop(e['url'],None)
 rev[e['key']]=dict(record=uid,**{k:doc[k] for k in ['reviewer','date','reason']})
 payload={'data.json':d,'watch.json':watch,'reviews.json':rev}
 backups={k:(ROOT/k).read_bytes() for k in payload}
 try:
  for k,v in payload.items():
   if k=='data.json':(ROOT/k).write_text(json.dumps(v,indent=1,ensure_ascii=False),encoding='utf8')
   else:write(k,v)
  subprocess.run([sys.executable,str(ROOT.parent/'build.py')],check=True)
 except BaseException:
  for k,v in backups.items():(ROOT/k).write_bytes(v)
  raise
 print('Updated local source files. Inspect the changes before committing.')
def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['list','draft','apply']);p.add_argument('item',nargs='?')
 opt=p.parse_args();rev=read('reviews.json')
 q={e['key']:e for e in read('state.json')['events'] if e['key'] not in rev}
 if opt.action=='list':
  for k,e in q.items():print(k,e['kind'],e['title'])
  print(len(q),'unreviewed observations')
  return
 if not opt.item:p.error('Provide an event key for draft or a draft filename for apply')
 db=read('data.json')
 if opt.action=='draft':
  e=q[opt.item];out=Path('draft-'+e['key']+'.json')
  with out.open('x',encoding='utf8') as f:json.dump(draft(e,db),f,indent=2,ensure_ascii=False)
  print(out)
 else:
  doc=json.loads(Path(opt.item).read_text(encoding='utf8'))
  apply(doc,q[doc['key']],db)
if __name__=='__main__':main()

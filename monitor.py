"""Compare NMC's indexes and selected source PDFs to the reviewed baseline."""
import argparse,hashlib,json,re,time
from pathlib import Path
from urllib.parse import urljoin,urlparse,quote
from urllib.request import build_opener, HTTPRedirectHandler, Request
from datetime import datetime,timezone
from lxml import html

ROOT=Path(__file__).resolve().parent/'source'
BASE='https://nmc.org.in'
def official(url):
 u=urlparse(url)
 return u.scheme=='https' and (u.hostname=='nmc.org.in' or (u.hostname or '').endswith('.nmc.org.in')) and u.netloc==u.hostname and not re.search(r'[\x00-\x20"<>\\]',url)
class Guard(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if not official(newurl):raise ValueError('Redirect outside NMC')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
def clean(s):return ' '.join(s.split())
def read(name):return json.loads((ROOT/name).read_text(encoding='utf8'))
def write(name,x):
 path=ROOT/name
 path.with_suffix('.tmp').write_text(json.dumps(x,indent=1,ensure_ascii=False,sort_keys=True)+'\n',encoding='utf8')
 path.with_suffix('.tmp').replace(path)
def digest(b):return hashlib.sha256(b).hexdigest()
def fetch(url,key,cache,cap=8000000):
 if not official(url):raise ValueError('Only official NMC links accepted')
 if cache:return (cache/key).read_bytes()
 for attempt in range(2):
  time.sleep(1+3*attempt)
  try:
   with build_opener(Guard()).open(Request(url,headers={'User-Agent':'NMC-public-reference-monitor/2.0'}),timeout=35) as f:
    b=f.read(cap+1)
    if len(b)>cap:raise ValueError('File exceeds size limit')
    return b
  except OSError:
   if attempt:raise
def scrape(cache):
 rows={};pages=0
 def page(path,key):
  nonlocal pages
  pages+=1
  if pages%20==1:print('Reading index page',pages,flush=True)
  return html.fromstring(fetch(BASE+path,key,cache).decode('utf8'))
 def add(a,path,title='',date=''):
  u=urljoin(BASE+path,a.get('href').strip()).replace(' ','%20')
  title=clean(title or a.text_content())
  if not official(u) or not title or len(title)>3000:raise ValueError('Check source listing '+path)
  rows.setdefault(u,dict(title=title,date=date,src=BASE+path))
 for typ in ['','news','notice','archive']:
  n=last=1
  while n<=last:
   q=([f'type={typ}'] if typ else [])+([f'page={n}'] if n>1 else [])
   path='/whats-new'+('?'+'&'.join(q) if q else '')
   h=page(path,typ+str(n))
   if n==1:
    count=int(re.search(r'of ([0-9,]+) results',clean(h.text_content())).group(1).replace(',',''))
    last=(count+19)//20
    if not 1<=last<=500:raise ValueError('Unexpected page count')
   rr=h.xpath('//tbody/tr')
   if not rr:raise ValueError('No results on '+path)
   for row in rr:
    date=clean(row.xpath('./td')[-1].text_content())
    if not re.search(r'\b(?:19\d\d|200\d|201[0-8])$',date):add(row.xpath('.//a[@href]')[0],path,date=date)
   n+=1
 for path,name,sel in [('/page/rules-regulations-rules-regulations-nmc','rules','//a[contains(@href,"/rules-regulation-nmc/")]'),('/circulars-notices-nmc','circ','//a[contains(@href,"/storage/circulars-notices-nmc/")]'),('/page/information-desk-for-colleges-ug-curriculum','uc','//tr/td//a[@href]'),('/page/information-desk-for-colleges-pg-curriculum','pc','//tr/td//a[@href]')]:
  links=page(path,name).xpath(sel)
  if not links:raise ValueError('Empty listing '+path)
  for a in links:add(a,path)
 n=last=1
 while n<=last:
  path='/e-gazette-nmc'+('' if n==1 else '?page='+str(n))
  h=page(path,'eg' if n==1 else 'eg'+str(n))
  last=max([last]+[int(x) for x in re.findall(r'/e-gazette-nmc\?page=(\d+)', ' '.join(h.xpath('//a/@href')))])
  if last>500:raise ValueError('Unexpected Gazette count')
  rr=h.xpath('//tr[td]')
  if not rr:raise ValueError('Empty Gazette')
  for row in rr:
   d,nd,num,t,_=[clean(e.text_content()) for e in row.xpath('td')]
   add(row.xpath('.//a[@href]')[0],path,t,d)
  n+=1
 return rows,pages
def targets(records):
 ids={r['id'] for r in records if r.get('notes')}
 ids.update(k for r in records for i in r.get('info',[]) for k,p,t in i['links'])
 return [r for r in records if r['id'] in ids and r.get('sha')]
def rotation(records,previous):
 core=targets(records)
 ids={r['id'] for r in core}
 rest=sorted((r for r in records if r.get('sha') and r['id'] not in ids),key=lambda r:r['id'])
 i=previous.get('cursor',0)
 if i>=len(rest):i=0
 batch=rest[i:i+40]
 return core,batch,len(rest),(i+len(batch))%max(1,len(rest))
def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--rotate',action='store_true',help='Also check up to 40 more indexed PDFs, continuing from the last run')
 ap.add_argument('--cache',type=Path,help='Use a captured NMC test set')
 ap.add_argument('--output',type=Path,help='Write test state elsewhere')
 args=ap.parse_args()
 if args.cache and not args.output:ap.error('Use --output with --cache')
 data=read('data.json')['records'];known={r['url']:r for r in data}
 base=read('watch.json');previous=read('state.json')
 current,pages=scrape(args.cache)
 if len(current)<len(base)*.85:raise ValueError('Large listing loss. Check NMC pagination before publishing.')
 stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
 core,batch,total,cursor=rotation(data,previous)
 if not args.rotate:batch=[];cursor=previous.get('cursor',0)
 pdfs=core+batch
 checked_urls={r['url'] for r in pdfs}
 events={x['key']:dict(x,present=x['present'] if x['kind'].startswith('PDF') and x['url'] not in checked_urls else False) for x in previous['events']}
 reviewed=read('reviews.json')
 def identity(kind,url,old,new):
  key=digest(json.dumps([kind,url,old,new],ensure_ascii=False).encode())[:24]
  while key in reviewed:key=digest((key+'again').encode())[:24]
  return key
 def add(kind,url,source,old='',new=''):
  key=identity(kind,url,old,new)
  events[key]=dict(key=key,kind=kind,url=url,title=source['title'],date=source.get('date',''),src=source['src'],old=old,new=new,first=events.get(key,{}).get('first',stamp),present=True,record=known.get(url,{}).get('id',''))
 for u,s in current.items():
  if u not in base:add('New listing',u,s,new=s['title']+' · '+s['date'])
  elif any(s[k]!=base[u][k] for k in ['title','date']):
   add('Listing edited',u,s,base[u]['title']+' · '+base[u]['date'],s['title']+' · '+s['date'])
 for u,s in base.items():
  if u not in current:add('Absent from index',u,s)
 ok=0;extra=0;last=previous.get("last",{})
 print('Index check finished.',pages,'pages read.',flush=True)
 for pos,r in enumerate(pdfs,1):
  if pos%10==1:print('Checking PDF',pos,'of',len(pdfs),flush=True)
  u=r['url']
  last[r['id']]=[stamp,'Unavailable']
  try:
   b=fetch(u,r['id'],args.cache,65000000)
   if b'%PDF-' not in b[:1024]:raise ValueError()
  except Exception:
   add('PDF unavailable',u,r)
   continue
  if r in core:ok+=1
  else:extra+=1
  sha=digest(b)
  last[r['id']]=[stamp,'Match' if sha==r['sha'] else 'Changed']
  if sha!=r['sha']:add('PDF changed',u,r,r['sha'],sha)
 state=dict(cursor=cursor,rolling=total,extra=len(batch),verified=extra,last=last,checked=stamp,pages=pages,links=len(current),files=len(core),read=ok,events=sorted(events.values(),key=lambda e:e['first'],reverse=True))
 if args.output:args.output.write_text(json.dumps(state,ensure_ascii=False,indent=1),encoding='utf8')
 else:write('state.json',state)
 print('Pages',pages,'URLs',len(current),'PDFs',ok+extra,'/',len(pdfs),'events',len(events))
if __name__=='__main__':main()

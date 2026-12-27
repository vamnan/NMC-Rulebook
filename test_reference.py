import unittest,json
from monitor import ROOT,read,official,targets
from review import draft,iso

class Reference(unittest.TestCase):
 def test_boundaries(self):
  for url in ['https://nmc.org.in/x','https://application.nmc.org.in/x']:
   self.assertTrue(official(url))
  for url in ['http://nmc.org.in','https://other.org/nmc.org.in','https://nmc.org.in.other.org','https://other.org@nmc.org.in/','javascript:alert(1)','https://nmc.org.in/hello\n']:
   self.assertFalse(official(url))
 def test_source_integrity(self):
  d=read('data.json')
  for r in d['records']:
   if r.get('notes'):self.assertTrue(r.get('sha'))
  for u,s in read('watch.json').items():
   self.assertTrue(official(u) and official(s['src']))
  site=(ROOT.parent/'site'/'index.html').read_text(encoding='utf8')
  inner=json.loads(site.split('id="db">',1)[1].split('</script>',1)[0])
  self.assertEqual(d['records'],inner['records'])
  self.assertEqual(len(targets(d['records'])),len(inner['monitor']['targets']))
 def test_draft_is_unapproved(self):
  self.assertEqual(iso('01 Jan 2025'),'2025-01-01')
  s={'url':'https://nmc.org.in/example','title':'Example','date':'','src':'https://nmc.org.in/','key':'sample','kind':'New listing'}
  result=draft(s,{'records':[]})
  self.assertFalse(result['confirm'])
  self.assertFalse(result['record'].get('notes'))

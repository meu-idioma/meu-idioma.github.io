import json,re
from wordfreq import zipf_frequency as z
S=json.load(open('strs.json'))
allS=sorted(set(S['en'])|set(S['fr'])|set(S['de']))
W=re.compile(r"[A-Za-zÀ-ÿßÄÖÜäöü']+")
cache={}
def zf(w,l):
  k=(w,l)
  if k not in cache: cache[k]=z(w,l)
  return cache[k]
out={'en':[],'fr':[],'de':[]}
for t in allS:
  ws=[w.lower().strip("'") for w in W.findall(t)]
  ws=[w for w in ws if w]
  if not ws or len(ws)>30: continue
  sc={l:sum(zf(w,l) for w in ws)/len(ws) for l in ['en','fr','de','pt']}
  # palavras exclusivas ajudam
  best=max(sc,key=sc.get)
  if best=='pt': continue
  second=sorted(sc.values())[-2]
  if sc[best]-second<0.35 and len(ws)<3: continue
  if sc[best]<2.5: continue
  out[best].append(t)
print({k:len(v) for k,v in out.items()})
json.dump(out,open('cls.json','w'),ensure_ascii=False)
import random
for l in out:
  print(l, random.sample(out[l],8))

import json,re
from ipa2pt import espeak_many as espeak, sent_pt, word_pt
C=json.load(open('cls.json'))
def pkey(t):
  t=t.lower().replace('’',"'")
  t=re.sub(r"[^a-zà-ÿßäöü' ]+",' ',t)
  return re.sub(r'\s+',' ',t).strip()
SENT={};WORD={}
for lg,ts in C.items():
  ts=[t for t in ts if not re.search(r'[A-ZÊÔÉÁ]{2,}-|-[A-ZÊÔÉÁ]{2,}|___|\d{3}',t)]  # fora: pronúncias já escritas, lacunas, códigos
  ipas=espeak(ts,lg)
  assert len(ipas)==len(ts),(lg,len(ipas),len(ts))
  sm={}
  for t,ipa in zip(ts,ipas):
    k=pkey(t)
    if k and len(k.split())>1: sm[k]=sent_pt(ipa,lg,k)
  from wordfreq import zipf_frequency as zf
  ALL=json.load(open('strs.json'));allw={w for v in ALL.values() for t in v for w in pkey(t).split()}
  words=sorted({w for t in ts for w in pkey(t).split() if len(w)>0}|{w for w in allw if len(w)>1 and zf(w.strip("'"),lg)>=1.5})
  wi=espeak(words,lg)
  assert len(wi)==len(words)
  wm={w:sent_pt(i,lg,w) for w,i in zip(words,wi)}
  SENT[lg]=sm;WORD[lg]=wm
  print(lg,len(sm),len(wm))
WORD['en'].update({'a':'a','the':'dha','to':'tu','of':'âv'})
json.dump({'s':SENT,'w':WORD},open('pron.json','w'),ensure_ascii=False,separators=(',',':'))
import os;print(os.path.getsize('pron.json'))

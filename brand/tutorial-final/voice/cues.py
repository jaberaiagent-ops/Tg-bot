import re,json
from txt import P
W=json.load(open('words.json'));GAP=0.5;PAD=0.6
def norm(s):return re.findall(r"[a-z']+",s.lower().replace('playagentclash','play agent clash').replace('ai ','a i ').replace('ai.','a i.').replace('ai,','a i,').replace('-',' '))
off=PAD;S=[];offs=[]
for k,txt in enumerate(P):
    sents=re.findall(r'[^.!?]+[.!?"]+',txt.replace('dot io.','dot io·').replace('"Get your personal prompt".','“Get your personal prompt”.'));i=0;offs.append(off)
    for s in sents:
        s=s.strip().replace('·','.');n=len(norm(s));st=W[k][i][1]+off;en=W[k][i+n-1][2]+off;S.append([round(st,2),round(en,2),s,k]);i+=n
    assert i==len(W[k]),(k,i,len(W[k]))
    off+=W[k][-1][2]+GAP
json.dump({'sents':S,'offs':offs,'total':round(off+1.5,2)},open('cues.json','w'),indent=0)
for i,s in enumerate(S):print(i,s[0],s[2][:60])
print('total',off+1.5,offs)

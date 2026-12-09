import re,wave,json,subprocess
from pocketsphinx import Decoder
from txt import P
EXTRA={'binance':'B AY N AE N S','agentic':'AH JH EH N T IH K','vondo':'V AA N D OW','grok':'G R AA K','nft':'EH N EH F T IY','agc':'EY JH IY S IY','bnb':'B IY EH N B IY','qr':'K Y UW AA R'}
out=[]
for k,txt in enumerate(P,1):
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'p{k}.mp3','-ar','16000','-ac','1',f'p{k}.wav'])
    s=txt.lower().replace('playagentclash','play agent clash').replace('ai ','a i ').replace('ai.','a i.').replace('ai,','a i,').replace('-',' ')
    ws=re.findall(r"[a-z']+",s)
    d=Decoder(samprate=16000)
    for w,ph in EXTRA.items():
        if d.lookup_word(w) is None:d.add_word(w,ph,True)
    ws=[w for w in ws if d.lookup_word(w) is not None or print('OOV',w)]
    d.set_align_text(' '.join(ws))
    w=wave.open(f'p{k}.wav');d.start_utt();d.process_raw(w.readframes(w.getnframes()),full_utt=True);d.end_utt()
    seg=[(s.word,s.start_frame/100,s.end_frame/100) for s in d.seg() if s.word not in('<sil>','<s>','</s>','(NULL)')]
    out.append(seg);print(k,len(ws),len(seg),seg[:3],seg[-1])
json.dump(out,open('words.json','w'))

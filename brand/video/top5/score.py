# Orchestral score (GM soundfont via FluidSynth) for TOP 5 video
import mido
mid=mido.MidiFile(ticks_per_beat=480);BPM=120;TPB=480
def sec2t(s):return int(s*BPM/60*TPB)
ev=[]  # (time_sec, msg)
def prog(ch,p):ev.append((0,mido.Message('program_change',channel=ch,program=p)))
def note(ch,n,st,d,v=100):ev.append((st,mido.Message('note_on',channel=ch,note=n,velocity=v)));ev.append((st+d,mido.Message('note_off',channel=ch,note=n,velocity=0)))
def cc(ch,c,v,st=0):ev.append((st,mido.Message('control_change',channel=ch,control=c,value=v)))
# channels: 0 tremolo strings,1 strings,2 brass,3 choir,4 timpani,5 orch hit,6 french horn,7 trumpet,9 drums
for ch,p in[(0,44),(1,48),(2,61),(3,52),(4,47),(5,55),(6,60),(7,56)]:prog(ch,p);cc(ch,91,90)
BOOM1=3.5;BOOM2=29.0;END=33
# intro tension D minor: tremolo low strings + timpani roll crescendo
for n in(38,45,50):note(0,n,0,BOOM1,70)
t=0.0
while t<BOOM1-.05:
    p=t/BOOM1;note(4,38,t,.12,int(30+90*p));t+=.25 if p<.5 else .125 if p<.8 else .0625
for t in(.5,1.5,2.5):note(9,36,t,.2,70)  # heartbeat-ish kicks
def hit(s,chord,v=127):
    note(5,chord[0],s,1.2,v)
    for n in chord:note(2,n,s,1.6,v);note(1,n,s,2.0,110)
    note(4,38,s,.8,127);note(9,49,s,1.5,120);note(9,57,s,1.5,110);note(9,35,s,.5,127);note(9,36,s,.5,127)
hit(BOOM1,[50,57,62,66,69])   # D major triumphant
for n in(62,66,69,74):note(3,n,BOOM1,4,100)
# triumphant section 3.5..19.5 : progression D - Bb - F - C (bars of 2s)
P=[[50,62,66,69],[46,58,62,65],[41,57,60,65],[48,60,64,67]]
mel=[(74,1),(76,.5),(78,.5),(81,1.5),(78,.5),(77,1),(74,.5),(72,.5),(74,2),(69,1),(72,1),(76,1.5),(74,.5),(72,2)]
k=0;s=BOOM1+2
while s<23.5-.01:
    ch=P[k%4]
    for n in ch:note(1,n,s,2,95)
    note(2,ch[0]+12,s,.4,100);note(2,ch[0]+12,s+1.25,.4,95);note(2,ch[0]+12,s+1.5,.4,100)
    note(3,ch[1]+12,s,2,80)
    if s>=11.5:
        for b in range(4):
            bt=s+b*.5;note(9,36,bt,.2,120 if b%2==0 else 100)
            if b%2:note(9,38,bt,.2,105)
            note(9,42,bt+.25,.1,70)
        note(9,41,s+1.75,.15,110);note(9,43,s+1.875,.15,110)
    else:
        note(4,ch[0]-12 if ch[0]>45 else ch[0],s,.5,110);note(4,ch[0],s+1.5,.3,90)
    k+=1;s+=2
t=BOOM1+2
for n,d in mel:
    if t>=23.5:break
    note(7,n,t,d*.95,105);note(6,n-12,t,d*.95,90);t+=d
for s in(7.5,11.5,15.5,19.5):hit(s,[50,57,62,66,69],115)
# thank you 19.5..23.5 : warm choir + strings
for i,ch in enumerate([[50,62,66,69],[43,59,62,67],[45,61,64,69],[50,62,66,69]]):
    for n in ch:note(3,n+12 if n<60 else n,23.5+i,1.0,90);note(1,n,23.5+i,1.0,85)
# build 23.5..25 : timpani roll + snare roll
t=27.5
while t<BOOM2-.03:
    p=(t-27.5)/1.5;note(4,38,t,.08,int(60+67*p));note(9,38,t,.06,int(50+70*p));t+=.0625
hit(BOOM2,[38,50,57,62,65],127)  # D minor mystery
for n in(62,65,69,74):note(3,n,BOOM2,4,105)
for n in(38,45,50):note(0,n,BOOM2,4,90)
note(4,38,BOOM2+2,.8,110);note(9,49,BOOM2+2,2,90)
ev.sort(key=lambda e:e[0]);tr=mido.MidiTrack();mid.tracks.append(tr);tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM)))
last=0
for s,m in ev:
    tk=sec2t(s);m.time=tk-last;last=tk;tr.append(m)
mid.save('score.mid')

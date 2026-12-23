# Orchestral + hybrid score for Agent Clash Dec 23 update (46s), GM soundfont via FluidSynth
import mido
BPM=128;TPB=480;mid=mido.MidiFile(ticks_per_beat=TPB);ev=[]
bt=60/BPM
def T(s):return int(round(s*BPM/60*TPB))
def prog(ch,p):ev.append((0,mido.Message('program_change',channel=ch,program=p)))
def cc(ch,c,v,st=0):ev.append((st,mido.Message('control_change',channel=ch,control=c,value=v)))
SHIFT=[True]
def note(ch,n,st,d,v=100):
    if SHIFT[0] and st>=7.99:st+=4.0
    _note(ch,n,st,d,v)
def _note(ch,n,st,d,v=100):ev.append((st,mido.Message('note_on',channel=ch,note=n,velocity=max(1,min(127,int(v))))));ev.append((st+d,mido.Message('note_off',channel=ch,note=n,velocity=0)))
# 0 tremolo str,1 strings,2 brass,3 choir,4 timpani,5 orch hit,6 horn,7 trumpet,8 synth bass,10 lead synth,11 pizz
for ch,p in[(0,44),(1,48),(2,61),(3,52),(4,47),(5,55),(6,60),(7,56),(8,38),(10,81),(11,45)]:prog(ch,p);cc(ch,91,80);cc(ch,7,110)
cc(8,7,95);cc(10,7,70);cc(10,91,60)
Am=[45,52,57,60,64];F=[41,48,53,57,60];G=[43,50,55,59,62];E=[40,47,52,56,59]
PROG=[Am,F,G,E]
def hit(s,ch_,v=127):
    note(5,ch_[1]+12,s,1.0,v)
    for n in ch_[1:]:note(2,n,s,1.4,v);note(1,n,s,1.8,110)
    note(4,ch_[0],s,.8,127);note(9,49,s,1.5,115);note(9,35,s,.4,127)
def chords(a,b,vel=90,brass=True,bassline=True):
    s=a;i=0
    while s<b-1e-3:
        c=PROG[i%4];d=min(4*bt,b-s)
        for n in c[1:]:note(1,n,s,d,vel)
        note(3,c[3]+12,s,d,vel-20)
        if brass:
            for q in(0,1.5,2.5):note(2,c[0]+12,s+q*bt,bt*.8,vel+10);note(6,c[2],s+q*bt,bt*.8,vel)
        if bassline:
            for q in range(8):note(8,c[0]-12,s+q*bt/2,bt/2*.9,105 if q%2==0 else 85)
        s+=4*bt;i+=1
def melody(a,b,vel=105,ch=7,oct=0):
    M=[(76,1),(74,.5),(72,.5),(71,1),(72,1),(69,1.5),(71,.5),(72,1),(74,1),(76,2),(79,1),(77,1),(76,1.5),(74,.5),(72,1),(71,1),(69,2)]
    s=a;i=0
    while s<b-1e-3:
        n,d=M[i%len(M)];note(ch,n+oct,s,d*bt*.95,vel);s+=d*bt;i+=1
def arp(a,b,vel=70):
    s=a;i=0
    while s<b-1e-3:
        c=PROG[(i//16)%4];n=[c[1],c[2],c[3],c[4]][i%4]+12;note(10,n,s,bt/4*.8,vel);s+=bt/4;i+=1
def roll(a,b,n=45,v0=30,v1=120):
    s=a
    while s<b-1e-3:
        p=(s-a)/(b-a);note(4,n,s,.1,v0+(v1-v0)*p);s+=.25 if p<.4 else .125 if p<.75 else .0625
# INTRO 0-3
for n in(45,52,57):note(0,n,0,3,80)
note(3,69,0.3,2.7,70);note(3,72,0.3,2.7,65);roll(0,3)
# ECO 3-8: rising strings, fanfare when Agent Clash hits 100
hit(3,Am,115);chords(3,8,92,brass=False)
for i,n in enumerate([57,60,64,69,72,76]):note(7,n,3.4+i*.28,.3,100)
hit(5.2,[45,57,61,64,69],127)
for n,st,d in[(69,5.2,.4),(73,5.6,.4),(76,6.0,.4),(81,6.4,1.4)]:note(7,n,st,d,122);note(6,n-12,st,d,110)
for n in(69,73,76,81):note(3,n,5.2,2.8,95)
roll(6.5,7.5,45,40,125)
# BINANCE 7.5-12 (unshifted)
SHIFT[0]=False
hit(7.5,[43,55,59,62,67],120);chords_b=[[43,55,59,62],[48,60,64,67]]
for i,c in enumerate(chords_b):
    for n in c:note(1,n,7.5+i*2.2,2.2,95);note(3,n+12,7.5+i*2.2,2.2,80)
for n,st,d in[(67,8.3,.35),(71,8.65,.35),(74,9.0,.35),(79,9.35,1.6)]:note(7,n,st,d,122);note(6,n-12,st,d,110)
hit(8.3,[43,55,59,62,67],127);roll(11,12,43,40,125)
SHIFT[0]=True
# FIGHT 8-16.5
hit(8,Am);hit(8.7,[45,57,60,64,69])
chords(8+4*bt,16.5,95)
for st in(10.4,11.4,12.4,13.4):note(5,57,st,.4,110);note(4,45,st,.3,120)
hit(13.8,[45,57,61,64,69],127)
for n in(69,73,76):note(7,n,13.8,1.5,120)
# BOARD 16.5-24.5
hit(16.5,F,110);chords(16.5,24.5,85,brass=False);arp(16.5,24.5,65);melody(16.5+4*bt,24.5,95,6,-12)
roll(22.9,24.5,45,40,125)
# PRIZE 24.5-30.5
hit(24.5,[41,53,57,60,65]);chords(24.5,30.5,105);melody(24.5,30.5,118,7)
for n in(77,81,84):note(3,n,24.5,6,90)
# COUNTDOWN 30.5-35
for n in(40,47,52,56):note(0,n,30.5,4.5,75)
s_=30.5
while s_<35:note(11,76 if int((s_-30.5)*2)%2==0 else 71,s_,.2,90);s_+=.5
roll(33,35,40,40,125)
# STATS 35-41.5
hit(35,Am);chords(35,41.5,90,brass=False);arp(35,41.5,60)
for st in(36.2,36.9,37.6):note(5,57,st,.3,100)
# CTA 40-48
hit(41.5,[45,57,61,64,69]);chords(41.5,47.9,108);melody(41.5,47.9,120,7);arp(41.5,47.9,70)
hit(47.9,[45,57,61,64,69],120)
for n in(57,61,64,69,73):note(1,n,47.9,1.6,100);note(3,n+12,47.9,1.6,90)
ev.sort(key=lambda e:(T(e[0]),0 if e[1].type!='note_on' else 1))
tr=mido.MidiTrack();mid.tracks.append(tr);tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM)));last=0
for s,m in ev:tk=T(s);tr.append(m.copy(time=tk-last));last=tk
mid.save('score.mid');print('midi ok',len(ev))

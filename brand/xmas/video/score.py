# Festive arrangement of "Jingle Bells" (public domain, 1857) — original orchestration
import mido
BPM=120;TPB=480;B=60/BPM;T0=4.0
ev=[]
def sec2t(s):return int(s*BPM/60*TPB)
def prog(ch,p):ev.append((0,mido.Message('program_change',channel=ch,program=p)))
def cc(ch,c,v):ev.append((0,mido.Message('control_change',channel=ch,control=c,value=v)))
def note(ch,n,st,d,v=100):ev.append((st,mido.Message('note_on',channel=ch,note=n,velocity=v)));ev.append((st+d,mido.Message('note_off',channel=ch,note=n,velocity=0)))
for ch,p in[(0,9),(1,8),(2,45),(3,32),(4,52),(5,61),(6,48),(7,47),(8,73)]:prog(ch,p);cc(ch,91,95)
# 0 glock,1 celesta,2 pizz,3 bass,4 choir,5 brass,6 strings,7 timpani,8 flute
E,G,C,D,F=76,79,72,74,77
m1=[(E,1),(E,1),(E,2),(E,1),(E,1),(E,2),(E,1),(G,1),(C,1.5),(D,.5),(E,4),(F,1),(F,1),(F,1.5),(F,.5),(F,1),(E,1),(E,.5),(E,.5),(E,1),(D,1),(D,1),(E,1),(D,2),(G,2)]
m2=m1[:19]+[(G,1),(G,1),(F,1),(D,1),(C,4)]
mel=m1+m2
CH={'C':[48,60,64,67],'F':[53,57,60,65],'G':[43,59,62,67],'D7':[50,57,60,66]}
bars=['C','C','C','C','F','C','D7','G','C','C','C','C','F','C','G','C']
# intro: celesta sparkle arpeggios + strings swell + sleigh bells
for i,n in enumerate([72,76,79,84,79,76,72,76,79,84,88,84,79,76,79,84]):note(1,n,.2+i*.22,.4,70+i*2)
for n in(48,60,64,67,72):note(6,n,0,4,60)
note(4,72,2.0,2,70);note(4,76,2.0,2,70)
t=0
while t<4-.01:note(9,83,t,.1,50+int(t*15));t+=B/2
note(7,48,3.4,.1,90);note(7,48,3.6,.1,100);note(7,48,3.8,.1,110)
# main
t=T0
for n,d in mel:
    s=d*B;note(0,n,t,s*.9,110);note(8,n,t,s*.9,85);t+=s
END=t
for i,ch in enumerate(bars):
    s=T0+i*4*B;c=CH[ch]
    note(3,c[0]-12 if c[0]>45 else c[0],s,B*.9,110);note(3,c[0]+7-12 if c[0]>45 else c[0]+7,s+2*B,B*.9,100)
    for k in range(4):
        for n in c[1:]:note(2,n,s+k*B+(B/2 if k%2 else 0),.2,75)
    for n in c[1:]:note(6,n,s,4*B,55 if i<4 else 70)
    if i>=4:note(4,c[1]+12,s,4*B,55)
    if i in(4,8,12):note(7,c[0]-12 if c[0]>45 else c[0],s,.3,110);note(9,49,s,1.2,90)
# sleigh bells + light drums throughout melody
t=T0
while t<END-.01:
    note(9,83,t,.1,75);note(9,83,t+B/2,.1,55)
    b=round((t-T0)/B)
    if b%2==0:note(9,36,t,.1,70)
    else:note(9,38,t,.1,60)
    t+=B
# gacha win brass fanfare (bar 7 ~ 16.6s) & finale
for n in(67,72,76,79):note(5,n,20.59,1.2,115)
note(9,49,20.59,1.5,110)
prog(10,14);cc(10,91,100)
for i in range(16):
    s0=T0+i*4*B;note(10,CH[bars[i]][1]+24 if CH[bars[i]][1]<55 else CH[bars[i]][1]+12,s0,2,70)
# second-half harmony (thirds below) in strings + choir on melody, brass doubles final 4 bars
t=T0;bi=0
for n,d in mel:
    s=d*B
    if t>=T0+32*B:note(6,n-4 if n in(76,79) else n-3,t,s*.9,75);note(4,n-12,t,s*.9,70)
    if t>=T0+48*B:note(5,n-12,t,s*.9,95)
    t+=s
for n in(60,64,67,72,76,79,84):note(5,n,END,3.5,120);note(4,n,END,4,95);note(6,n,END,4,90)
note(7,36,END,1,127);note(9,49,END,2,120);note(9,57,END,2,110)
for i,n in enumerate([84,88,91,96]):note(0,n,END+.2+i*.15,1,90)
ev.sort(key=lambda e:e[0]);mid=mido.MidiFile(ticks_per_beat=TPB);tr=mido.MidiTrack();mid.tracks.append(tr);tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM)))
last=0
for s,m in ev:tk=sec2t(s);m.time=tk-last;last=tk;tr.append(m)
mid.save('score.mid');print('END',END)

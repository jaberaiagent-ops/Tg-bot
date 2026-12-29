import json,sys,os,subprocess,math
from PIL import Image,ImageDraw,ImageFont
C=json.load(open('a/cue.json'));src,out,step=sys.argv[1],sys.argv[2],int(sys.argv[3]);only=[float(x) for x in sys.argv[4:]]
W,H=1920,1080;GO=(255,206,84);WH=(255,255,255);DK=(38,18,92)
F={s:ImageFont.truetype('outfit800.ttf',s) for s in range(40,120)};S=ImageFont.truetype('outfit500.ttf',24)
P=[]  # phrases: (start,end,color,[(word,t0,t1)])
def add(cue,groups,col):
    a,b,_=C['cue'][cue];ws=[w for g in groups for w in g.split()];tot=sum(len(w)+1.5 for w in ws);t=a;k=[]
    for w in ws: d=(b-a-.1)*(len(w)+1.5)/tot;k.append((w,t,t+d));t+=d
    i=0
    for j,g in enumerate(groups): n=len(g.split());q=k[i:i+n];i+=n;P.append([q[0][1]-.04,(k[i][1]-.04) if i<len(k) else b+.12,col,q])
add('p1',["Hey! Santa!","I'm EMPTY in here!"],GO);add('s1',["Ho ho... huh?","A talking pocket?!"],WH);add('p2',["Two billion gifts...","and all I got was LINT!"],GO)
add('s2',["Well! What do you want","for Christmas?"],WH);add('p3',["I wanna... EARN!"],GO);add('s3',["Then it's Pocket Earn!","Right here on TopNod."],WH)
add('s4',["Curated by AXIL.","Live on PHAROS."],WH);add('p4',["Ooooh! I feel a song coming!"],GO);add('p5',["Excuse me!"],GO)
wd=[];
for t0,t1,w,j in C['song']:
    if j: wd[-1][2]=t1
    else: wd.append([{'axil':'Axil','mahss':'mas!','hey':'HEY!','way':'way!','merry':'merry'}.get(w,w),t0,t1])
ax=[k for k,x in enumerate(wd) if x[0]=='Axil'][0];wd[ax][0]='Axil-mas!';wd[ax][2]=wd[ax+1][2];del wd[ax+1]
i=0
for n in(4,4,7,5):
    q=[tuple(x) for x in wd[i:i+n]];i+=n;P.append([q[0][1]-.05,q[-1][2]-.05,GO,q])
def draw(im,t):
    d=ImageDraw.Draw(im,'RGBA')
    for a,b,col,ws in P:
        if not a<=t<b: continue
        sz=74;sp=20
        while True:
            wid=[F[sz].getlength(w) for w,_,_ in ws];tw=sum(wid)+sp*(len(ws)-1)
            if tw<1640: break
            sz-=4
        x=(W-tw)/2;y=968
        for (w,t0,t1),wi in zip(ws,wid):
            k=(t-t0)/.16
            if k>=-.02 or a<=C['S0']-.2 or True:
                on=t0<=t<t1;past=t>=t0;s=sz+ (int(10*math.sin(math.pi*min(1,max(0,k)))) if past else 0);c=col if past else (*WH,120) if False else ((225,215,250) if not past else col)
                yy=y-(10*math.sin(math.pi*min(1,max(0,k))) if past else 0)
                d.text((x+wi/2,yy+5),w,font=F[s],anchor='mm',fill=(*DK,150),stroke_width=9,stroke_fill=(*DK,150))
                d.text((x+wi/2,yy),w,font=F[s],anchor='mm',fill=c,stroke_width=8,stroke_fill=DK)
            x+=wi+sp
    if 11.6<t<17.4 or t>30.4: d.text((W/2,1052),"Fan-made entry. Target yield is variable, not guaranteed. Not financial advice.",font=S,anchor='mm',fill=(255,255,255,215),stroke_width=2,stroke_fill=(*DK,170))
    return im
get=lambda i:draw(Image.open(f'{src}/{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS),i/24)
if only:
    for t in only: get(int(t*24)//step*step).resize((960,540)).save(f'p/c{t:05.2f}.png')
    sys.exit()
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {24//step} -i - -i a/final.wav -vf "eq=saturation=1.06:contrast=1.03,format=yuv420p" -r 24 -c:v libx264 -preset medium -crf 19 -c:a aac -b:a 192k -shortest -movflags +faststart {out}',shell=True,stdin=subprocess.PIPE)
for i in range(0,828,step):
    if not os.path.exists(f'{src}/{i:04d}.png'): break
    p.stdin.write(get(i).tobytes())
p.stdin.close();p.wait()

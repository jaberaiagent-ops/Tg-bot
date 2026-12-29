import json,sys,os,subprocess,math
from PIL import Image,ImageDraw,ImageFont
C=json.load(open('a/cue.json'));src,out,step=sys.argv[1],sys.argv[2],int(sys.argv[3]);only=[float(x) for x in sys.argv[4:]]
W,H=1920,1080;GO=(255,206,84);WH=(255,255,255);DK=(38,18,92)
F={s:ImageFont.truetype('outfit800.ttf',s) for s in range(40,120)};S=ImageFont.truetype('outfit500.ttf',24)
P=[]  # phrases: (start,end,color,[(word,t0,t1)])
SC=[("Hey! Santa!",GO,.30,[.30,1.0],1.75),("I'm EMPTY in here!",GO,1.85,[1.9,2.14,2.56,2.8],3.25),("Ho ho... huh?!",WH,3.3,[3.35,3.75,4.3],5.05),("A talking pocket?!",WH,5.1,[5.15,5.34,5.8],6.5),
("Two billion gifts...",GO,6.55,[6.58,6.9,7.54],8.2),("and all I got was LINT!",GO,8.22,[8.24,8.7,8.9,9.1,9.28,9.54],10.5),("Well!",WH,10.76,[10.78],11.45),("What do you want for Christmas?",WH,11.47,[11.5,11.74,11.82,11.92,12.08,12.26],12.85),
("I wanna... EARN!",GO,12.95,[13.0,13.2,13.98],14.9),("Then it's Pocket Earn!",WH,15.15,[15.2,15.44,15.76,16.04],16.55),("Right here on TopNod!",WH,16.57,[16.6,16.86,17.08,17.36],18.0),("Curated by AXIL.",WH,18.12,[18.2,18.5,18.88],19.5),
("Live on PHAROS.",WH,19.55,[19.6,19.98,20.36],21.0),("Ooooh! I feel a song coming!",GO,21.12,[21.2,22.0,22.32,22.58,22.78,23.12],24.2),("Excuse me!",GO,36.95,[37.05,37.6],38.4)]
for tx,c,a,ts,b in SC:
    w=tx.split();assert len(w)==len(ts),tx
    P.append([a-.04,b,c,[(x,y,(ts+[b])[k+1]) for k,(x,y) in enumerate(zip(w,ts))]])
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
        x=(W-tw)/2;y=984
        if ws[0][0]=='Excuse': x=600-tw/2;y=905
        if ws[0][0]=='Live': x=1560-tw/2;y=930
        if ws[0][0] in('Well!','What'): y=880
        for (w,t0,t1),wi in zip(ws,wid):
            k=(t-t0)/.16
            if k>=-.02 or a<=C['S0']-.2 or True:
                on=t0<=t<t1;past=t>=t0;s=sz+ (int(10*math.sin(math.pi*min(1,max(0,k)))) if past else 0);c=col if past else (*WH,120) if False else ((225,215,250) if not past else col)
                yy=y-(10*math.sin(math.pi*min(1,max(0,k))) if past else 0)
                d.text((x+wi/2,yy+5),w,font=F[s],anchor='mm',fill=(*DK,150),stroke_width=9,stroke_fill=(*DK,150))
                d.text((x+wi/2,yy),w,font=F[s],anchor='mm',fill=c,stroke_width=8,stroke_fill=DK)
            x+=wi+sp
    if 15.3<t<21 or t>35: d.text((W/2,1052),"Fan-made entry. Target yield is variable, not guaranteed. Not financial advice.",font=S,anchor='mm',fill=(255,255,255,215),stroke_width=2,stroke_fill=(*DK,170))
    return im
LO=int(os.environ.get('LO',0));HI=int(os.environ.get('HI',936))
VID=src.endswith('.mp4')
if VID:
    rd=subprocess.Popen(['ffmpeg','-v','error','-i',src,'-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    for _ in range(LO): rd.stdout.read(W*H*3)
def frame(i):
    if VID: return Image.frombytes('RGB',(W,H),rd.stdout.read(W*H*3))
    return Image.open(f'{src}/{i:04d}.png').convert('RGB').resize((W,H),Image.LANCZOS)
get=lambda i:draw(frame(i),i/24)
if only:
    for t in only: get(int(t*24)//step*step).resize((960,540)).save(f'p/c{t:05.2f}.png')
    sys.exit()
p=subprocess.Popen(f'ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s {W}x{H} -r {24//step} -i - -ss {LO/24:.4f} -i a/final.wav -vf "eq=saturation=1.06:contrast=1.03,format=yuv420p" -r 24 -c:v libx264 -profile:v high -level 4.1 -preset slow -crf 14 -maxrate 24M -bufsize 24M -g 48 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart {out}',shell=True,stdin=subprocess.PIPE)
for i in range(LO,HI,step):
    if not VID and not os.path.exists(f'{src}/{i:04d}.png'): break
    p.stdin.write(get(i).tobytes())
p.stdin.close();p.wait()

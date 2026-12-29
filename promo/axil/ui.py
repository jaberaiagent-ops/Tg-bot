from PIL import Image,ImageDraw,ImageFont
F=lambda n,s:ImageFont.truetype(n+'.ttf',s)
W,H=720,1480;im=Image.new('RGB',(W,H),(246,244,255));d=ImageDraw.Draw(im)
for y in range(620):
    k=y/620;d.line([(0,y),(W,y)],fill=(int(104+50*k),int(76+60*k),int(214+30*k)))
c=lambda t,y,f,col:d.text((W/2,y),t,font=f,fill=col,anchor='mm')
import json
LG=json.load(open('logos.json'))
def shape(polys,x0,y0,s,col,ss=4):
    q=[p for c_ in polys for p in c_];ax,ay=min(p[0] for p in q),min(p[1] for p in q);w=int((max(p[0] for p in q)-ax)*s)+2;h=int((max(p[1] for p in q)-ay)*s)+2
    import numpy as np;M=np.zeros((h*ss,w*ss),bool)
    for c_ in polys: t=Image.new('L',(w*ss,h*ss));ImageDraw.Draw(t).polygon([((x-ax)*s*ss,(y-ay)*s*ss) for x,y in c_],fill=1);M^=np.asarray(t)>0
    im.paste(Image.new('RGB',(w,h),col),(int(x0),int(y0)),Image.fromarray((M*255).astype('uint8')).resize((w,h),Image.LANCZOS));return w
o_=Image.open('a_topnod.png');b_=LG['topnod']['bb'];o_=o_.crop([int(v*4) for v in(b_[0]-1,b_[1]-1,b_[2]+1,b_[3]+1)]);k_=430/o_.width;o_=o_.resize((430,int(o_.height*k_)),Image.LANCZOS)
im.paste(Image.new('RGB',o_.size,'white'),((W-430)//2,118),o_.point(lambda v:min(255,max(0,int((v-14)*1.06)))))
c('Pocket Earn',330,F('outfit800',96),'white');c('Make your pocket sing',430,F('outfit500',42),(232,226,255))
d.rounded_rectangle([50,530,W-50,1130],50,fill='white')
d.text((405,630),'Axil Pot',font=F('outfit800',84),fill=(44,30,92),anchor='mm')
for k_,c_ in(('L',(108,70,240)),('M',(156,152,255)),('D',(205,190,245))): shape([LG['ap'][k_]],128+(min(p[0] for p in LG['ap'][k_])-1080)*.155,588+(min(p[1] for p in LG['ap'][k_])-464)*.155,.155,c_)
d=ImageDraw.Draw(im);c('USDC vault on Pharos',715,F('outfit500',40),(120,108,160))
c('~8%',860,F('outfit800',170),(108,78,220));c('target APY, variable',980,F('outfit500',42),(120,108,160))
d.line([(110,1040),(W-110,1040)],fill=(228,222,246),width=3);d.text((372,1085),'Curated by',font=F('outfit600',38),fill=(44,30,92),anchor='rm');shape(LG['axil']['p'],392,1071,.50,(110,60,235))
d=ImageDraw.Draw(im)
d.rounded_rectangle([50,1200,W-50,1350],75,fill=(108,78,220));c('Deposit',1275,F('outfit800',66),'white')
im.save('ui.png')

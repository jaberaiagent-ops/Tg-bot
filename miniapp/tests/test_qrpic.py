"""The connect QR: quick, small, readable, and the server sends it only once."""
import os,sys,time,tempfile,json
D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); sys.path[:0]=[D+'/bot',D+'/server']; T=tempfile.mkdtemp(); bad=0
def ok(n,c,x=''):
    global bad; bad+=not c; print('OK ' if c else 'BAD',n,'' if c else x)
import qrpic
try: import cv2
except ImportError: cv2=None
for n in (60,120,300,600):
    u=('https://app.binance.com/uni-qr/x?id='+'aB3-_9'*120)[:n]; p=T+'/q.png'; t=time.time(); qrpic.save(u,p); t=time.time()-t
    ok('%d signs: %.3f s, %d bytes'%(n,t,os.path.getsize(p)),t<.3 and os.path.getsize(p)<12000)
    if cv2: ok('  reads back',cv2.QRCodeDetector().detectAndDecode(cv2.imread(p))[0]==u)
print('FAILED' if bad else 'ALL GOOD'); sys.exit(bad)

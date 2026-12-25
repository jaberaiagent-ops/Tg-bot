import os,sys,urllib.request
s=os.environ["CODE"]; d="/data/code/"+s
if not os.path.isdir(d):
    for p in ["agent/"+x+".py" for x in "boss memory net run workers/__init__ workers/scout workers/builder workers/mint_line workers/reporter".split()]+["miniapp/bot/upcoming.py"]:
        b=urllib.request.urlopen("https://raw.githubusercontent.com/jaberaiagent-ops/tg-bot/"+s+"/"+p,timeout=30).read()
        q=d+".new/"+p; os.makedirs(os.path.dirname(q),exist_ok=True); open(q,"wb").write(b)
    os.rename(d+".new",d); print("code ready",flush=True)
os.execv(sys.executable,[sys.executable,"-B","-u",d+"/agent/run.py"])

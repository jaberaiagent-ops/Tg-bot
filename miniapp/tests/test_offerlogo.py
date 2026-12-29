"""Every offer on the list gets its logo, also one that is in the bot already. PD = folder with the bot files. Nothing leaves this machine."""
import io
import json
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
D = tempfile.mkdtemp()
for d in ("logos", "spool"):
    os.mkdir(D + "/" + d)
os.environ.update(APP_LOGOS=D + "/logos", APP_SPOOL=D + "/spool", AGENTBOT_OFFERS=D + "/offers.json")
sys.path[:0] = [os.environ["PD"]]
import upcoming as up  # noqa: E402

up.HERE = D
json.dump({"offers": [{"id": "inbot", "live": True, "mint_off": True}, {"id": "gone", "ended": True}]}, open(D + "/offers.json", "w"))
json.dump({"_base": ["old1"]}, open(D + "/offeralert.json", "w"))
GOT = []


def opened(r, timeout=0):
    GOT.append(r.full_url)
    return io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"x" * 50)


up.urllib.request.urlopen = opened
P = [{"id": i, "name": i.upper(), "logo_url": u} for i, u in (("inbot", "/b/1.png"), ("fresh", "/b/2.png"), ("old1", "/b/3.png"), ("evil", "https://other.test/4.png"))]
K = {"inbot": ("open", None), "fresh": ("soon", None), "old1": ("skip", None), "evil": ("soon", None)}
rows = up.publish("https://site.test/", P, K)
up.publish("https://site.test/", P, K)
bad = 0
for n, x in (("one that is in the bot already has its logo", os.path.exists(D + "/logos/inbot.png")), ("a coming one too", os.path.exists(D + "/logos/fresh.png")),
             ("each asked once, nothing from another site", GOT == ["https://site.test/b/1.png", "https://site.test/b/2.png"]),
             ("the coming list itself is as before", [r["id"] for r in rows] == ["fresh", "evil"])):
    bad += not x
    print("ok  " if x else "BAD ", n, "" if x else (GOT, rows))
shutil.rmtree(D)
print("ALL GOOD" if not bad else "BAD")
sys.exit(bool(bad))

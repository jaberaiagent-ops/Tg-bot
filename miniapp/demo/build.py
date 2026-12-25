"""Builds the clickable demo: the real app page with shim.js in place of Telegram and the server.
python3 build.py OUT.html  (needs: pip install qrcode pillow)"""
import base64, io, os, re, sys
import qrcode
H = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(H, "..", "app", "index.html"), encoding="utf-8").read()
q = qrcode.QRCode(border=3, box_size=8)
q.add_data("Vondo Pay demo - not a real login")
b = io.BytesIO(); q.make_image().save(b, "PNG")
shim = open(os.path.join(H, "shim.js"), encoding="utf-8").read().replace(
    "DEMOQR", '"data:image/png;base64,%s"' % base64.b64encode(b.getvalue()).decode())
tag = '<script src="https://telegram.org/js/telegram-web-app.js"></script>'
assert s.count(tag) == 1
s = s.replace(tag, "<script>\n%s\n</script>" % shim)
s = s.replace("<title>Vondo Pay</title>", "<title>Vondo Pay demo</title>")
s = re.sub(r'<meta name="claude:search" content="[^"]*">', '<meta name="claude:search" content="A clickable demo of a Telegram mini app for crypto task rewards, shown as a dark phone screen. You try a simulated Mint and Sell job with a printed receipt and sound, a withdrawal, a wallet-to-wallet transfer and connecting a wallet by QR. Everything is sample data and no money moves.">', s, count=1)
css = """
.dtag{position:fixed;left:50%;top:0;transform:translateX(-50%);z-index:1200;background:#f0b90b;color:#111;font:700 12px/1 system-ui,sans-serif;padding:4px 12px 5px;border-radius:0 0 9px 9px;pointer-events:none}.app{padding-top:14px}
#dmsg{position:fixed;left:16px;right:16px;top:30px;z-index:1300;margin:auto;max-width:400px;background:#f0b90b;color:#111;font:700 15px/1.4 inherit;padding:12px 16px;border-radius:14px;text-align:center}
.dask{position:fixed;inset:0;z-index:1250;background:#000a;display:grid;place-items:center;padding:28px}.dask>div{background:#2a2a2d;color:#fff;border-radius:16px;padding:20px;max-width:330px}.dask p{margin:8px 0 16px}.dask span{display:flex;justify-content:flex-end;gap:8px}.dask button{color:#6ab3f3;font-weight:700;min-height:44px;padding:0 16px}
</style>"""
i = s.index("</style>")
s = s[:i] + css + s[i + len("</style>"):]
s = s.replace('<div class="app" id="app">', '<div class="dtag">DEMO</div>\n<div class="app" id="app">', 1)
open(sys.argv[1], "w", encoding="utf-8").write(s if s.lstrip().lower().startswith("<!doctype") else "<!DOCTYPE html>\n" + s)

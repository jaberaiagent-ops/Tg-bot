import os, re, json, time, random, html, threading, urllib.request, urllib.parse, datetime, traceback
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
D = '/data'
TOKEN = open(D + '/BOT_TOKEN').read().strip()
CHAN = open(D + '/CHANNEL_ID').read().strip()
ME = os.environ.get('ME', '0x_vondo').lower()
ENV = {}
for line in open('/hermes.env', encoding='utf-8', errors='ignore'):
    m = re.match(r'\s*([A-Z_]+)\s*=\s*(.*)', line)
    if m: ENV[m.group(1)] = m.group(2).strip().strip('"').strip("'")
LLM_URL = ENV.get('DEEPSEEK_BASE_URL') or 'https://100milionseek.top/v1'
LLM_KEY = ENV.get('DEEPSEEK_API_KEY', '')
MODEL = os.environ.get('MODEL', 'deepseek-v4.1-flash-free')
BD = datetime.timezone(datetime.timedelta(hours=6))
REFS = ['Sejan71', '0x_Samir', 'zx_hey']
L = threading.Lock()

def jload(p, d):
    try: return json.load(open(D + '/' + p))
    except Exception: return d
def jsave(p, o):
    t = D + '/' + p + '.tmp'; json.dump(o, open(t, 'w')); os.replace(t, D + '/' + p)
def log(*a):
    l = datetime.datetime.now(BD).strftime('%m-%d %H:%M:%S ') + ' '.join(map(str, a)); print(l, flush=True)
    with open(D + '/bot.log', 'a') as f: f.write(l + '\n')
def lines(p):
    try: return [l.strip().strip('@') for l in open(D + '/' + p) if l.strip() and not l.startswith('#')]
    except Exception: return []

seen, fans, st = jload('seen.json', {}), jload('fans.json', {}), jload('state.json', {})
pool = {}

def tg(data):
    for i in range(3):
        try: return json.loads(urllib.request.urlopen('https://api.telegram.org/bot%s/sendMessage' % TOKEN, urllib.parse.urlencode(data).encode(), timeout=25).read())
        except Exception as e: log('tg err', e); time.sleep(3)

def send(kind, who, url, sugg):
    sugg = [x for x in sugg if x[0]][:3]
    if not sugg: return
    head = '💬 <b>REPLY</b>' if kind == 'reply' else '🎯 <b>COMMENT</b>'
    body = '%s  ·  @%s\n\n%s' % (head, html.escape(who), '\n\n'.join('<b>%d.</b> <code>%s</code>\n      ↳ <i>%s</i>' % (i + 1, html.escape(e), html.escape(b)) for i, (e, b) in enumerate(sugg)))
    kb = [[{'text': '📋 %d' % (i + 1), 'copy_text': {'text': e[:256]}} for i, (e, b) in enumerate(sugg)] + [{'text': '↗️ খুলুন', 'url': url}]]
    r = tg({'chat_id': CHAN, 'text': body, 'parse_mode': 'HTML', 'reply_markup': json.dumps({'inline_keyboard': kb}), 'disable_web_page_preview': 'true'})
    with open(D + '/sent.jsonl', 'a') as f:
        f.write(json.dumps({'t': int(time.time()), 'kind': kind, 'who': who, 'url': url, 'sugg': sugg, 'ok': bool(r and r.get('ok'))}) + '\n')

def style():
    try: return open(D + '/style.md').read()[:3000]
    except Exception: return ''

def chat(msgs, t=0.9):
    req = urllib.request.Request(LLM_URL.rstrip('/') + '/chat/completions', json.dumps({'model': MODEL, 'temperature': t, 'messages': msgs}).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + LLM_KEY})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())['choices'][0]['message']['content']

SYS = """You ghostwrite X (Twitter) replies for @%s, a crypto/web3 guy. They must be indistinguishable from a real human on crypto twitter.
- copy the vibe of the REAL example replies below: same length, slang, casing, punctuation habits
- mostly lowercase, casual, imperfect is fine, no full stop at the end
- NEVER use: em dash, semicolon, hashtags, quotation marks, "game changer", "huge", "absolutely", "great insight", "exciting", "incredible", "kudos", "indeed", "thrilled", "delve", "landscape", "testament", "remarkable", "love this", "well said", "spot on"
- never restate or summarize the post, never sound like marketing or a bot
- at most one of the options may be a question
- emoji: add 1-2 only where a real person would (hype, gm, win, funny, thanks), otherwise none. typical: 🔥🫡💯👀😂🚀🙏💪🤝
- reply in the post's language if it is not English
Style notes learned so far:
%s
Real example replies (I want to sound exactly like these, the @%s ones are mine):
%s"""

def examples():
    me = mem.get(ME, [])
    ot = [x for k, v in mem.items() if k not in (ME, '_t') and isinstance(v, list) for x in v]
    return '\n'.join(random.sample(me, min(8, len(me))) + random.sample(ot, min(14, len(ot))))

def llm(prompt):
    out = chat([{'role': 'system', 'content': SYS % (ME, style(), ME, examples())},
                {'role': 'user', 'content': prompt + '\nReturn ONLY a JSON array of 3 objects: [{"en": "the reply", "bn": "its short meaning in Bangla"}]'}])
    m = re.search(r'\[.*\]', out, re.S)
    r = []
    for x in (json.loads(m.group(0)) if m else []):
        if isinstance(x, dict) and str(x.get('en', '')).strip():
            r.append((re.sub(r'\s*—\s*', ', ', re.sub(r'\s+', ' ', str(x['en']))).strip().strip('"').rstrip('.'), str(x.get('bn', '')).strip()))
    return r

def age(t):
    try: return time.time() - datetime.datetime.fromisoformat(t['time'].replace('Z', '+00:00')).timestamp()
    except Exception: return 1e9

def reply_job(t):
    try:
        s = llm('Someone (@%s) replied to my post or comment: """%s"""\n\nWrite 3 very short replies back like crypto X people do (e.g. "yes boss", "still cooking 🔥", "appreciate it fam", or just "🫡🔥"). 1) only 1-2 emojis or 1-2 words 2) 2-5 words 3) max 10 words. Fit what they said.' % (t['user'], t['text']))
        send('reply', t['user'], t['url'], s); log('reply sent', t['url'])
    except Exception as e: log('reply err', e)

mem = jload('memory.json', {})

def learn():
    smp = [x for k, v in mem.items() if isinstance(v, list) for x in v]
    if len(smp) < 10: return
    notes = chat([{'role': 'user', 'content': 'Current style notes:\n%s\n\nReal recent replies by accounts I copy and by me (@%s):\n%s\n\nRewrite the style notes (max 1200 chars, bullets) describing exactly HOW these people reply: typical length (count words), casing, slang and recurring phrases, emoji habits, how they react to gm/alpha/news/wins, what they never do. My own replies weigh most. Output only the notes.' % (style(), ME, '\n'.join(smp)[:9000])}], 0.4).strip()
    if len(notes) > 100: open(D + '/style.md', 'w').write(notes[:3000]); log('style updated', len(notes))

def visit():
    v = [] if st.get('fl') == st.get('day') else ['https://x.com/%s/following' % ME]
    fo = jload('follows.json', [])
    for _ in range(3 if fo else 0):
        q = '(' + ' OR '.join('from:' + h for h in random.sample(fo, min(15, len(fo)))) + ') -filter:replies'
        v.append('https://x.com/search?f=live&q=' + urllib.parse.quote(q))
    v += ['https://x.com/' + p for p in random.sample(lines('profiles.txt'), min(3, len(lines('profiles.txt'))))]
    f = [u for u, ts in fans.items() if time.time() - ts < 7 * 86400]
    v += ['https://x.com/' + u for u in random.sample(f, min(3, len(f)))]
    e = jload('engaged.json', [])
    v += ['https://x.com/' + u for u in random.sample(e, min(2, len(e)))]
    v += ['https://x.com/%s/with_replies' % r for r in (lines('refs.txt') or REFS) + [ME] if time.time() - mem.get('_t', {}).get(r.lower(), 0) > 5 * 3600][:2]
    return v

def ingest(d):
    k, items, now = d.get('kind'), d.get('items') or [], int(time.time())
    with L:
        if k == 'mention':
            for t in items:
                if not t.get('id') or t['id'] in seen or t['user'].lower() == ME: continue
                seen[t['id']] = now; fans[t['user'].lower()] = now
                if age(t) < 6 * 3600 and t.get('text', '').strip(): threading.Thread(target=reply_job, args=(t,)).start()
            jsave('seen.json', seen); jsave('fans.json', fans)
        elif k == 'follows':
            fo = jload('follows.json', [])
            fo += [t['user'] for t in items if t.get('user') and t['user'] not in fo and t['user'].lower() != ME]
            jsave('follows.json', fo); st['fl'] = st.get('day'); jsave('state.json', st)
        elif k == 'post':
            src = 'following' if '/search' in d.get('url', '') else 'profile'
            for t in items:
                if not t.get('id') or t['id'] in seen or t['id'] in pool or t['user'].lower() == ME or t.get('repost') or t.get('rep') or t.get('ad'): continue
                if age(t) > 75 * 60 or len(t.get('text', '')) < 15 or st.get('authors', {}).get(t['user'].lower(), 0) >= 2: continue
                t['src'], t['found'] = src, time.time(); pool[t['id']] = t
        elif k == 'sample':
            who = d.get('url', '').split('/')[3]
            new = ['@%s: %s' % (who, t['text'][:200]) for t in items if t['user'].lower() == who.lower() and t.get('text')]
            mem[who.lower()] = list(dict.fromkeys(new + mem.get(who.lower(), [])))[:40]
            mem.setdefault('_t', {})[who.lower()] = time.time(); jsave('memory.json', mem)
            if who.lower() != ME:
                eng = jload('engaged.json', [])
                for t in items:
                    for h in re.findall(r'@(\w+)', t.get('rep', '')):
                        if h.lower() not in (ME, who.lower()) and h.lower() not in eng: eng.insert(0, h.lower())
                jsave('engaged.json', eng[:40])
        log('in', k, len(items), 'pool', len(pool))
        return {'visit': visit(), 'mention': 'https://x.com/search?f=live&q=to%3A' + ME}

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            r = json.dumps(ingest(json.loads(self.rfile.read(int(self.headers['Content-Length']))))).encode(); c = 200
        except Exception: log('err', traceback.format_exc()[-400:]); r, c = b'{}', 500
        self.send_response(c); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(r)
    def log_message(self, *a): pass

def plan(now):
    if not (now.hour >= 8 or now.hour < 2): return []
    b = now.replace(minute=0, second=0, microsecond=0)
    return sorted(b + datetime.timedelta(seconds=random.randint(60, 3540)) for _ in range(random.randint(10, 20)))

def loop():
    global st
    slots, hk = [], None
    while True:
        try:
            now = datetime.datetime.now(BD); day = now.strftime('%Y-%m-%d')
            with L:
                if st.get('day') != day: st = {'day': day, 'authors': {}, 'sent': 0}; jsave('state.json', st)
                for k in [k for k, v in pool.items() if time.time() - v['found'] > 3 * 3600]: pool.pop(k)
            if hk != now.strftime('%H'): hk = now.strftime('%H'); slots = [s for s in plan(now) if s > now]; log('hour plan', len(slots))
            if slots and now >= slots[0]:
                slots.pop(0)
                with L:
                    c = sorted(pool.values(), key=lambda t: (t['src'] != 'profile', age(t)))
                    t = c[0] if c else None
                    if t: pool.pop(t['id']); seen[t['id']] = int(time.time()); a = t['user'].lower(); st['authors'][a] = st['authors'].get(a, 0) + 1; st['sent'] += 1; jsave('state.json', st); jsave('seen.json', seen)
                if t:
                    send('comment', t['user'], t['url'], llm('Post by @%s:\n"""%s"""\n\nWrite 3 different replies I could post under it, SHORT like real X replies:\n1) 1-5 words\n2) 4-10 words\n3) 8-18 words, a small take or reaction\nReact like a human to what fits this post (gm -> casual, alpha/news -> sharp take, win -> hype).' % (t['user'], t['text'])))
                    log('comment sent', t['url'])
            if time.time() - mem.get('_l', 0) > 5 * 3600 and sum(1 for v in mem.get('_t', {}).values() if v > mem.get('_l', 0)) >= 2:
                mem['_l'] = time.time(); jsave('memory.json', mem); learn()
        except Exception: log('loop err', traceback.format_exc()[-400:])
        time.sleep(15)

threading.Thread(target=loop, daemon=True).start()
log('server up')
ThreadingHTTPServer(('', 8080), H).serve_forever()

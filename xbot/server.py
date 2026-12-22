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
pool, samples = {}, {}

def tg(data):
    for i in range(3):
        try: return json.loads(urllib.request.urlopen('https://api.telegram.org/bot%s/sendMessage' % TOKEN, urllib.parse.urlencode(data).encode(), timeout=25).read())
        except Exception as e: log('tg err', e); time.sleep(3)

def send(kind, who, text, url, sugg):
    sugg = [s for s in sugg if s][:3]
    if not sugg: return
    head = '💬 <b>REPLY</b>' if kind == 'reply' else '🎯 <b>COMMENT</b>'
    body = '%s · @%s\n<i>%s</i>\n\n%s' % (head, html.escape(who), html.escape(text[:280]),
            '\n'.join('%d. <code>%s</code>' % (i + 1, html.escape(c)) for i, c in enumerate(sugg)))
    kb = [[{'text': '📋%d' % (i + 1), 'copy_text': {'text': c[:256]}} for i, c in enumerate(sugg)] + [{'text': '↗️ খুলুন', 'url': url}]]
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

def llm(prompt):
    out = chat([{'role': 'system', 'content': 'You write short, natural X (Twitter) replies for a crypto/web3 user @0x_vondo. Sound like a real person, never like a bot or marketer. No hashtags. Max one emoji and only at the very end, often none. Never copy the post. Match the post language.\n' + style()},
                {'role': 'user', 'content': prompt}])
    m = re.search(r'\[.*\]', out, re.S)
    return [re.sub(r'\s+', ' ', str(x)).strip().strip('"') for x in (json.loads(m.group(0)) if m else []) if str(x).strip()]

def age(t):
    try: return time.time() - datetime.datetime.fromisoformat(t['time'].replace('Z', '+00:00')).timestamp()
    except Exception: return 1e9

def reply_job(t):
    try:
        s = llm('Someone (@%s) replied to my post or comment: """%s"""\n\nWrite 3 very short replies back like crypto X people do (e.g. "yes boss", "still cooking 🔥", "appreciate it fam", or just 1-2 emojis like "🫡🔥"). Option 1: only 1-2 emojis or 1-2 words. Option 2: 2-5 words. Option 3: up to 10 words, friendly. Fit what they said. Return ONLY a JSON array of 3 strings.' % (t['user'], t['text']))
        send('reply', t['user'], t['text'], t['url'], s); log('reply sent', t['url'])
    except Exception as e: log('reply err', e)

def learn():
    smp = [x for v in samples.values() for x in v]
    if len(smp) < 10: return
    notes = chat([{'role': 'user', 'content': 'Current style notes:\n%s\n\nRecent real replies/posts by reference accounts and by me (@%s):\n%s\n\nUpdate the style notes (max 1500 chars, bullet points) describing HOW to comment like these people: typical length (most are very short), tone, common words/phrases, when to be short vs add a thought, what to avoid. Give extra weight to my own replies. Output only the notes.' % (style(), ME, '\n'.join(smp)[:9000])}], 0.5).strip()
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
    if st.get('learned') != st.get('day'):
        v += ['https://x.com/%s/with_replies' % r for r in (lines('refs.txt') or REFS) + [ME] if r.lower() not in samples]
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
            samples[who.lower()] = ['@%s: %s' % (who, t['text'][:200]) for t in items if t['user'].lower() == who.lower() and t.get('text')][:25]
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
                if st.get('day') != day: st = {'day': day, 'authors': {}, 'sent': 0, 'learned': st.get('learned')}; jsave('state.json', st)
                for k in [k for k, v in pool.items() if time.time() - v['found'] > 3 * 3600]: pool.pop(k)
            if hk != now.strftime('%H'): hk = now.strftime('%H'); slots = [s for s in plan(now) if s > now]; log('hour plan', len(slots))
            if slots and now >= slots[0]:
                slots.pop(0)
                with L:
                    c = sorted(pool.values(), key=lambda t: (t['src'] != 'profile', age(t)))
                    t = c[0] if c else None
                    if t: pool.pop(t['id']); seen[t['id']] = int(time.time()); a = t['user'].lower(); st['authors'][a] = st['authors'].get(a, 0) + 1; st['sent'] += 1; jsave('state.json', st); jsave('seen.json', seen)
                if t:
                    send('comment', t['user'], t['text'], t['url'], llm('Post by @%s:\n"""%s"""\n\nWrite 3 different replies I could post under it. Keep them SHORT like real X replies:\n1) 2-6 words\n2) one line, under 12 words\n3) under 22 words, adds a small thought or question\nDecide like a human what fits this post (gm post -> casual, alpha/news -> sharp take). Return ONLY a JSON array of 3 strings.' % (t['user'], t['text'])))
                    log('comment sent', t['url'])
            if st.get('learned') != day and len(samples) >= 3:
                st['learned'] = day; jsave('state.json', st); learn(); samples.clear()
        except Exception: log('loop err', traceback.format_exc()[-400:])
        time.sleep(15)

threading.Thread(target=loop, daemon=True).start()
log('server up')
ThreadingHTTPServer(('', 8080), H).serve_forever()

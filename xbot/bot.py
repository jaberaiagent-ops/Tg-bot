import os, re, json, time, random, html, urllib.request, urllib.parse, datetime, traceback
from playwright.sync_api import sync_playwright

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

def jload(p, d):
    try: return json.load(open(D + '/' + p))
    except Exception: return d
def jsave(p, o):
    t = D + '/' + p + '.tmp'; json.dump(o, open(t, 'w')); os.replace(t, D + '/' + p)
def log(*a):
    l = datetime.datetime.now(BD).strftime('%m-%d %H:%M:%S ') + ' '.join(map(str, a)); print(l, flush=True)
    with open(D + '/bot.log', 'a') as f: f.write(l + '\n')
def readlines(p):
    try: return [l.strip() for l in open(D + '/' + p) if l.strip() and not l.startswith('#')]
    except Exception: return []

seen = jload('seen.json', {})  # status_id -> ts
fans = jload('fans.json', {})  # people who reply to me -> ts

def tg(method, data):
    d = urllib.parse.urlencode(data).encode()
    for i in range(3):
        try:
            return json.loads(urllib.request.urlopen('https://api.telegram.org/bot%s/%s' % (TOKEN, method), d, timeout=25).read())
        except Exception as e:
            log('tg err', e); time.sleep(3)

def send(kind, who, text, url, sugg, extra=''):
    sugg = [s for s in sugg if s][:3]
    if not sugg: return
    head = '💬 <b>REPLY</b>' if kind == 'reply' else '🎯 <b>COMMENT</b>'
    body = '%s · @%s%s\n<i>%s</i>\n\n%s' % (head, html.escape(who), extra, html.escape(text[:280]),
            '\n'.join('%d. <code>%s</code>' % (i + 1, html.escape(c)) for i, c in enumerate(sugg)))
    kb = [[{'text': '📋%d' % (i + 1), 'copy_text': {'text': c[:256]}} for i, c in enumerate(sugg)] + [{'text': '↗️ খুলুন', 'url': url}]]
    r = tg('sendMessage', {'chat_id': CHAN, 'text': body, 'parse_mode': 'HTML', 'reply_markup': json.dumps({'inline_keyboard': kb}), 'disable_web_page_preview': 'true'})
    with open(D + '/sent.jsonl', 'a') as f:
        f.write(json.dumps({'t': int(time.time()), 'kind': kind, 'who': who, 'url': url, 'text': text, 'sugg': sugg, 'ok': bool(r and r.get('ok'))}) + '\n')

def style():
    try: return open(D + '/style.md').read()[:3000]
    except Exception: return ''

def llm(prompt):
    req = urllib.request.Request(LLM_URL.rstrip('/') + '/chat/completions', json.dumps({
        'model': MODEL, 'temperature': 0.9, 'messages': [
            {'role': 'system', 'content': 'You write short, natural X (Twitter) replies for a crypto/web3 user @0x_vondo. Sound like a real person, never like a bot or marketer. No hashtags. Max one emoji and only at the very end, often none. Never copy the post. Match the post language (English post -> English).\n' + style()},
            {'role': 'user', 'content': prompt}]}).encode(), headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + LLM_KEY})
    out = json.loads(urllib.request.urlopen(req, timeout=90).read())['choices'][0]['message']['content']
    m = re.search(r'\[.*\]', out, re.S)
    arr = json.loads(m.group(0)) if m else []
    return [re.sub(r'\s+', ' ', str(x)).strip().strip('"') for x in arr if str(x).strip()]

def sugg_comment(author, text):
    return llm('Post by @%s:\n"""%s"""\n\nWrite 3 different replies I could post under it. Keep them SHORT like real X replies:\n1) 2-6 words\n2) one line, under 12 words\n3) under 22 words, adds a small thought or question\nDecide like a human what fits this post (gm post -> casual, alpha/news -> sharp take).\nReturn ONLY a JSON array of 3 strings.' % (author, text))

def sugg_reply(author, text, mine):
    return llm('Someone (@%s) replied to my post or comment.\nMy post: """%s"""\nTheir reply: """%s"""\n\nWrite 3 very short replies back like crypto X people do (e.g. "yes boss", "still cooking 🔥", "appreciate it fam", or just 1-2 emojis like "🫡🔥"). Option 1: only 1-2 emojis or 1-2 words. Option 2: 2-5 words. Option 3: up to 10 words, friendly. Fit what they said. Return ONLY a JSON array of 3 strings.' % (author, mine[:400], text))

JS = r'''() => [...document.querySelectorAll('article[data-testid="tweet"]')].map(a => {
  const t = a.querySelector('time'); const l = t ? t.closest('a') : null;
  const tx = a.querySelector('[data-testid="tweetText"]');
  const sc = a.querySelector('[data-testid="socialContext"]');
  const rep = [...a.querySelectorAll('div')].find(d => d.innerText && d.innerText.startsWith('Replying to') && d.innerText.length < 200);
  return {href: l ? l.getAttribute('href') : '', time: t ? t.getAttribute('datetime') : '', text: tx ? tx.innerText : '',
          ctx: sc ? sc.innerText : '', rep: rep ? rep.innerText : '', ad: /\bAd\b|Promoted/.test(a.innerText.slice(0, 400))};
})'''

def parse(page):
    out = []
    if not page.query_selector('article'): log('no tweets', page.url, page.title()[:60])
    for x in page.evaluate(JS):
        m = re.match(r'^/([^/]+)/status/(\d+)', x['href'] or '')
        if not m or x['ad']: continue
        try: age = time.time() - datetime.datetime.fromisoformat(x['time'].replace('Z', '+00:00')).timestamp()
        except Exception: age = 1e9
        out.append({'user': m.group(1), 'id': m.group(2), 'url': 'https://x.com/%s/status/%s' % (m.group(1), m.group(2)),
                    'text': x['text'], 'age': age, 'repost': 'repost' in x['ctx'].lower(), 'rep': x['rep']})
    return out

def human_scroll(page, n):
    for _ in range(n):
        page.mouse.wheel(0, random.randint(500, 900)); page.wait_for_timeout(random.randint(1200, 2600))

def logged_in(page):
    return '/home' in page.url or '/notifications' in page.url or bool(page.query_selector('[data-testid="SideNav_AccountSwitcher_Button"]'))

def check_replies(page, mine_cache):
    page.goto('https://x.com/notifications/mentions', wait_until='domcontentloaded'); page.wait_for_timeout(random.randint(4000, 6000))
    if 'login' in page.url: return False
    ps = parse(page); log('mentions', len(ps), page.url)
    for t in ps:
        if t['id'] in seen or t['user'].lower() == ME: continue
        seen[t['id']] = int(time.time()); fans[t['user'].lower()] = int(time.time())
        if t['age'] > 6 * 3600 or not t['text'].strip(): continue
        try:
            s = sugg_reply(t['user'], t['text'], mine_cache.get('last', ''))
            send('reply', t['user'], t['text'], t['url'], s)
            log('reply sent', t['url'])
        except Exception as e: log('reply llm err', e)
    jsave('seen.json', seen); jsave('fans.json', fans)
    return True

def collect(page, pool, daily):
    srcs = []
    profs = readlines('profiles.txt')
    if profs:
        for p in random.sample(profs, min(3, len(profs))):
            srcs.append(('list', 'https://x.com/' + p.strip('@').split('/')[-1]))
    f = [u for u, ts in fans.items() if time.time() - ts < 7 * 86400]
    for u in random.sample(f, min(3, len(f))): srcs.append(('fan', 'https://x.com/' + u))
    e = jload('engaged.json', [])
    for u in random.sample(e, min(2, len(e))): srcs.append(('ref', 'https://x.com/' + u))
    srcs.append(('following', 'FOLLOWING'))
    for src, s in srcs:
        if s == 'FOLLOWING':
            page.goto('https://x.com/home', wait_until='domcontentloaded'); page.wait_for_timeout(4000)
            tab = page.query_selector('a[role="tab"]:has-text("Following"), [role="tab"]:has-text("Following")')
            if tab: tab.click(); page.wait_for_timeout(4000)
        else:
            page.goto(s, wait_until='domcontentloaded'); page.wait_for_timeout(4000)
        got = []
        for _ in range(3):
            got += parse(page); human_scroll(page, 2)
        log('src', src, len(got), [int(t['age'] / 60) for t in got[:8]], sum(1 for t in got if t['rep']))
        for t in got:
            if t['id'] in seen or t['id'] in pool or t['user'].lower() == ME or t['repost'] or t['rep']: continue
            if t['age'] > 75 * 60 or len(t['text']) < 15: continue
            if daily.get(t['user'].lower(), 0) >= 2: continue
            t['src'] = src; t['found'] = time.time()
            pool[t['id']] = t
        page.wait_for_timeout(random.randint(3000, 7000))
    for k in [k for k, v in pool.items() if time.time() - v['found'] + v['age'] > 3 * 3600]: pool.pop(k)

REFS = ['Sejan71', '0x_Samir', 'zx_hey']
def learn(page):
    refs = readlines('refs.txt') or REFS
    samples, eng = [], {}
    for r in refs + [ME]:
        try:
            page.goto('https://x.com/%s/with_replies' % r.strip('@'), wait_until='domcontentloaded'); page.wait_for_timeout(5000)
            got = []
            for _ in range(4): got += parse(page); human_scroll(page, 2)
            mine = [t['text'] for t in got if t['user'].lower() == r.strip('@').lower() and t['text'].strip()]
            if r != ME:
                for t in got:
                    for h in re.findall(r'@(\w+)', t['rep']):
                        if h.lower() not in (ME, r.lower()): eng[h.lower()] = eng.get(h.lower(), 0) + 1
            samples += ['@%s: %s' % (r, x[:200]) for x in dict.fromkeys(mine)][:25]
        except Exception as e: log('learn err', r, e)
    if eng: jsave('engaged.json', sorted(eng, key=eng.get, reverse=True)[:40])
    if len(samples) < 10: return
    open(D + '/samples.txt', 'w').write('\n'.join(samples))
    req = urllib.request.Request(LLM_URL.rstrip('/') + '/chat/completions', json.dumps({'model': MODEL, 'messages': [{'role': 'user', 'content':
        'Current style notes:\n%s\n\nRecent real replies/posts by reference accounts and by me (@%s):\n%s\n\nUpdate the style notes (max 1500 chars, bullet points) describing HOW to comment like these people: typical length (most are very short), tone, common words/phrases, when to be short vs add a thought, what to avoid. Give extra weight to my own replies. Output only the notes.' % (style(), ME, '\n'.join(samples)[:9000])}]}).encode(),
        headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + LLM_KEY})
    notes = json.loads(urllib.request.urlopen(req, timeout=120).read())['choices'][0]['message']['content'].strip()
    if len(notes) > 100:
        open(D + '/style.md', 'w').write(notes[:3000]); log('style updated', len(notes))

def active(now):
    return now.hour >= 8 or now.hour < 2

def plan_hour(now):
    if not active(now): return []
    n = random.randint(10, 20)
    base = now.replace(minute=0, second=0, microsecond=0)
    return sorted(base + datetime.timedelta(seconds=random.randint(60, 3540)) for _ in range(n))

def plain_login():
    import glob, sqlite3, shutil, subprocess
    if os.path.exists(D + '/LOGGED'): return
    exe = glob.glob('/ms-playwright/chromium-*/chrome-linux/chrome')[0]
    for f in glob.glob(D + '/chrome/Singleton*'): os.remove(f)
    p = subprocess.Popen([exe, '--no-sandbox', '--password-store=basic', '--use-mock-keychain', '--no-first-run',
                          '--user-data-dir=' + D + '/chrome', '--lang=en-US', '--start-maximized', 'https://x.com/i/flow/login'])
    log('plain chrome open for login')
    while True:
        time.sleep(15)
        try:
            shutil.copy(D + '/chrome/Default/Cookies', '/tmp/ck')
            if sqlite3.connect('/tmp/ck').execute("select count(*) from cookies where name='auth_token' and host_key like '%x.com'").fetchone()[0]: break
        except Exception: pass
    log('login detected'); time.sleep(20); p.terminate(); p.wait(); time.sleep(3)
    open(D + '/LOGGED', 'w').write('1')

def main():
    plain_login()
    st = jload('state.json', {})
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(D + '/chrome', headless=False, viewport={'width': 1280, 'height': 860},
                                                   args=['--disable-blink-features=AutomationControlled', '--lang=en-US'], locale='en-US')
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto('https://x.com/home', wait_until='domcontentloaded'); page.wait_for_timeout(6000)
        warned = False
        while not logged_in(page) or 'login' in page.url or 'flow' in page.url:
            if not warned:
                log('NOT LOGGED IN, waiting for login via noVNC'); warned = True
            time.sleep(20)
            try:
                if 'x.com/home' in page.url and logged_in(page): break
            except Exception: pass
        log('logged in')
        pool, slots, slot_hour, next_mentions, next_collect = {}, [], None, 0, 0
        mine = {}
        while True:
            try:
                now = datetime.datetime.now(BD)
                day = now.strftime('%Y-%m-%d')
                if st.get('day') != day: st = {'day': day, 'authors': {}, 'sent': 0, 'learned': st.get('learned')}
                hk = now.strftime('%Y-%m-%d %H')
                if slot_hour != hk:
                    slot_hour = hk; slots = [s for s in plan_hour(now) if s > now]
                    log('hour plan', len(slots))
                if time.time() >= next_mentions:
                    if not check_replies(page, mine): log('logged out?')
                    next_mentions = time.time() + random.randint(150, 300)
                if active(now) and time.time() >= next_collect and len(pool) < 40:
                    collect(page, pool, st['authors']); next_collect = time.time() + random.randint(400, 800)
                    log('pool', len(pool))
                if slots and now >= slots[0]:
                    slots.pop(0)
                    cands = sorted(pool.values(), key=lambda t: (['list', 'fan', 'ref', 'following'].index(t['src']), t['age'] + time.time() - t['found']))
                    if cands:
                        t = cands[0]; pool.pop(t['id']); seen[t['id']] = int(time.time())
                        s = sugg_comment(t['user'], t['text'])
                        send('comment', t['user'], t['text'], t['url'], s)
                        a = t['user'].lower(); st['authors'][a] = st['authors'].get(a, 0) + 1; st['sent'] = st.get('sent', 0) + 1
                        jsave('state.json', st); jsave('seen.json', seen)
                        log('comment sent', t['url'])
                if st.get('learned') != day and (now.hour in (4, 5) or not os.path.exists(D + '/style.md')):
                    st['learned'] = day; jsave('state.json', st)
                    try: learn(page)
                    except Exception as e: log('learn fail', e)
                if len(seen) > 20000:
                    for k in sorted(seen, key=seen.get)[:5000]: seen.pop(k)
            except Exception:
                log('loop err', traceback.format_exc()[-600:])
                time.sleep(30)
            time.sleep(15)

main()

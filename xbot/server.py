import os, re, json, time, random, html, threading, urllib.request, urllib.parse, urllib.error, datetime, traceback, hashlib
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
def setlines(p, xs): open(D + '/' + p, 'w').write('\n'.join(xs) + '\n')
def refs(): return lines('refs.txt') or REFS
def targets(): return [x.lower() for x in lines('targets.txt')]
def refs_l(): return [x.lower() for x in refs()]

seen, fans, st, recent = jload('seen.json', {}), jload('fans.json', {}), jload('state.json', {}), jload('recent.json', [])
sentu, rr = set(), jload('rr.json', {})
try: sentu = {json.loads(x).get('url') for x in open(D + '/sent.jsonl')}
except Exception: pass
def once(root, user):
    k = '%s:%s' % (root, user.lower())
    if time.time() - rr.get(k, 0) < 3 * 86400: return False
    rr[k] = time.time(); [rr.pop(x) for x in [x for x, v in rr.items() if time.time() - v > 7 * 86400]]; jsave('rr.json', rr); return True
for k, v in list(fans.items()):
    if not isinstance(v, dict): fans[k] = {'p': 3, 't': v, 'f': v}
mem = jload('memory.json', {})
if 'r' not in mem: mem = {'r': {k: v for k, v in mem.items() if isinstance(v, list)}, 'p': {}, 't': mem.get('_t', {}), 'l': mem.get('_l', 0)}
pool, need, pend, vis, ping = jload('pool.json', {}), {}, {}, {}, [0]
rq, circ, cids, myp = jload('rq.json', []), jload('circle.json', {}), {}, jload('myposts.json', {})
for v in pool.values(): v.pop('asked', None)
def qsave(): jsave('pool.json', pool); jsave('rq.json', rq)
def enq(t, parent='', oth=()):
    rq.append([t, parent, list(oth)]); jsave('rq.json', rq)
def ago(t):
    m = int(age(t) / 60)
    return '⏱ %s' % ('%dমি' % m if m < 60 else '%dঘ' % (m // 60)) if m < 1e6 else ''

def tg(method, data):
    for i in range(3):
        try: return json.loads(urllib.request.urlopen('https://api.telegram.org/bot%s/%s' % (TOKEN, method), urllib.parse.urlencode(data).encode(), timeout=25).read())
        except Exception as e: log('tg err', e); time.sleep(3)
def say(text): tg('sendMessage', {'chat_id': CHAN, 'text': text, 'parse_mode': 'HTML', 'disable_web_page_preview': 'true'})

def badge(u, ver=False):
    u, f, b = u.lower(), fans.get(u.lower()), []
    if u in refs_l(): b.append('📚 রেফ')
    if u in targets(): b.append('🎯 টার্গেট')
    if f and f['p'] >= 6: b.append('👥 %d' % f['p'])
    elif f and time.time() - f.get('f', 0) < 3 * 86400: b.append('🆕 নতুন')
    if ver: b.append('⭐')
    return ' · '.join(b)

def extra(t):
    b = []
    if t.get('refhit'): b.append('⭐ @%s এখানে আছে' % t['refhit'][0])
    return '\n'.join(b)

def card(kind, who, sugg, bd='', style='a'):
    ic = {'reply': '💬', 'post': '📝'}.get(kind, '🎯'); E = html.escape
    lab = {'reply': 'রিপ্লাই', 'post': 'পোস্ট'}.get(kind, 'কমেন্ট')
    head = '%s <b>%s</b> → <b>@%s</b>%s' % (ic, lab, E(who), (' · ' + ' · '.join(x for x in bd.split('\n') if x)) if bd else '')
    if style == 'b':  # meanings folded
        return head + '\n' + '\n'.join('<code>%s</code>' % E(e) for e, b in sugg) + '\n<blockquote expandable>' + '\n'.join('%d. %s' % (i + 1, E(b)) for i, (e, b) in enumerate(sugg)) + '</blockquote>'
    if style == 'c':  # one line each
        return head + '\n' + '\n'.join('<code>%s</code>  <i>%s</i>' % (E(e), E(b)) for e, b in sugg)
    return head + '\n\n' + '\n\n'.join('<code>%s</code>\n↳ %s' % (E(e), E(b)) for e, b in sugg)

def send(kind, who, url, sugg, bd=''):
    sugg = [x for x in sugg if x[0]][:3 if kind == 'post' else 2]
    if not sugg or (url in sentu and kind != 'post'): return False
    sentu.add(url)
    body = card(kind, who, sugg, bd, st.get('card', 'a'))
    kb = [[{'text': '📋 %d' % (i + 1), 'copy_text': {'text': e}} for i, (e, b) in enumerate(sugg) if len(e) <= 256] + [{'text': '↗️ পোস্ট খুলুন', 'url': url}]]
    r = tg('sendMessage', {'chat_id': CHAN, 'text': body, 'parse_mode': 'HTML', 'reply_markup': json.dumps({'inline_keyboard': kb}), 'disable_web_page_preview': 'true'})
    recent.extend(e for e, b in sugg); del recent[:-150]; jsave('recent.json', recent)
    with open(D + '/sent.jsonl', 'a') as f:
        f.write(json.dumps({'t': int(time.time()), 'kind': kind, 'who': who, 'url': url, 'sugg': sugg, 'ok': bool(r and r.get('ok'))}) + '\n')
    return bool(r and r.get('ok'))

def rd(p):
    try: return open(D + '/' + p).read()[:3000]
    except Exception: return ''

def chat(msgs, t=0.9):
    req = urllib.request.Request(LLM_URL.rstrip('/') + '/chat/completions', json.dumps({'model': MODEL, 'temperature': t, 'messages': msgs}).encode(),
                                 headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + LLM_KEY})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())['choices'][0]['message']['content']

SYS = """You ghostwrite X (Twitter) replies for @%s, a crypto/web3 guy. They must be indistinguishable from a real human on crypto twitter.
- read the post/comment carefully and react to what it actually says (answer questions, thank compliments, joke back, add a real take)
- copy the vibe of the REAL example replies below: same length, slang, casing, punctuation habits, how they talk to projects vs normal users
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
    r = mem['r']; me = r.get(ME, []); ot = [x for k, v in r.items() if k != ME for x in v]
    px = [x for v in mem.get('x', {}).values() for x in v]
    return '\n'.join(random.sample(me, min(8, len(me))) + random.sample(ot, min(12, len(ot)))) + ('\nReal examples of WHAT they reply to WHICH kind of post (study these most):\n' + '\n'.join(random.sample(px, min(12, len(px)))) if px else '')

def parse(out):
    m, r, used = re.search(r'\[.*\]', out, re.S), [], {x.lower() for x in recent}
    for x in (json.loads(m.group(0)) if m else []):
        if isinstance(x, dict) and str(x.get('en', '')).strip():
            e = re.sub(r'\s*—\s*', ', ', re.sub(r'[ \t]+', ' ', str(x['en']))).strip().strip('"').rstrip('.')
            if e.lower() not in used: r.append((e, str(x.get('bn', '')).strip()))
    return r

def llm(prompt):
    return parse(chat([{'role': 'system', 'content': SYS % (ME, rd('style.md'), ME, examples())},
                       {'role': 'user', 'content': prompt + '\nDo not reuse any of these recent lines: ' + ' | '.join(recent[-25:]) + '\nReturn ONLY a JSON array of 2 objects: [{"en": "the reply", "bn": "its plain simple meaning in Bangla"}]'}]))

def age(t):
    try: return time.time() - datetime.datetime.fromisoformat(t['time'].replace('Z', '+00:00')).timestamp()
    except Exception: return 1e9

def spam(t):
    x = t.get('text', '').lower()
    return bool(re.search(r'dm me|check my (bio|pin)|promo|whatsapp|t\.me/|follow back|f4f|send me', x)) or ('http' in x and len(x.split()) < 6)

def addfan(u, p):
    k = u.lower()
    if k == ME: return
    if k not in fans: fans[k] = {'p': 0, 't': 0, 'f': time.time()}; st['newf'] = st.get('newf', 0) + 1
    fans[k]['p'] += p; fans[k]['t'] = time.time()

def others(items, skip=()):
    return ['@%s: %s' % (a['user'], a['text'][:200]) for a in items if a['user'].lower() != ME and a['id'] not in skip and a.get('text') and not a.get('ad')][:10]

def reply_job(t, parent='', oth=()):
    try:
        ctx = ('My post: """%s"""\n\n' % parent[:600]) if parent else ''
        if oth: ctx += 'Other replies under my post (only to understand the context):\n%s\n\n' % '\n'.join(oth[:6])
        s = llm(ctx + '@%s replied to me: """%s"""\n\nWrite 2 short replies back as me, like crypto X people do (e.g. "yes boss", "still cooking 🔥", "appreciate it fam"). 1) short: 1-4 words (may be with 1-2 emojis) 2) medium: 5-12 words, responds to what they actually said.' % (t['user'], t['text']))
        if send('reply', t['user'], t['url'], s, badge(t['user'], t.get('ver'))): st['rep'] = st.get('rep', 0) + 1; log('reply sent', t['url'])
        else: log('reply not sent', t['url'])
    except Exception as e:
        log('reply err', e)
        if t.get('_try', 0) < 2: t['_try'] = t.get('_try', 0) + 1; enq(t, parent, oth)

def comment(t):
    f, u = fans.get(t['user'].lower()), t['user'].lower()
    rel = 'This author is a loyal supporter of mine (likes/replies to me often), be warm like a friend.' if f and f['p'] >= 6 else \
          'I want to connect with this author, be friendly and add value.' if u in targets() else \
          'Big/verified account or project, be sharp and relevant, never beg.' if t.get('ver') else ''
    ctx = ''
    if t.get('vid'): ctx += '\nThe post has a VIDEO you cannot see%s. Work out what it shows from the text and the comments, and only say things those make clear, never invent what is in the video.' % ((' (description: %s)' % t['alt'][:300]) if t.get('alt') else '')
    if t.get('others'): ctx += '\nWhat other people commented under it (ONLY to understand the post, do NOT copy them or sound like them):\n' + '\n'.join(t['others'])
    if t.get('refc'): ctx += '\nPeople whose style I copy also commented here, match their tone but do not copy:\n' + '\n'.join(t['refc'])
    known = u in refs_l() or u in targets() or (f and f['p'] >= 6) or circ.get(u, {}).get('n', 0) >= 3
    gate = 'FIRST decide: is this post about crypto / web3 / blockchain / tokens / trading / airdrops / NFTs / DeFi / crypto projects or crypto AI agents%s? If it is NOT (politics, sports, religion, general news, entertainment, personal life, ads for other things), return exactly [] and nothing else.\n\n' % (', or a gm/gn/casual community post by a crypto account' if known else '')
    s = llm(gate + 'Post by @%s:\n"""%s"""\n%s%s\n\nWrite 2 different replies I could post under it, SHORT like real X replies:\n1) short: 2-6 words\n2) medium: 7-15 words, a small take or reaction\nReact like a human to what fits this post (gm -> casual, alpha/news -> sharp take, win -> hype, project update -> relevant take). Write like the example replies of the people I copy.' % (t['user'], t['text'][:1500], rel, ctx))
    if send('comment', t['user'], t['url'], s, '\n'.join(x for x in (badge(t['user'], t.get('ver')), extra(t), ago(t)) if x)): st['com'] = st.get('com', 0) + 1; log('comment sent', t['url']); return True
    log('comment skipped (not crypto or empty)', t['url']); return False

def learn():
    smp = [x for v in mem['r'].values() for x in v]
    if len(smp) >= 10:
        n = chat([{'role': 'user', 'content': 'Current style notes:\n%s\n\nReal recent replies by accounts I copy and by me (@%s):\n%s\n\nRewrite the style notes (max 2200 chars, bullets) describing exactly HOW these people reply: typical length (count words), casing, slang and recurring phrases, emoji habits, how they talk to projects vs normal users, a short section per post type (gm/gn, giveaway, project update, alpha/news, win/pnl, meme, question, personal) saying what they typically reply to it with 2 real examples each, what they never do. My own replies weigh most. Output only the notes.' % (rd('style.md'), ME, ('\n'.join(smp)[:6000] + '\nPost => reply pairs:\n' + '\n'.join(x for v in mem.get('x', {}).values() for x in v)[:5000]))}], 0.4).strip()
        if len(n) > 100: open(D + '/style.md', 'w').write(n[:3000]); log('style updated')
    ps = [x for v in mem['p'].values() for x in v]
    if len(ps) >= 8:
        n = chat([{'role': 'user', 'content': 'Real recent posts by crypto X accounts I want to be like:\n%s\n\nWrite a playbook (max 2000 chars, bullets) of HOW they write posts: post types (giveaway, campaign join, alpha, gm, thread, meme, project shill), hooks/first lines, structure and line breaks, length, emojis, hashtags/tags, CTAs, posting tricks for engagement. Output only the playbook.' % '\n'.join(ps)[:9000]}], 0.4).strip()
        if len(n) > 100: open(D + '/playbook.md', 'w').write(n[:4000]); log('playbook updated')

def write_post(topic):
    ps = [x for v in mem['p'].values() for x in v]
    out = chat([{'role': 'system', 'content': 'You write X posts for @%s, a crypto/web3 creator. Write exactly like real crypto X people (no AI tone, no em dash, no "excited to announce"). Playbook:\n%s\nReal example posts:\n%s' % (ME, rd('playbook.md'), '\n'.join(random.sample(ps, min(12, len(ps)))))},
                {'role': 'user', 'content': 'Write 3 different X posts about: %s\nKeep each under 270 characters, use line breaks like real posts. Return ONLY a JSON array of 3 objects: [{"en": "the post", "bn": "short meaning in Bangla"}]' % topic}])
    send('post', ME, 'https://x.com/compose/post', parse(out))

def cmd(text):
    p = text.strip().split()
    if not p: return
    c, hs = p[0].split('@')[0].lower(), [x.strip('@') for x in p[1:] if re.match(r'@?\w{1,15}$', x)]
    if c in ('/ref', '/unref', '/target', '/untarget'):
        f = 'refs.txt' if 'ref' in c else 'targets.txt'
        cur = lines(f) or (REFS if f == 'refs.txt' else [])
        low = [h.lower() for h in hs]
        cur = [x for x in cur if x.lower() not in low] if c.startswith('/un') else cur + [h for h in hs if h.lower() not in [x.lower() for x in cur]]
        setlines(f, cur); say('✅ %s: %s' % ('রেফারেন্স' if 'ref' in c else 'টার্গেট', ', '.join('@' + x for x in cur) or 'খালি'))
    elif c == '/list':
        top = sorted(fans.items(), key=lambda x: -x[1]['p'])[:10]
        say('📚 রেফারেন্স: %s\n🎯 টার্গেট: %s\n👥 সেরা সাপোর্টার: %s\n📊 আজ: রিপ্লাই %d · কমেন্ট %d' % (', '.join(refs()), ', '.join(targets()) or '-', ', '.join('%s(%d)' % (k, v['p']) for k, v in top), st.get('rep', 0), st.get('com', 0)))
    elif c == '/post' and len(p) > 1: threading.Thread(target=write_post, args=(' '.join(p[1:]),)).start()
    elif c == '/queue':
        say('📦 জমা আছে\n💬 রিপ্লাই: %d\n🎯 কমেন্ট (পড়া শেষ): %d\n📖 পড়া বাকি: %d\n%s' % (len(rq), sum(1 for v in pool.values() if v.get('read')), sum(1 for v in pool.values() if not v.get('read')), '⏸ থামানো আছে' if st.get('paused') else ('🟢 অনলাইন' if time.time() - ping[0] < 600 else '🌙 অফলাইন, ধীরে পাঠাচ্ছে')))
    elif c == '/card' and len(p) > 1 and p[1].lower() in ('a', 'b', 'c'):
        st['card'] = p[1].lower(); jsave('state.json', st); say('✅ কার্ড ডিজাইন: ' + st['card'].upper())
    elif c == '/circle':
        top = sorted(circ.items(), key=lambda x: -x[1]['n'])[:30]
        say('🔁 নিয়মিত পোস্ট করে (%d জন জমা)\n%s' % (len(circ), ', '.join('%s(%d)' % (u, v['n']) for u, v in top)))
    elif c in ('/pause', '/resume'):
        st['paused'] = c == '/pause'; jsave('state.json', st); say('⏸ কার্ড পাঠানো থামানো হলো। চালু করতে /resume' if st['paused'] else '▶️ আবার চালু')
    elif c == '/help': say('/ref @নাম · /unref @নাম\n/target @নাম · /untarget @নাম\n/list · /circle · /queue · /pause · /resume\n/card a|b|c · /post বিষয়')

def tgpoll():
    while True:
        try:
            r = json.loads(urllib.request.urlopen('https://api.telegram.org/bot%s/getUpdates?timeout=50&offset=%d' % (TOKEN, st.get('off', 0)), timeout=70).read())
            for u in r.get('result', []):
                st['off'] = u['update_id'] + 1
                m = u.get('channel_post') or u.get('message') or {}
                if str(m.get('chat', {}).get('id')) == CHAN: cmd(m.get('text') or '')
            jsave('state.json', st)
        except urllib.error.HTTPError as e: log('poll', e.code); time.sleep(600 if e.code == 409 else 30)
        except Exception as e: log('poll err', e); time.sleep(30)

def visit():
    now = time.time()
    v = ['https://x.com/%s/with_replies' % r for r in refs() if now - mem['t'].get(r.lower(), 0) > 20 * 3600][:2]
    top = [k for k, f in sorted(fans.items(), key=lambda x: -x[1]['p']) if now - f['t'] < 14 * 86400][:20]
    for grp, n in ((top, 3), (targets(), 2), (refs_l(), 1), (jload('engaged.json', []), 1)):
        c = [u for u in grp if now - vis.get(u, 0) > 2 * 3600]
        v += ['https://x.com/' + u for u in random.sample(c, min(n, len(c)))]
    return v

def ingest(d):
    k, url, items, now = d.get('kind'), d.get('url', ''), d.get('items') or [], time.time()
    with L:
        ping[0] = now
        if k == 'reply':
            for t in items:
                if t.get('id') and t['id'] not in seen and t['user'].lower() != ME and age(t) < 3 * 86400:
                    seen[t['id']] = int(now)
                    if not spam(t): addfan(t['user'], 3); pend[t['id']] = (t, now); need[t['url']] = ('reply', t['id'], now)
        elif k == 'mine':
            mine = sorted([t for t in items if t['user'].lower() == ME and not t.get('rep') and not t.get('repost')], key=age)[:6]
            for t in mine:
                myp[t['id']] = int(now)
                if now - vis.get(t['id'], 0) > 50 * 60: vis[t['id']] = now; need[t['url']] = ('thread', t['id'], now)
            for x in sorted(myp, key=myp.get)[:-300]: myp.pop(x)
            jsave('myposts.json', myp)
        elif k == 'ctx':
            pu, data, _ = need.pop(url, (None, None, 0))
            api = any(a.get('conv') for a in items); by = {a['id']: a for a in items}
            if pu == 'reply' and api:
                t = by.get(data) or (pend.get(data) or (None,))[0]
                if data not in by and data in pend and pend[data][0].get('_n', 0) < 3:
                    pend[data][0]['_n'] = pend[data][0].get('_n', 0) + 1; need[url] = ('reply', data, now); log('reply page not loaded, retry', url)
                elif t:
                    pend.pop(data, None); root = by.get(t.get('conv'))
                    mine = (root['user'].lower() == ME) if root else (t.get('conv') in myp)
                    ans = any(a['user'].lower() == ME and a.get('rid') == data for a in items)
                    if mine and not ans and once(t['conv'], t['user']):
                        pv = by.get(t.get('rid')); par = pv['text'] if pv and pv['user'].lower() == ME else (root['text'] if root else '')
                        enq(t, par, others([a for a in items if a.get('conv') == t['conv']], {data}))
                    else: log('skip reply (%s)' % ('not my post' if not mine else 'answered' if ans else 'already suggested'), t['url'])
            elif pu == 'reply':
                ids = [a['id'] for a in items]; i = ids.index(data) if data in ids else -1
                if i < 0 and data in pend and pend[data][0].get('_n', 0) < 3:
                    pend[data][0]['_n'] = pend[data][0].get('_n', 0) + 1; need[url] = ('reply', data, now); ids = None
                t = None if ids is None else pend.pop(data, (items[i] if i >= 0 else None, 0))[0]
                ans = 0 <= i < len(items) - 1 and items[i + 1]['user'].lower() == ME
                if t and len(items) <= 1:  # old extension in a background tab sees only one post: decide from the search result
                    if [h.lower() for h in re.findall(r'@(\w+)', t.get('rep', ''))] == [ME] and once('?' + t['id'], t['user']): enq(t)
                elif t and i > 0 and items[0]['user'].lower() == ME and not ans and once(items[0]['id'], t['user']):
                    par = next((a['text'] for a in reversed(items[:i]) if a['user'].lower() == ME), '')
                    enq(t, par, others(items[1:], {data}))
                elif t: log('skip reply (not my post or already done)', t['url'])
                elif ids is None: log('reply page not loaded, retry', url)
            elif pu == 'thread' and api and data in by and by[data]['user'].lower() == ME:
                par, n = by[data]['text'], 0; myp[data] = int(now)
                conv = [a for a in items if a.get('conv') == data and a['id'] != data and not a.get('ad')]
                done = {a.get('rid') for a in conv if a['user'].lower() == ME}
                for a in conv:
                    if a['user'].lower() == ME or a.get('ruser', '').lower() != ME or age(a) > 3 * 86400: continue
                    new = a['id'] not in seen; seen[a['id']] = int(now)
                    if spam(a): continue
                    if new: addfan(a['user'], 3)
                    if a['id'] not in done and a['url'] not in sentu and n < 40 and once(data, a['user']):
                        n += 1; pv = by.get(a.get('rid')); enq(a, pv['text'] if pv and pv['id'] != data else par, others(conv, {a['id']}))
            elif pu == 'thread' and items and items[0]['user'].lower() == ME:
                par, done, n = items[0]['text'], set(), 0
                for a in items[1:]:
                    if a['user'].lower() == ME: done |= {h.lower() for h in re.findall(r'@(\w+)', a.get('rep', ''))}
                for pv, a in zip(items[1:], items[2:]):
                    if a['user'].lower() == ME and pv['user'].lower() != ME: done.add(pv['user'].lower())
                for a in items[1:]:
                    if a['user'].lower() == ME or a['id'] in seen or age(a) > 3 * 86400 or a.get('ad'): continue
                    seen[a['id']] = int(now)
                    if spam(a): continue
                    addfan(a['user'], 3)
                    if a['user'].lower() not in done and n < 40 and once(items[0]['id'], a['user']):
                        n += 1; enq(a, par, others(items[1:], {a['id']}))
            elif pu == 'full' and data in pool:
                c, rs = pool[data], refs_l()
                if data not in by:
                    c['tries'] = c.get('tries', 0) + 1; c.pop('asked', None)
                    if c['tries'] >= 2: pool.pop(data); seen[data] = int(now)
                    items = []
                else:
                    c['text'], c['vid'], c['alt'] = by[data]['text'], by[data].get('vid'), by[data].get('alt', '')
                rest = [a for a in items if a['id'] != data and a['user'].lower() != c['user'].lower() and (not api or a.get('conv') == by[data].get('conv'))]
                c['others'] = others(rest); c['read'] = bool(items)
                if any(a['user'].lower() == ME for a in rest): pool.pop(data, None); seen[data] = int(now); log('skip, already commented', c['url'])
                c['refhit'] = list(dict.fromkeys(a['user'] for a in rest if a['user'].lower() in rs))
                c['refc'] = ['@%s: %s' % (a['user'], a['text'][:200]) for a in rest if a['user'].lower() in rs][:3]
        elif k in ('home', 'post'):
            if k == 'post': vis[url.rstrip('/').split('/')[-1].lower()] = now
            for t in items:
                if k == 'home' and t.get('id') and not t.get('repost') and not t.get('ad') and t['user'].lower() != ME and t['id'] not in cids:
                    cids[t['id']] = 1; c = circ.setdefault(t['user'].lower(), {'n': 0, 't': 0}); c['n'] += 1; c['t'] = now
                if not t.get('id') or t['id'] in seen or t['id'] in pool or t['user'].lower() == ME or t.get('repost') or t.get('rep') or t.get('ad'): continue
                if age(t) > 6 * 3600 or (len(t.get('text', '')) < 15 and not t.get('more') and not t.get('vid')) or st.get('authors', {}).get(t['user'].lower(), 0) >= 2: continue
                t['src'], t['found'] = k, now; pool[t['id']] = t
        elif k == 'sample':
            who = url.split('/')[3]; w = who.lower()
            mine = [t for t in items if t['user'].lower() == w and t.get('text')]
            mem['r'][w] = list(dict.fromkeys(['@%s: %s' % (who, t['text'][:200]) for t in mine if t.get('rep')] + mem['r'].get(w, [])))[:40]
            mem['p'][w] = list(dict.fromkeys(['@%s: %s' % (who, t['text'][:400]) for t in mine if not t.get('rep') and not t.get('repost')] + mem['p'].get(w, [])))[:30]
            prs = []
            for i, t in enumerate(items[1:], 1):
                pv = {a['id']: a for a in items}.get(t.get('rid')) or items[i - 1]
                if t['user'].lower() == w and t.get('rep') and t.get('text') and pv['user'].lower() != w and pv.get('text') and pv['user'].lower() in t['rep'].lower():
                    prs.append('post by @%s: "%s" => @%s replied: "%s"' % (pv['user'], pv['text'][:160].replace('\n', ' '), who, t['text'][:160]))
            mem.setdefault('x', {})[w] = list(dict.fromkeys(prs + mem.get('x', {}).get(w, [])))[:30]
            mem['t'][w] = now; jsave('memory.json', mem)
            if w in refs_l():  # refs are engagement targets too
                for t in mine:
                    if t.get('id') and t['id'] not in seen and t['id'] not in pool and not t.get('rep') and not t.get('repost') and age(t) < 6 * 3600: t['src'], t['found'] = 'post', now; pool[t['id']] = t
            if w != ME:
                eng = jload('engaged.json', [])
                for t in items:
                    for h in re.findall(r'@(\w+)', t.get('rep', '')):
                        if h.lower() not in (ME, w) and h.lower() not in eng: eng.insert(0, h.lower())
                jsave('engaged.json', eng[:60])
        elif k == 'notif':
            for n in items:
                key = 'n:' + hashlib.md5(n.get('key', '').encode()).hexdigest()[:12]
                if key in seen: continue
                seen[key] = int(now)
                for u in n.get('users', []): addfan(u, {'like': 1, 'repost': 2, 'follow': 1}.get(n.get('type'), 0))
        if k == 'home':
            for u in sorted(circ, key=lambda u: (circ[u]['n'], circ[u]['t']))[:-200]: circ.pop(u)
            for u in [u for u, c in circ.items() if now - c['t'] > 10 * 86400]: circ.pop(u)
            jsave('circle.json', circ); [cids.pop(x) for x in list(cids)[:-3000]]
        jsave('seen.json', seen); jsave('fans.json', fans); qsave()
        log('in', k, len(items), 'pool', len(pool), 'ready', sum(1 for v in pool.values() if v.get('read')), 'rq', len(rq), 'need', len(need))
        return {'visit': visit(), 'need': list(need)[:20]}

class H(BaseHTTPRequestHandler):
    def do_POST(self):
        try: r = json.dumps(ingest(json.loads(self.rfile.read(int(self.headers['Content-Length']))))).encode(); c = 200
        except Exception: log('err', traceback.format_exc()[-400:]); r, c = b'{}', 500
        self.send_response(c); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(r)
    def log_message(self, *a): pass

def prio(t):
    u, f = t['user'].lower(), fans.get(t['user'].lower())
    return (min(f['p'], 30) * 3 if f else 0) + (60 if u in targets() else 0) + (40 if u in refs_l() else 0) + min(circ.get(u, {}).get('n', 0), 15) * 2 + (5 if t['src'] == 'post' else 0)

def loop():
    global st
    nextc = nextr = 0
    while True:
        try:
            now = time.time(); bd = datetime.datetime.now(BD); day = (bd - datetime.timedelta(hours=2)).strftime('%Y-%m-%d'); summ = None
            with L:
                if st.get('day') != day:
                    if st.get('rep') or st.get('com'): summ = (st.get('rep', 0), st.get('com', 0), st.get('newf', 0), len(fans))
                    for k in [k for k, v in seen.items() if isinstance(v, (int, float)) and now - v > 30 * 86400]: seen.pop(k)
                    st = {'day': day, 'authors': {}, 'off': st.get('off', 0), 'card': st.get('card', 'a'), 'paused': st.get('paused', False)}; jsave('state.json', st)
                for k in [k for k, v in pool.items() if age(v) > 12 * 3600]: pool.pop(k)
                for k in [k for k, v in need.items() if now - v[2] > (86400 if v[0] == 'reply' else 1800)]: need.pop(k)
                for i in [i for i, (t, ts) in pend.items() if now - ts > 86400]: pend.pop(i)
                on, t, r = now - ping[0] < 600, None, None
                if rq and now >= nextr and not st.get('paused'):
                    r = rq.pop(0); jsave('rq.json', rq); nextr = now + random.randint(50, 110)
                if on:  # keep a few unread posts being read by the extension
                    out = sum(1 for v in need.values() if v[0] == 'full')
                    for c in sorted(pool.values(), key=lambda x: (-prio(x), age(x))):
                        if out >= 6: break
                        if not c.get('read') and not c.get('asked'): c['asked'] = now; need[c['url']] = ('full', c['id'], now); out += 1
                    for c in pool.values():
                        if not c.get('read') and c.get('asked') and now - c['asked'] > 900: c.pop('asked')
                hk = bd.strftime('%d%H')
                if st.get('hk') != hk: st['hk'], st['hn'], st['hcap'] = hk, 0, random.randint(20, 25)
                if now >= nextc and not st.get('paused') and st.get('hn', 0) < st.get('hcap', 22):
                    for c in sorted(pool.values(), key=lambda x: (-prio(x), age(x))):
                        if not c.get('read'): continue
                        if st.get('authors', {}).get(c['user'].lower(), 0) >= 2: pool.pop(c['id']); continue
                        if c.get('vid') and len(c.get('text', '')) < 40 and len(c.get('others') or []) < 3 and not c.get('alt'):
                            pool.pop(c['id']); seen[c['id']] = int(now); continue
                        t = c; break
                    if t:
                        pool.pop(t['id']); seen[t['id']] = int(now); a = t['user'].lower(); st.setdefault('authors', {})[a] = st['authors'].get(a, 0) + 1; st['hn'] = st.get('hn', 0) + 1
                        jsave('state.json', st); jsave('seen.json', seen); qsave(); rdy = sum(1 for v in pool.values() if v.get('read')); nextc = now + (random.randint(120, 185) if on else int(min(1200, max(240, 6 * 3600 / (rdy + 1))) * random.uniform(0.8, 1.2)))
            if r: reply_job(*r)
            if t:
                try:
                    if not comment(t): st['hn'] = max(0, st.get('hn', 1) - 1); st['authors'][t['user'].lower()] -= 1; nextc = now + 15
                except Exception as e:
                    log('comment err', e)
                    if not t.get('_try'): t['_try'] = 1; seen.pop(t['id'], None); pool[t['id']] = t
            if now - mem.get('l', 0) > 20 * 3600 and sum(1 for v in mem['t'].values() if v > mem.get('l', 0)) >= 2:
                mem['l'] = now; jsave('memory.json', mem); learn()
            if summ: say('📊 <b>আজকের হিসাব</b>\n💬 রিপ্লাই সাজেশন: %d\n🎯 কমেন্ট সাজেশন: %d\n🆕 নতুন সাপোর্টার: %d\n👥 মোট সাপোর্টার: %d' % summ)
        except Exception: log('loop err', traceback.format_exc()[-400:])
        time.sleep(10)

threading.Thread(target=loop, daemon=True).start()
threading.Thread(target=tgpoll, daemon=True).start()
log('server up v7.1')
ThreadingHTTPServer(('', 8080), H).serve_forever()

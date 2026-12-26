const ME = '0x_vondo';
const sleep = ms => new Promise(r => setTimeout(r, ms));
const rnd = (a, b) => a + Math.random() * (b - a);
const EVERY = {reply: 5, home: 9, notif: 15, prof: 12, mine: 60}; // minutes
const start = () => chrome.alarms.create('tick', {periodInMinutes: 1});
chrome.runtime.onInstalled.addListener(start);
chrome.runtime.onStartup.addListener(start);
chrome.alarms.get('tick').then(a => a || start());
chrome.alarms.onAlarm.addListener(() => tick(false));
chrome.runtime.onMessage.addListener(m => { if (m === 'run') tick(true); });
let busy = false;
const setLast = s => chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ' + s});

async function getTab() {
  const {tabId} = await chrome.storage.local.get('tabId');
  if (tabId) try { return await chrome.tabs.get(tabId); } catch (e) {}
  const t = await chrome.tabs.create({url: 'about:blank', active: false, pinned: true});
  await chrome.storage.local.set({tabId: t.id});
  return t;
}

async function tick(force) {
  if (busy) return; busy = true;
  try {
    const S = await chrome.storage.local.get(['server', 'on', 'due', 'need', 'visit', 'pause', 'lastRun']);
    if (!S.server || S.on === false) return await setLast('✗ server link নেই/বন্ধ');
    const now = Date.now(), due = S.due || {}, need = S.need || [];
    if (S.pause && now < S.pause && !force) return await setLast('⏸ X limit, বিরতি ' + new Date(S.pause).toLocaleTimeString() + ' পর্যন্ত');
    if (!S.lastRun || now - S.lastRun > 30 * 60e3) due.mine = 0; // back online: check my last posts
    const jobs = need.splice(0, 3).map(u => [u, 'ctx']);
    for (const k of ['reply', 'mine', 'home', 'notif', 'prof']) {
      if (!force && due[k] > now) continue;
      due[k] = now + EVERY[k] * 60e3 * rnd(0.85, 1.2);
      const v = S.visit || [];
      const u = {reply: 'https://x.com/search?f=live&q=to%3A' + ME, mine: 'https://x.com/' + ME, home: 'https://x.com/home',
        notif: 'https://x.com/notifications', prof: v.length ? v[Math.floor(Math.random() * v.length)] : null}[k];
      if (u) jobs.push([u, k === 'prof' ? (u.endsWith('/with_replies') ? 'sample' : 'post') : k]);
      if (jobs.length >= 4) break;
    }
    await chrome.storage.local.set({due, need, lastRun: now});
    if (!jobs.length) return;
    let n = 0;
    for (const [u, k] of jobs) {
      const r = await run(S.server, u, k);
      if (r === 'rl') { await chrome.storage.local.set({pause: Date.now() + 30 * 60e3}); return await setLast('⏸ X limit দেখাল, ৩০ মিনিট বিরতি'); }
      n += r; await sleep(rnd(2000, 5000));
    }
    await setLast('✓ ' + jobs.length + ' পেজ · ' + n + ' আইটেম');
  } catch (e) { await setLast('✗ ' + e); }
  finally { busy = false; }
}

async function run(server, url, kind) {
  const t = await getTab();
  await chrome.tabs.update(t.id, {url});
  for (let i = 0; i < 15; i++) { await sleep(1000); if ((await chrome.tabs.get(t.id)).status === 'complete') break; }
  await sleep(rnd(4500, 7000));
  const [{result}] = await chrome.scripting.executeScript({target: {tabId: t.id}, world: 'MAIN', func: scrape, args: [kind]});
  if (result && result.rl) return 'rl';
  const items = (result && result.items) || [];
  const r = await fetch(server, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({kind, url, items, api: !!(result && result.api), v: '1.5'})});
  const j = await r.json();
  const {need = []} = await chrome.storage.local.get('need');
  await chrome.storage.local.set({need: [...new Set([...need, ...(j.need || [])])].slice(0, 30), visit: j.visit || [], count: items.length});
  return items.length;
}

async function scrape(kind) {
  const sl = ms => new Promise(r => setTimeout(r, ms));
  if (/Rate limit exceeded|Something went wrong\. Try reloading/.test(document.body.innerText.slice(0, 4000))) return {rl: true};
  if (kind === 'home') {
    const tab = [...document.querySelectorAll('[role="tab"]')].find(e => e.innerText.trim() === 'Following');
    if (tab && tab.getAttribute('aria-selected') !== 'true') { tab.click(); await sl(3500); }
  }
  if (kind === 'home') {
    // keep the feed moving a little so X loads the next page of the Following tab
    for (let i = 0; i < 2; i++) { window.scrollBy(0, 1500); await sl(1200); }
  }
  // 1) preferred: the data X itself downloaded (works in a background tab, has the whole conversation)
  const api = (() => {
    const cap = window.__xcap || [], res = [], ids = new Set();
    const pick = {home: /HomeLatestTimeline/, ctx: /TweetDetail/, reply: /SearchTimeline/, mine: /UserTweets\b/, post: /UserTweets\b/, sample: /UserTweetsAndReplies/}[kind];
    if (!pick) return null;
    let bodies = cap.filter(c => pick.test(c.u));
    if (!bodies.length && kind === 'home') bodies = cap.filter(c => /HomeTimeline/.test(c.u));
    if (!bodies.length) return null;
    const walk = (o, ad, d) => {
      if (!o || typeof o !== 'object' || d > 40) return;
      if (Array.isArray(o)) { for (const x of o) walk(x, ad, d + 1); return; }
      ad = ad || !!o.promotedMetadata;
      const tw = o.tweet && o.tweet.legacy ? o.tweet : o, L = tw.legacy;
      if (L && tw.rest_id && (L.full_text !== undefined) && tw.core) {
        const ur = (tw.core.user_results || {}).result || {};
        const user = (ur.core && ur.core.screen_name) || (ur.legacy && ur.legacy.screen_name);
        if (user && !ids.has(tw.rest_id)) {
          ids.add(tw.rest_id);
          const note = tw.note_tweet && tw.note_tweet.note_tweet_results && tw.note_tweet.note_tweet_results.result;
          let text = note && note.text ? note.text : String(L.full_text || '').slice((L.display_text_range || [0])[0]);
          text = text.replace(/\s*https:\/\/t\.co\/\w+$/g, '').trim();
          const media = ((L.extended_entities || {}).media) || [];
          let time = ''; try { time = new Date(L.created_at).toISOString(); } catch (e) {}
          res.push({user, id: tw.rest_id, url: 'https://x.com/' + user + '/status/' + tw.rest_id, time, text,
            repost: !!(L.retweeted_status_result || L.retweeted_status_id_str), rep: L.in_reply_to_screen_name ? 'Replying to @' + L.in_reply_to_screen_name : '',
            rid: L.in_reply_to_status_id_str || '', ruser: L.in_reply_to_screen_name || '', conv: L.conversation_id_str || '',
            ad: !!ad, more: false, ver: !!ur.is_blue_verified, vid: media.some(m => m.type === 'video' || m.type === 'animated_gif'),
            alt: media.map(m => m.ext_alt_text).filter(Boolean).join(' | ').slice(0, 400), likes: L.favorite_count || 0, nrep: L.reply_count || 0});
        }
        return; // do not descend into quoted / retweeted posts
      }
      for (const k in o) walk(o[k], ad, d + 1);
    };
    for (const b of bodies) walk(b.j, false, 0);
    return res.length ? res : null;
  })();
  if (api) return {items: api, api: true};
  // 2) fallback: read what is drawn on the page
  const out = {};
  const rounds = kind === 'ctx' ? 6 : kind === 'home' ? 5 : 3;
  for (let i = 0; i < rounds; i++) {
    let dm = null;
    if (kind === 'notif') {
      for (const c of document.querySelectorAll('[data-testid="cellInnerDiv"]')) {
        if (c.querySelector('article')) continue;
        const tx = c.innerText;
        const type = /\bliked\b/.test(tx) ? 'like' : /\breposted\b/.test(tx) ? 'repost' : /followed you/.test(tx) ? 'follow' : null;
        if (!type) continue;
        const users = [...new Set([...c.querySelectorAll('a[href]')].map(a => ((a.getAttribute('href') || '').match(/^\/(\w{1,15})$/) || [])[1]).filter(Boolean))];
        out[tx.slice(0, 140)] = {type, users, key: tx.slice(0, 140)};
      }
    } else {
      // on a post page, everything after "Discover more" is unrelated posts, not replies
      dm = kind === 'ctx' && [...document.querySelectorAll('[data-testid="cellInnerDiv"]')].find(c => !c.querySelector('article') && /^(Discover more|More posts)/i.test(c.innerText.trim()));
      for (const a of document.querySelectorAll('article[data-testid="tweet"]')) {
        if (dm && (dm.compareDocumentPosition(a) & Node.DOCUMENT_POSITION_FOLLOWING)) continue;
        const t = a.querySelector('time'), l = t && t.closest('a');
        const m = l && (l.getAttribute('href') || '').match(/^\/([^/]+)\/status\/(\d+)/);
        if (!m || out[m[2]]) continue;
        const tx = a.querySelector('[data-testid="tweetText"]'), sc = a.querySelector('[data-testid="socialContext"]');
        const rep = [...a.querySelectorAll('div')].find(d => d.innerText && d.innerText.startsWith('Replying to') && d.innerText.length < 200);
        out[m[2]] = {user: m[1], id: m[2], url: 'https://x.com/' + m[1] + '/status/' + m[2], time: t.getAttribute('datetime'),
          text: tx ? tx.innerText : '', repost: !!(sc && /repost/i.test(sc.innerText)), rep: rep ? rep.innerText : '',
          ad: /\bAd\b|Promoted/.test(a.innerText.slice(0, 400)), more: !!a.querySelector('[data-testid="tweet-text-show-more-link"]'),
          ver: !!a.querySelector('[data-testid="icon-verified"]'),
          vid: !!a.querySelector('[data-testid="videoPlayer"], [data-testid="videoComponent"], video'),
          alt: [...a.querySelectorAll('[data-testid="tweetPhoto"] img[alt], [data-testid="videoPlayer"] [aria-label]')].map(e => e.getAttribute('alt') || e.getAttribute('aria-label')).filter(x => x && !/^(Image|Embedded video|Play)$/i.test(x)).join(' | ').slice(0, 400)};
      }
    }
    if (dm) break;
    window.scrollBy(0, 900); await sl(1500);
  }
  return {items: Object.values(out)};
}

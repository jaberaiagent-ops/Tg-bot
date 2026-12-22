const sleep = ms => new Promise(r => setTimeout(r, ms));
const start = () => chrome.alarms.create('tick', {periodInMinutes: 5});
chrome.runtime.onInstalled.addListener(start);
chrome.runtime.onStartup.addListener(start);
chrome.alarms.get('tick').then(a => a || start());
chrome.alarms.onAlarm.addListener(tick);
let busy = false;
chrome.runtime.onMessage.addListener(m => { if (m === 'run') tick(); });

async function getTab() {
  const {tabId} = await chrome.storage.local.get('tabId');
  if (tabId) try { return await chrome.tabs.get(tabId); } catch (e) {}
  const t = await chrome.tabs.create({url: 'about:blank', active: false, pinned: true});
  await chrome.storage.local.set({tabId: t.id});
  return t;
}

async function tick() {
  const {server, on = true, visit = [], n = 0, mention} = await chrome.storage.local.get(['server', 'on', 'visit', 'n', 'mention']);
  if (!server || !on) { await chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ✗ server link নেই/বন্ধ'}); return; }
  if (busy) return; busy = true;
  try {
    await run(server, mention || 'https://x.com/search?f=live&q=to%3A0x_vondo', 'mention');
    const others = visit.length ? visit : ['https://x.com/0x_vondo/following'];
    for (let k = 0; k < 2; k++) {
      const u = others[(n + k) % others.length];
      await run(server, u, u.endsWith('/following') ? 'follows' : u.endsWith('/with_replies') ? 'sample' : 'post');
    }
    await chrome.storage.local.set({n: n + 2});
    await chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ✓'});
  } catch (e) {
    await chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ✗ ' + e});
  }
  busy = false;
}

async function run(server, url, kind) {
  const t = await getTab();
  await chrome.tabs.update(t.id, {url});
  await sleep(7000);
  const [{result}] = await chrome.scripting.executeScript({target: {tabId: t.id}, func: scrape, args: [kind]});
  const r = await fetch(server, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({kind, url, items: result || []})});
  const j = await r.json();
  if (j.visit) await chrome.storage.local.set({visit: j.visit, mention: j.mention});
  await chrome.storage.local.set({count: (result || []).length});
}

async function scrape(kind) {
  const sl = ms => new Promise(r => setTimeout(r, ms));
  const out = {};
  if (kind === 'follows') {
    for (let i = 0; i < 25; i++) {
      for (const c of document.querySelectorAll('[data-testid="UserCell"]'))
        for (const a of c.querySelectorAll('a[href]')) {
          const m = (a.getAttribute('href') || '').match(/^\/(\w{1,15})$/);
          if (m) { out[m[1]] = {user: m[1]}; break; }
        }
      window.scrollBy(0, 1500); await sl(1200);
    }
    return Object.values(out);
  }
  for (let i = 0; i < 4; i++) {
    for (const a of document.querySelectorAll('article[data-testid="tweet"]')) {
      const t = a.querySelector('time'), l = t && t.closest('a');
      const m = l && (l.getAttribute('href') || '').match(/^\/([^/]+)\/status\/(\d+)/);
      if (!m) continue;
      const tx = a.querySelector('[data-testid="tweetText"]'), sc = a.querySelector('[data-testid="socialContext"]');
      const rep = [...a.querySelectorAll('div')].find(d => d.innerText && d.innerText.startsWith('Replying to') && d.innerText.length < 200);
      out[m[2]] = {user: m[1], id: m[2], url: 'https://x.com/' + m[1] + '/status/' + m[2], time: t.getAttribute('datetime'),
        text: tx ? tx.innerText : '', repost: !!(sc && /repost/i.test(sc.innerText)), rep: rep ? rep.innerText : '',
        ad: /\bAd\b|Promoted/.test(a.innerText.slice(0, 400))};
    }
    window.scrollBy(0, 900); await sl(1500);
  }
  return Object.values(out);
}

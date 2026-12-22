const sleep = ms => new Promise(r => setTimeout(r, ms));
const start = () => chrome.alarms.create('tick', {periodInMinutes: 3});
chrome.runtime.onInstalled.addListener(start);
chrome.runtime.onStartup.addListener(start);
chrome.alarms.onAlarm.addListener(tick);

async function getTab() {
  const {tabId} = await chrome.storage.local.get('tabId');
  if (tabId) try { return await chrome.tabs.get(tabId); } catch (e) {}
  const t = await chrome.tabs.create({url: 'about:blank', active: false, pinned: true});
  await chrome.storage.local.set({tabId: t.id});
  return t;
}

async function tick() {
  const {server, on = true, visit = [], n = 0} = await chrome.storage.local.get(['server', 'on', 'visit', 'n']);
  if (!server || !on) return;
  try {
    await run(server, 'https://x.com/notifications/mentions', 'mention');
    const others = ['https://x.com/home', ...visit];
    const u = others[n % others.length];
    await chrome.storage.local.set({n: n + 1});
    await run(server, u, u.endsWith('/with_replies') ? 'sample' : 'post');
    await chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ✓'});
  } catch (e) {
    await chrome.storage.local.set({last: new Date().toLocaleTimeString() + ' ✗ ' + e});
  }
}

async function run(server, url, kind) {
  const t = await getTab();
  await chrome.tabs.update(t.id, {url});
  await sleep(7000);
  const [{result}] = await chrome.scripting.executeScript({target: {tabId: t.id}, func: scrape, args: [url.endsWith('/home')]});
  const r = await fetch(server, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({kind, url, items: result || []})});
  const j = await r.json();
  if (j.visit) await chrome.storage.local.set({visit: j.visit});
  await chrome.storage.local.set({count: (result || []).length});
}

async function scrape(home) {
  const sl = ms => new Promise(r => setTimeout(r, ms));
  if (home) {
    const tab = [...document.querySelectorAll('[role="tab"]')].find(e => e.innerText.trim() === 'Following');
    if (tab && tab.getAttribute('aria-selected') !== 'true') { tab.click(); await sl(4000); }
  }
  const out = {};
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

// Runs inside x.com pages. Passive: keeps a copy of the timeline data X itself downloads, so the helper can read it. Sends nothing.
(() => {
  if (window.__xcap) return;
  const cap = window.__xcap = [];
  const want = /\/(TweetDetail|HomeLatestTimeline|HomeTimeline|SearchTimeline|UserTweets|UserTweetsAndReplies)\b|notifications\/all\.json|NotificationsTimeline/;
  const keep = (u, text) => { try { if (text && text.length > 50) { cap.push({u: String(u), j: JSON.parse(text)}); if (cap.length > 12) cap.shift(); } } catch (e) {} };
  const open = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (m, u) {
    try { if (want.test(String(u))) this.addEventListener('load', () => { try { keep(u, this.responseType === '' || this.responseType === 'text' ? this.responseText : (this.responseType === 'json' ? JSON.stringify(this.response) : '')); } catch (e) {} }); } catch (e) {}
    return open.apply(this, arguments);
  };
  const f = window.fetch;
  window.fetch = function (i) {
    const p = f.apply(this, arguments);
    try { const u = typeof i === 'string' ? i : (i && i.url) || ''; if (want.test(u)) p.then(r => r.clone().text().then(t => keep(u, t))).catch(() => {}); } catch (e) {}
    return p;
  };
})();

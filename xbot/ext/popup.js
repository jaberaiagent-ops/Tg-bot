const $ = id => document.getElementById(id);
chrome.storage.local.get(['server', 'on', 'last', 'count'], d => {
  $('s').value = d.server || ''; $('on').checked = d.on !== false;
  $('st').textContent = d.last ? 'শেষ চেক: ' + d.last + ' · পোস্ট ' + (d.count ?? 0) : 'এখনো চেক হয়নি';
});
$('save').onclick = () => chrome.storage.local.set({server: $('s').value.trim(), on: $('on').checked}, () => { $('st').textContent = 'Saved ✓ চালানো হচ্ছে… ৩০ সেকেন্ড পর আবার খুলুন'; chrome.alarms.create('tick', {periodInMinutes: 5}); chrome.runtime.sendMessage('run'); });
$('run').onclick = () => { chrome.runtime.sendMessage('run'); $('st').textContent = 'চালানো হচ্ছে… ২০ সেকেন্ড পর আবার খুলুন'; };

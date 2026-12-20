/* KABU DROP：どこから来たか（Threads・Instagram・X・TikTok・検索など）と、口座ボタンが押された数を数える。
   送るのは「入口の種類・参照元のサイト名・ページ・時刻」だけ。名前やIPアドレスなど一人ひとりを特定する情報は送らない。
   入口はタブごとに1回だけ記録する（同じ人がページを移っても数えない）。 */
(function () {
  var API = 'https://script.google.com/macros/s/AKfycbxp2NJyQCnSduboXEaXFN0kndza6-0-zqrJN_0W9tLhBymhxRO8mLlT-dcZgI5lcvLr0A/exec';
  function send(kind, code, memo) {
    try {
      fetch(API, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, keepalive: true,
        body: JSON.stringify({ type: 'log', kind: kind, code: code, xp: 0, memo: memo }) }).catch(function () {});
    } catch (e) {}
  }
  function kind(h) {
    if (!h) return 'direct';
    if (/(^|\.)threads\.(net|com)$/.test(h)) return 'threads';
    if (/(^|\.)instagram\.com$/.test(h)) return 'instagram';
    if (h === 't.co' || /(^|\.)(x|twitter)\.com$/.test(h)) return 'x';
    if (/(^|\.)tiktok\.com$/.test(h)) return 'tiktok';
    if (/(^|\.)google\./.test(h)) return 'google';
    if (/(^|\.)yahoo\./.test(h)) return 'yahoo';
    if (/(^|\.)bing\.com$/.test(h)) return 'bing';
    return 'other';
  }
  var ss = null; try { ss = window.sessionStorage; } catch (e) {}
  var p = location.pathname.replace(/^\/kabu-drop/, '') || '/';
  var src = ss ? ss.getItem('kd_src') : null;
  if (!src) {
    var f = '', r = '';
    try { f = (new URLSearchParams(location.search).get('from') || '').toLowerCase().replace(/[^a-z0-9_-]/g, '').slice(0, 20); } catch (e) {}
    try { r = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) {}
    if (r === location.hostname) r = '';
    src = f || kind(r);
    try { if (ss) ss.setItem('kd_src', src); } catch (e) {}
    send('visit', src, { p: p, r: r.slice(0, 60), f: f });
  }
  document.addEventListener('click', function (ev) {
    var a = ev.target && ev.target.closest ? ev.target.closest('a[rel~="sponsored"]') : null;
    if (!a) return;
    var b = (a.querySelector('b') || a).textContent.replace(/\s+/g, ' ').trim().slice(0, 24);
    send('go', src || 'direct', { p: p, b: b });
  }, true);
})();

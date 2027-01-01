/* KABU DROP：月の暦の入口。証券会社を1つ選ぶと、そこで申し込める株の抽選を暦に出す。
   使い方：KOYOMI.open('first' | 'app') ／ KOYOMI.close()
   画面は #ky の Shadow DOM の中（index.html のCSSや改行の処理の影響を受けないため） */
(function () {
'use strict';
var D_ = document, HTML = D_.documentElement;

// ---- 色（ライト／ダークは index.html の html.dark に合わせる。独自の値は中まで引き継がれる） ----
var PAGE_CSS = '#ky{display:none;color-scheme:light;--bg:#f2f2f7;--card:#fff;--ink:#000;--sub:#6c6c70;--val:#77777c;--line:#c6c6c8;--tint:#5f7a1e;--ontint:#fff;--press:#e5e5ea;--glass:rgba(255,255,255,.72);--edge:rgba(255,255,255,.9);--sheet:#f2f2f7;--cell:#fff;--up:#248a3d;--grab:#c4c4c7;--m:88%;--mc:#000;--amt:#c8430a;--warn:#3c3c43}'
  + 'html.dark #ky{color-scheme:dark;--bg:#000;--card:#1c1c1e;--ink:#fff;--sub:#98989f;--val:#98989f;--line:#38383a;--tint:#a9c95a;--ontint:#16200a;--press:#2c2c2e;--glass:rgba(60,60,64,.66);--edge:rgba(255,255,255,.16);--sheet:#1c1c1e;--cell:#2c2c2e;--up:#30d158;--grab:#5a5a5e;--m:65%;--mc:#fff;--amt:#ff8a4c;--warn:#c7c7cc}'
  + 'html.ky-on #ky{display:block}'
  // 前の画面はスクロールを止めているので、暦の入口を出している間は戻す（証券会社の一覧などが下まで見える様に）
  + 'html.ky-on,html.ky-on body{height:auto;overflow:visible}';

var CSS = [
'*{box-sizing:border-box;min-width:0;margin:0;-webkit-tap-highlight-color:transparent}',
'.root{min-height:100vh;min-height:100dvh;background:var(--bg);color:var(--ink);font:17px/22px -apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;letter-spacing:normal;text-align:start;word-break:normal;-webkit-font-smoothing:antialiased;overflow-x:hidden;overflow-x:clip}',
'button{font:inherit;color:inherit;background:none;border:0;text-align:start;cursor:pointer}a{color:inherit;text-decoration:none}',
':focus-visible{outline:3px solid var(--tint);outline-offset:-3px}',
'main{display:block;max-width:430px;margin:auto;padding:calc(env(safe-area-inset-top) + 14px) 0 calc(env(safe-area-inset-bottom) + 24px)}[hidden]{display:none!important}',
'h1{font-size:33px;line-height:41px;font-weight:700;letter-spacing:-.02em;padding:0 20px}.sub{padding:5px 20px 0;color:var(--sub);font-size:15px;line-height:21px}',
'.li{background:var(--card);border-radius:26px;margin:16px 16px 0;overflow:hidden}.r{display:flex;align-items:center;gap:10px;width:100%;min-height:50px;padding:6px 16px 6px 18px;position:relative}.r+.r:before{content:"";position:absolute;top:0;left:18px;right:0;border-top:.5px solid var(--line)}button.r:active,a.r:active{background:var(--press)}.r .v{margin-inline-start:auto;color:var(--val);text-align:end}.ch{flex:none;width:8px;height:14px;stroke:var(--line);stroke-width:2.2;fill:none;stroke-linecap:round;stroke-linejoin:round}button>.ch:only-of-type{margin-inline-start:auto}',
'.ft{padding:7px 34px 0;font-size:13px;line-height:18px;color:var(--sub)}',
'.cta{display:grid;place-items:center;height:52px;border-radius:26px;background:var(--tint);color:var(--ontint);font-weight:600;margin:18px 16px 0;transition:transform .1s}.cta:active{transform:scale(.97)}',
'.q{display:block;margin:12px auto 0;min-height:44px;padding:8px 16px;color:var(--sub);font-size:15px;text-align:center}.q:active{opacity:.5}',
'.nav{display:flex;align-items:center;justify-content:space-between;padding:0 16px 8px;min-height:52px}.nav h1{padding:0 4px}.gl{height:44px;border-radius:22px;padding:0 16px;display:flex;align-items:center;gap:8px;font-weight:500;background:var(--glass);-webkit-backdrop-filter:blur(20px) saturate(180%);backdrop-filter:blur(20px) saturate(180%);box-shadow:0 2px 14px rgba(0,0,0,.1),inset 0 0 0 .5px var(--edge);transition:transform .1s}.gl:active{transform:scale(.95)}.gl.c{width:44px;padding:0;justify-content:center;flex:none}.gl svg{fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round;flex:none}',
'#sel{margin-inline-start:12px}#bn{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}#mt{flex:none}',
'.cal{background:var(--card);border-radius:26px;margin:0 16px;overflow:hidden}.ms{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;align-items:flex-start;transition:height .3s}.ms::-webkit-scrollbar{display:none}.mo{flex:0 0 100%;scroll-snap-align:start;scroll-snap-stop:always;padding:10px 8px 8px}',
'.wd,.wk{display:grid;grid-template-columns:repeat(7,1fr);position:relative}.wd i{font-style:normal;font-size:12px;line-height:20px;font-weight:600;text-align:center;color:var(--sub)}.wk i{font-style:normal;font-size:18px;line-height:34px;text-align:center}.wk .s{color:var(--sub)}.wk span{display:inline-block;width:34px;border-radius:50%}.wk .t span{background:var(--tint);color:var(--ontint);font-weight:600}',
// color-mix が無い古い端末は、薄い地の色（--cbg）と普通の文字色
'.ev{position:absolute;height:17px;font-size:11px;line-height:17px;font-weight:600;padding:0 0 0 6px;white-space:nowrap;overflow:hidden;border-radius:5px;background:var(--cbg);color:var(--ink)}.ev.a{border-top-left-radius:0;border-bottom-left-radius:0}.ev.z{border-top-right-radius:0;border-bottom-right-radius:0}',
'@supports (color:color-mix(in srgb,red 50%,blue)){.ev{background:color-mix(in srgb,var(--c) 20%,var(--card));color:color-mix(in srgb,var(--c) var(--m),var(--mc))}}',
'.it{min-height:56px}.it u{flex:none;width:4px;height:36px;border-radius:2px}.it small{display:block;font-size:13px;line-height:17px;color:var(--sub)}.it .v{flex:none;font-size:15px;color:var(--ink);white-space:nowrap}.it span:not(.v){word-break:keep-all;overflow-wrap:anywhere}#sr .v{flex:none}#sn{word-break:keep-all;overflow-wrap:anywhere}',
'.ks{padding-top:12px;padding-bottom:12px}.ks small{display:block;font-size:15px;line-height:22px;color:var(--sub);padding-top:3px}.ks b{font-weight:400;display:inline-block}',
'#dim{position:fixed;top:0;right:0;bottom:0;left:0;background:rgba(0,0,0,.3);opacity:0;pointer-events:none;transition:opacity .3s;touch-action:none}#dim.on{opacity:1;pointer-events:auto}',
'#sh{position:fixed;left:8px;right:8px;bottom:8px;max-width:414px;margin:auto;max-height:calc(100vh - 60px);max-height:calc(100dvh - 60px);overflow:auto;overscroll-behavior:contain;background:var(--sheet);border-radius:38px;padding-bottom:calc(env(safe-area-inset-bottom) + 18px);transform:translateY(calc(100% + 20px));visibility:hidden;transition:transform .42s cubic-bezier(.22,1,.36,1),visibility .42s;touch-action:none}#sh.on{transform:none;visibility:visible}#sh.sc{touch-action:pan-y}#sh .li{background:var(--cell)}#sh .gl{background:var(--cell);margin:8px 16px 0}.gr{width:36px;height:5px;border-radius:3px;background:var(--grab);margin:6px auto 0}#sh h2{font-size:24px;line-height:30px;letter-spacing:-.02em;padding:12px 22px 0}#sh .sub{padding-left:22px;padding-right:22px}',
'#sd{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3;overflow:hidden}',
// 最初の2画面（in1・in2）。絵は画面の上端まで。高さが足りない時は絵が縮む
'main.iris{padding:0}.iri{display:flex;flex-direction:column;height:100vh;height:100dvh;padding-bottom:env(safe-area-inset-bottom);text-align:center}.iri>*{flex:none}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}',
'.iri>.pic{position:relative;flex:0 1 calc(min(100vw,430px) * .735);min-height:140px;overflow:hidden;border-radius:0 0 26px 26px}.pic img{position:absolute;top:0;left:0;width:100%;height:100%;object-fit:cover;object-position:50% 90%}#in2 .pic img{object-position:50% 10%}.pic .bk{position:absolute;top:calc(env(safe-area-inset-top) + 8px);left:16px}',
'.iri>.bub{position:relative;z-index:1;align-self:center;background:var(--card);border-radius:22px;margin-top:-18px;padding:7px 20px;font-size:18px;line-height:25px;font-weight:700;box-shadow:0 4px 14px rgba(0,0,0,.14)}',
'.from{margin-top:10px;font-size:min(30px,8vw);line-height:1.2;font-weight:900;white-space:nowrap;font-variant-numeric:tabular-nums}.from small,.to small{font-size:.67em;font-weight:700}.from b{font-weight:900}',
'.to{font-size:min(58px,14.6vw);line-height:1.15;font-weight:900;letter-spacing:-.02em;white-space:nowrap;color:var(--amt);font-variant-numeric:tabular-nums}.to small{font-size:max(11px,.35em)}.up{display:inline-block;position:relative}.up i{font-style:normal}.up .size{visibility:hidden}.up .now{position:absolute;top:0;right:0}',
'.why{margin-top:2px;padding:0 8px;font-size:min(16px,4.3vw);line-height:1.4;font-weight:700}',
'.iri>.zero{margin:10px 16px 0;padding:10px 4px;background:var(--card);border-radius:22px;font-size:min(21px,5.3vw);line-height:1.45;font-weight:900;white-space:nowrap}.zero em{font-style:normal;color:var(--tint);font-size:1.28em}',
'.warn{margin-top:8px;padding:0 6px;font-size:max(11px,min(13px,3.5vw));line-height:1.5;color:var(--warn)}',
'.iri h1{margin-top:12px;padding:0 12px;font-size:min(30px,8vw);line-height:1.35;font-weight:900}',
'.st{list-style:none;padding:0;text-align:start}.iri>.st{margin:10px 16px 0;background:var(--card);border-radius:22px}.st li{margin-inline-start:18px;padding:9px 12px 9px 0}.st li+li{border-top:1px solid var(--line)}.st b{display:block;font-size:min(20px,5.4vw);line-height:1.4}.st span{display:block;font-size:max(11px,min(14px,3.6vw));line-height:1.45;color:var(--sub)}',
'.iri>.bt{margin-top:auto;padding-top:10px}.bt .cta{width:calc(100% - 32px);margin-top:0;font-size:18px;font-weight:700;text-align:center}.bt .note{padding:6px 12px 0;font-size:11px;line-height:1.45;color:var(--sub)}.bt .note span{display:inline-block}.bt .note:last-child{padding-bottom:12px}.bt .q{margin-top:2px}',
'@media (max-height:660px){.from{margin-top:6px}.iri>.zero{margin-top:7px;padding-top:7px;padding-bottom:7px}.warn{margin-top:6px}.iri h1{margin-top:8px}.iri>.st{margin-top:6px}.st li{padding-top:6px;padding-bottom:6px}.iri>.bt{padding-top:8px}.bt .cta{height:48px}#in2 .bt .note{padding-bottom:10px}}',
'@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}'
].join('\n');

var CHEV = '<svg class="ch" viewBox="0 0 8 14"><path d="M1 1l6 6-6 6"/></svg>';
var TICK = '<svg width="16" height="13" viewBox="0 0 16 13" style="margin-inline-start:auto;flex:none" fill="none" stroke="var(--tint)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M1.500 7l4.300 4.500L14.500 1.500"/></svg>';
var BACK = '<svg width="11" height="19" viewBox="0 0 11 19"><path d="M9.500 1.500l-8 8 8 8"/></svg>';
var backBtn = function (to) { return '<div class="nav"><button class="gl c" data-go="' + to + '" aria-label="戻る">' + BACK + '</button></div>'; };

// 最初の2画面。抽選で買えた例（akippa）と、去年の上場の数字は、書き換える時は kabu-data で確かめる
var INTRO = '<section id="in1" class="iri" hidden><div class="pic"><img id="p1" alt="" width="786" height="600"></div><p class="bub">え、倍以上！？</p>'
  + '<p class="from">57,000円<small> が、</small><b>8日後に</b></p>'
  + '<p class="to"><span class="up" aria-hidden="true"><i class="size">124,400円</i><i class="now" id="amt">124,400円</i></span><span class="sr">124,400円</span><small> に</small></p>'
  + '<p class="why">抽選で買えた株を、最初の日に売った場合</p>'
  + '<p class="zero">申し込みは <em>0円</em>　外れても <em>0円</em></p>'
  + '<p class="warn">買った後に、下がって損をする事も有ります。<br>去年の40社は、20社が上がり、19社が下がりました。</p>'
  + '<div class="bt"><button class="cta" data-go="in2">どうやるの？</button><p class="note"><span>2026年9月に上場したakippa、100株の例。</span><span>8日は抽選の日から。</span><br><span>去年の40社は3〜12月の上場分。</span><span>税金と手数料は入れていません。</span></p><button class="q" data-old="keep">前から使っている人はこちら</button></div></section>'
  + '<section id="in2" class="iri" hidden><div class="pic"><img id="p2" alt="" width="786" height="600"><button class="gl c bk" data-go="in1" aria-label="戻る">' + BACK + '</button></div><p class="bub">これだけ？</p>'
  + '<h1>流れは、3つだけ</h1>'
  + '<ol class="st"><li><b>スマホで申し込む</b><span>0円。証券会社の口座が要ります</span></li><li><b>当たったら、買う</b><span>外れる方が多いです。外れたら0円のまま</span></li><li><b>最初の日に、売る</b><span>上がっていれば増える。下がっていれば減る</span></li></ol>'
  + '<div class="bt"><button class="cta" data-go="pick">次に申し込める日を見る</button><p class="note">先にお金を入れておく証券会社も有ります。</p></div></section>';

var MARKUP = '<div class="root"><main>' + INTRO
  + '<section id="pick"><div id="pb" hidden>' + backBtn('cal') + '</div><div id="ps" style="height:14px"></div><h1>どこの証券会社を<br>使っていますか？</h1><p class="sub">そこで申し込める、株の抽選を出します。<br>NISAをしていなくても大丈夫です。</p>'
  + '<div class="li" id="big"></div><div class="li"><button class="r" data-go="other">ほかの証券会社' + CHEV + '</button><button class="r" data-go="bank">銀行・郵便局' + CHEV + '</button><button class="r" data-b="すべて">まだ口座が無い' + CHEV + '</button></div>'
  + '<button class="q" id="old" data-old="keep">前から使っている人はこちら</button></section>'
  + '<section id="other" hidden>' + backBtn('pick') + '<h1>ほかの証券会社</h1><div class="li" id="small"></div></section>'
  + '<section id="bank" hidden>' + backBtn('pick') + '<h1>銀行や郵便局では<br>申し込めません</h1><p class="sub">株の抽選は、証券会社の口座から申し込みます。<br>今のNISAの口座は、そのままで大丈夫です。</p><p class="ft" style="padding-top:26px">当たってからお金を用意すれば良い会社</p><div class="li" id="easy" style="margin-top:7px"></div></section>'
  + '<section id="cal" hidden><div id="cb" hidden><div class="nav"><button class="gl c" data-old="" aria-label="戻る">' + BACK + '</button></div></div>'
  + '<div class="nav"><h1 id="mt"></h1><button class="gl" id="sel" data-go="pick"><span id="bn"></span><svg width="10" height="16" viewBox="0 0 10 16" opacity=".6"><path d="M1.500 5.500L5 2l3.500 3.500M1.500 10.500L5 14l3.500-3.500"/></svg></button></div>'
  + '<div class="cal" id="cc"><div class="ms" id="ms" tabindex="0" aria-label="月の暦"></div></div>'
  + '<div class="li" id="ls" style="margin-top:12px" aria-live="polite"></div><p class="ft" id="bf"></p><button class="q" id="old2" data-old="">くわしい画面を開く</button></section>'
  + '</main>'
  + '<div id="dim"></div><div id="sh" role="dialog" aria-modal="true" aria-labelledby="sn"><div class="gr"></div><button class="gl c" id="x" aria-label="閉じる"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M2 2l12 12M14 2L2 14"/></svg></button><h2 id="sn"></h2><p class="sub" id="sd"></p><div class="li" id="sr"></div><p class="ft" id="sf"></p><a class="cta" id="go" target="_blank" rel="noopener"></a></div></div>';

// ---- 決まった物 ----
var BIG = ['SBI証券', '楽天証券', 'マネックス証券', '松井証券', '野村證券', '大和証券', 'SMBC日興証券', 'みずほ証券'];
var SMALL_ORDER = ['岩井コスモ証券', '岡三証券', '三菱UFJ eスマート証券', '東海東京証券', 'DMM 株', 'GMOクリック証券'];
var COLORS = ['#a2845e', '#5b6fd6', '#6f8f1f', '#1a8fa8', '#c8487a', '#c06a2b', '#8a5cb8', '#2f9d6b'];
var MONEY = {
  win: ['当たった後のお金', 'お金は、当たってから入れれば間に合います。'],
  draw: ['入れておくお金', 'お金は、抽選の日までに口座へ入れます。<br>外れたら減りません。'],
  buy: ['買う時のお金', 'お金は、買う申し込みの時までに口座へ入れます。<br>買えなければ減りません。'],
  apply: ['申し込む時のお金', 'お金は、申し込む時に口座に要ります。<br>外れたら減りません。']
};
var NOACC = ['買う時のお金', '申し込むには、どこか1社の口座が要ります。<br>NISAの口座でなくても大丈夫です。'];
var HOL = ['2027-01-01', '2027-01-11', '2027-02-11', '2027-02-23', '2027-03-22', '2027-04-29', '2027-05-03', '2027-05-04', '2027-05-05', '2027-07-19', '2027-08-11', '2027-09-20', '2027-09-23', '2027-10-11', '2027-11-03', '2027-11-23', '2027-12-31',
  '2028-01-03', '2028-01-10', '2028-02-11', '2028-02-23', '2028-03-20', '2028-05-03', '2028-05-04', '2028-05-05', '2028-07-17', '2028-08-11', '2028-09-18', '2028-09-22', '2028-10-09', '2028-11-03', '2028-11-23', '2028-12-29'];
var ALL = 'すべて', KEY = 'kd_ky_b';

// ---- 小さい道具 ----
var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };
var num = function (s) { return Number(String(s == null ? '' : s).replace(/,/g, '').trim()) || 0; };
var pad = function (n) { return (n < 10 ? '0' : '') + n; };
var pd = function (s) { var m = String(s || '').match(/^\s*(\d{4})[\/-](\d{1,2})[\/-](\d{1,2})/); return m ? new Date(+m[1], m[2] - 1, +m[3]) : null; };
var md = function (d) { return d ? (d.getMonth() + 1) + '月' + d.getDate() + '日' : '未定'; };
var range = function (i) { return md(i.a) + '〜' + (i.a.getMonth() === i.z.getMonth() ? i.z.getDate() + '日' : md(i.z)); };
// 今日は日本時間の日付（端末の時間帯に左右されない）
var todayJ = function () { var t = new Date(Date.now() + 9 * 3600e3); return new Date(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()); };
var rgba = function (h, a) { var n = parseInt(h.slice(1), 16); return 'rgba(' + (n >> 16) + ',' + (n >> 8 & 255) + ',' + (n & 255) + ',' + a + ')'; };
var mem = {
  get: function () { try { return localStorage.getItem(KEY); } catch (e) { return null; } },
  set: function (v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
};

// ---- 予想（kabu-drop/tools/kdstats.py の judge_word・pick と同じ） ----
function judge(h, y) {
  y = y || {};
  var base = num(h.data10) || y.sotei;
  var p = y.last || y.bb || y.reader;
  if (!p || !base) return 'wait';
  if (y.rank === 'D') return 'skip';
  return p > base && (!y.rank || 'SAB'.indexOf(y.rank) >= 0) ? 'all' : 'skip';
}
function priceText(h, y, unit) {
  var p = num(h.data10);
  if (!p) (String(h.data3 || '').match(/\d[\d,]*(\.\d+)?/g) || []).forEach(function (s) { p = Math.max(p, num(s)); });
  if (!p) p = (y && y.sotei) || 0;
  return p ? (p * unit / 10000).toFixed(1).replace(/\.0$/, '') + '万円' : '';
}
function describe(h, easy) {
  if (easy) return String(easy);
  var s = String(h.data22 || '').replace(/<[^>]*>/g, '').trim();
  var k = s.indexOf('。');
  return s.length > 40 && k > 0 ? s.slice(0, k + 1) : s;
}
function stopped(h) {
  return Object.keys(h).some(function (k) { return k !== 'data22' && k !== 'data1' && /中止|延期/.test(String(h[k])); });
}

// ---- データ ----
var state = 'idle', RAW = null, BK = [], UPDATED = '';
function getJSON(u) { return fetch(u + '?' + Date.now(), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
function load() {
  if (state === 'loading' || state === 'ok') return;
  state = 'loading';
  var soft = function (p, d) { return p.catch(function () { return d; }); };
  Promise.all([
    getJSON('../kabu-data/ipo.json'), getJSON('../kabu-data/kanji.json'), getJSON('data/brokers.json'),
    soft(getJSON('../kabu-data/yoso.json'), {}), soft(getJSON('data/yasashii.json'), {}),
    soft(fetch('../kabu-data/updated.txt?' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }), '')
  ]).then(function (a) {
    var ipo = a[0], kanji = a[1], bk = a[2];
    if (!ipo || typeof ipo !== 'object' || !kanji || typeof kanji !== 'object' || !bk || !Array.isArray(bk.items)) throw new Error('data');
    RAW = { ipo: Array.isArray(ipo) ? ipo : Object.keys(ipo).map(function (k) { return ipo[k]; }), kanji: kanji, yoso: a[3] || {}, easy: a[4] || {} };
    BK = bk.items;
    var u = new Date(String(a[5]).trim());
    if (!isNaN(u)) { var j = new Date(u.getTime() + 9 * 3600e3); UPDATED = '日程は' + (j.getUTCMonth() + 1) + '月' + j.getUTCDate() + '日 ' + pad(j.getUTCHours()) + ':' + pad(j.getUTCMinutes()) + 'の物です。<br>予想は96ut.comの数字を元にしています。'; }
    else UPDATED = '';
    state = 'ok'; refresh();
  }).catch(function () { state = 'err'; refresh(); });
}
function items() {
  if (state !== 'ok') return [];
  var today = todayJ();
  return RAW.ipo.map(function (h) {
    var a = pd(h.data4), z = pd(h.data6);
    if (!a || !z || z < a || z < today || stopped(h)) return null;
    var y = RAW.yoso[h.code], k = RAW.kanji[h.code], unit = num(h.data8) || 100, names = [];
    if (k) [].concat(k.lead || [], k.list || [], k.add || []).forEach(function (n) { if (names.indexOf(n) < 0) names.push(n); });
    var n = String(h.data1 || '').replace(/株式会社|（株）|\(株\)/g, '').trim();
    var s = n.length > 10 ? n.split(/[ 　・]/)[0] : n;
    return { n: n, s: s.length > 2 ? s : n, d: describe(h, RAW.easy[h.code]), a: a, z: z, w: pd(h.data9), y: priceText(h, y, unit), j: judge(h, y), k: names };
  }).filter(Boolean).sort(function (p, q) { return p.a - q.a || p.z - q.z; }).map(function (i, n) { i.c = COLORS[n % COLORS.length]; return i; });
}
function broker(name) { for (var i = 0; i < BK.length; i++) if (BK[i].name === name) return BK[i]; return null; }
function moneyType(b) {
  if (b.fundWhen === 'draw') return String(b.fund || '').indexOf('購入申込') >= 0 ? 'buy' : 'draw';
  return MONEY[b.fundWhen] ? b.fundWhen : 'apply';
}
function smallNames() {
  var rest = BK.map(function (b) { return b.name; }).filter(function (n) { return BIG.indexOf(n) < 0; });
  var o = function (n) { var i = SMALL_ORDER.indexOf(n); return i < 0 ? 99 : i; };
  return rest.sort(function (a, b) { return o(a) - o(b); });
}

// ---- 画面 ----
var host = null, root = null, on = false, from = 'first', cur = null, page = 'pick', E = [], M = [], last = null;
var intro = false, counted = false; // intro：最初の2画面から始めた／counted：金額の数え上げは1回だけ
var $ = function (i) { return root.getElementById(i); };

function rowsHTML(names) {
  return names.map(function (n) { return '<button class="r" data-b="' + esc(n) + '">' + esc(n) + (cur === n ? TICK : CHEV) + '</button>'; }).join('');
}
function statusRows() {
  if (state === 'err') return '<div class="r">日程を読み込めませんでした</div><button class="r" data-retry>もう一度読み込む' + CHEV + '</button>';
  return '<div class="r" style="color:var(--sub)">読み込み中…</div>';
}
function lists() {
  $('big').innerHTML = rowsHTML(BIG);
  var none = '<button class="r" data-b="' + ALL + '">この中に無い' + CHEV + '</button>';
  $('small').innerHTML = (state === 'ok' ? rowsHTML(smallNames()) : statusRows()) + none;
  $('easy').innerHTML = state === 'ok' ? rowsHTML(BIG.concat(smallNames()).filter(function (n) { var b = broker(n); return b && b.fundWhen === 'win'; })) : statusRows();
}
function month(y, m, today) {
  var n = new Date(y, m + 1, 0).getDate(), f = new Date(y, m, 1).getDay();
  var h = '<div class="wd">' + '日月火水木金土'.split('').map(function (d) { return '<i>' + d + '</i>'; }).join('') + '</div>';
  var one = function (s) {
    var A = Math.max(1, s), Z = Math.min(n, s + 6), dA = new Date(y, m, A), dZ = new Date(y, m, Z), L = [];
    var bs = E.filter(function (i) { return i.a <= dZ && i.z >= dA; }).map(function (i) {
      var p = i.a < dA ? A : i.a.getDate(), q = i.z > dZ ? Z : i.z.getDate(), l = 0;
      while (l < L.length && L[l] >= p) l++;
      L[l] = q; return { i: i, p: p, q: q, l: l, a: i.a < dA, z: i.z > dZ };
    });
    h += '<div class="wk" style="height:' + (L.length ? 37 + L.length * 19 : 36) + 'px">';
    for (var k = 0; k < 7; k++) {
      var d = s + k, ok = d > 0 && d <= n, hol = ok && HOL.indexOf(y + '-' + pad(m + 1) + '-' + pad(d)) >= 0;
      h += '<i class="' + (k % 6 ? '' : 's') + (hol ? ' s' : '') + (ok && +new Date(y, m, d) === +today ? ' t' : '') + '"><span>' + (ok ? d : '') + '</span></i>';
    }
    h += bs.map(function (b) {
      return '<button class="ev' + (b.a ? ' a' : '') + (b.z ? ' z' : '') + '" data-i="' + E.indexOf(b.i) + '" aria-label="' + esc(b.i.s) + '" style="--c:' + b.i.c + ';--cbg:' + rgba(b.i.c, .22) + ';left:calc(' + (b.p - s) / 7 * 100 + '% + 2px);width:calc(' + (b.q - b.p + 1) / 7 * 100 + '% - 4px);top:' + (34 + b.l * 19) + 'px">' + (b.a ? '' : esc(b.i.s)) + '</button>';
    }).join('') + '</div>';
  };
  for (var s = 1 - f; s <= n; s += 7) one(s);
  return '<div class="mo">' + h + '</div>';
}
function fit() {
  var m = $('ms');
  if (!m.children.length || !m.clientWidth) return;
  var k = Math.max(0, Math.min(M.length - 1, Math.round(m.scrollLeft / m.clientWidth)));
  $('mt').textContent = (M[k].getMonth() + 1) + '月';
  m.style.height = m.children[k].offsetHeight + 'px';
}
function calendar() {
  var today = todayJ(), ms = $('ms');
  var k = ms.clientWidth ? Math.round(ms.scrollLeft / ms.clientWidth) : 0;
  M = [0, 1, 2].map(function (i) { return new Date(today.getFullYear(), today.getMonth() + i, 1); });
  E = items().filter(function (i) { return cur === ALL || i.k.indexOf(cur) >= 0; });
  $('bn').textContent = cur;
  $('cb').hidden = from !== 'app';
  $('old2').hidden = from === 'app';
  $('cc').hidden = state === 'err';
  ms.innerHTML = M.map(function (d) { return month(d.getFullYear(), d.getMonth(), today); }).join('');
  $('mt').textContent = (M[0].getMonth() + 1) + '月';
  $('ls').innerHTML = state !== 'ok' ? statusRows() : E.length ? E.map(function (i, n) {
    return '<button class="r it" data-i="' + n + '"><u style="background:' + i.c + '"></u><span>' + esc(i.n) + '<small>' + range(i) + '</small></span><span class="v">' + (i.y || '未定') + '</span></button>';
  }).join('') : '<div class="r" style="color:var(--sub)">今分かっている抽選は有りません</div>';
  $('bf').innerHTML = state === 'ok' ? UPDATED : '';
  ms.scrollLeft = k * ms.clientWidth;
  fit();
}
// 2枚目の絵は、1枚目が出てから読む
function pictures(id) {
  var a = $('p1'), b = $('p2');
  var next = function () { if (!b.getAttribute('src')) b.src = 'iri/2.webp'; };
  if (id === 'in2') next();
  if (!a.getAttribute('src')) { a.onload = a.onerror = next; a.src = 'iri/1.webp'; }
}
function countUp() {
  if (counted) return;
  counted = true;
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var el = $('amt'), t0 = null, A = 57000, Z = 124400;
  var put = function (v) { el.textContent = v.toLocaleString('en-US') + '円'; };
  var step = function (t) {
    if (t0 === null) t0 = t;
    var k = Math.min(1, (t - t0) / 900);
    put(k < 1 ? Math.round((A + (Z - A) * (1 - Math.pow(1 - k, 3))) / 100) * 100 : Z);
    if (k < 1) requestAnimationFrame(step);
  };
  put(A);
  requestAnimationFrame(step);
}
function show(id) {
  page = id;
  ['in1', 'in2', 'pick', 'other', 'bank', 'cal'].forEach(function (s) { $(s).hidden = s !== id; });
  var iri = id === 'in1' || id === 'in2';
  root.querySelector('main').className = iri ? 'iris' : '';
  if (iri) { pictures(id); if (id === 'in1') countUp(); }
  else if (id === 'cal') { $('ms').style.height = ''; $('ms').scrollLeft = 0; calendar(); }
  else {
    lists();
    var saved = !!(cur && mem.get()), back = saved || intro;
    $('pb').querySelector('button').setAttribute('data-go', saved ? 'cal' : 'in2');
    $('pb').hidden = !back; $('ps').hidden = back;
    $('old').hidden = from === 'app';
  }
  window.scrollTo(0, 0);
}
function refresh() {
  if (!root) return;
  if (state === 'ok' && cur && cur !== ALL && !broker(cur)) { cur = null; closeSheet(); show('pick'); return; }
  lists();
  if (page === 'cal') calendar();
}

// ---- 下から出る詳しい画面 ----
function sheet(i) {
  var b = cur === ALL ? null : broker(cur), f = b ? MONEY[moneyType(b)] : NOACC, sh = $('sh');
  $('sn').textContent = i.n;
  $('sd').textContent = i.d;
  var guess = i.j === 'all' ? '<span style="color:var(--up)">上がりそう</span>' : i.j === 'wait' ? 'まだ分かりません' : '見送り寄り';
  $('sr').innerHTML = [['申し込み', range(i)], ['当たりが分かる日', md(i.w)], [f[0], i.y ? i.y + 'くらい' : '未定'], ['今の予想', guess]]
    .map(function (r) { return '<div class="r">' + r[0] + '<span class="v">' + r[1] + '</span></div>'; }).join('')
    + (b ? '' : '<div class="r ks"><span>申し込める証券会社<small>' + (i.k.length ? i.k.map(function (k, n) { return '<b>' + esc(k) + (n < i.k.length - 1 ? '、' : '') + '</b>'; }).join('') : 'まだ分かりません') + '</small></span></div>');
  $('sf').innerHTML = f[1] + '<br>予想は外れる事が有ります。<br>買った株は、値下がりする事も有ります。<br>締め切りの時刻は、証券会社で違います。';
  var go = $('go');
  go.hidden = !(b && /^https:\/\//.test(b.url));
  if (!go.hidden) { go.textContent = b.name + 'を開く'; go.href = b.url; }
  last = root.activeElement;
  sh.style.transition = ''; sh.style.transform = '';
  sh.classList.add('on'); $('dim').classList.add('on');
  sh.scrollTop = 0;
  sh.classList.toggle('sc', sh.scrollHeight > sh.clientHeight + 1);
  $('x').focus({ preventScroll: true });
}
function closeSheet() {
  var sh = $('sh');
  if (!sh.classList.contains('on')) return;
  sh.style.transition = ''; sh.style.transform = '';
  sh.classList.remove('on'); $('dim').classList.remove('on');
  if (last && last.focus && last.isConnected) last.focus({ preventScroll: true });
}
// どこを触っても、下へなぞれば指に付いて閉じる。中身が長い時は普通にスクロールし、一番上で下へなぞった時だけ閉じる
function dragging() {
  var sh = $('sh'), g = null;
  var start = function (y, t) { g = { y: y, t: t, d: 0, v: 0, on: false }; };
  var move = function (y, t) {
    var d = y - g.y;
    g.v = (d - g.d) / Math.max(1, t - g.t); g.t = t; g.d = d;
    sh.style.transform = 'translateY(' + (d > 0 ? d : d * 40 / (40 - d)) + 'px)';
  };
  var begin = function (y) { g.on = true; g.y = y; sh.style.transition = 'none'; };
  var end = function () {
    if (!g) return;
    var h = g; g = null;
    if (!h.on) return;
    sh.style.transition = '';
    if (h.d + h.v * 180 > sh.offsetHeight * .35) closeSheet(); else sh.style.transform = '';
    var no = function (e) { e.preventDefault(); e.stopPropagation(); };
    sh.addEventListener('click', no, true);
    setTimeout(function () { sh.removeEventListener('click', no, true); }, 60);
  };
  var long = function () { return sh.classList.contains('sc'); };
  sh.addEventListener('pointerdown', function (e) { if (!(long() && e.pointerType === 'touch')) start(e.clientY, e.timeStamp); });
  sh.addEventListener('pointermove', function (e) {
    if (!g || (long() && e.pointerType === 'touch')) return;
    if (!g.on) { if (Math.abs(e.clientY - g.y) < 8) return; begin(e.clientY); try { sh.setPointerCapture(e.pointerId); } catch (x) {} return; }
    move(e.clientY, e.timeStamp);
  });
  sh.addEventListener('pointerup', function (e) { if (!(long() && e.pointerType === 'touch')) end(); });
  sh.addEventListener('pointercancel', function (e) { if (!(long() && e.pointerType === 'touch')) end(); });
  sh.addEventListener('touchstart', function (e) { if (!long()) return; g = null; if (e.touches.length === 1 && sh.scrollTop <= 0) start(e.touches[0].clientY, e.timeStamp); }, { passive: true });
  sh.addEventListener('touchmove', function (e) {
    if (!long() || !g) return;
    var y = e.touches[0].clientY;
    if (!g.on) {
      if (y - g.y <= 0) { g = null; return; }
      if (e.cancelable) e.preventDefault();
      if (y - g.y >= 8) begin(y);
      return;
    }
    if (e.cancelable) e.preventDefault();
    move(y, e.timeStamp);
  }, { passive: false });
  sh.addEventListener('touchend', function () { if (long()) end(); });
  sh.addEventListener('touchcancel', function () { if (long()) end(); });
}

// ---- 作る・開く・閉じる ----
var isDark = function () { return HTML.classList.contains('dark'); };
function themeColor() {
  var m = D_.querySelector('meta[name=theme-color]');
  var c = on ? (isDark() ? '#000000' : '#f2f2f7') : (isDark() ? '#0e1013' : '#ffffff');
  if (m && m.getAttribute('content') !== c) m.setAttribute('content', c);
}
function build() {
  var st = D_.createElement('style'); st.textContent = PAGE_CSS; D_.head.appendChild(st);
  host = D_.createElement('div'); host.id = 'ky'; host.lang = 'ja'; D_.body.appendChild(host);
  root = host.attachShadow({ mode: 'open' });
  root.innerHTML = '<style>' + CSS + '</style>' + MARKUP;
  root.addEventListener('click', function (e) {
    var t = e.target.closest ? e.target : e.target.parentNode;
    var el = t.closest('[data-b],[data-i],[data-go],[data-old],[data-retry],a[href]');
    if (!el) return;
    if (el.tagName === 'A') {
      // ホーム画面アプリ（iPhone）でも、外のリンクはSafari本体で開く（index.htmlと同じ）
      var ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
      var app = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches;
      var h = el.getAttribute('href') || '';
      if (!e.defaultPrevented && ios && app && /^https?:\/\//.test(h) && h.indexOf(location.origin) !== 0) { e.preventDefault(); location.href = 'x-safari-' + h; }
      return;
    }
    if (el.hasAttribute('data-b')) { cur = el.getAttribute('data-b'); mem.set(cur); show('cal'); }
    else if (el.hasAttribute('data-i')) sheet(E[+el.getAttribute('data-i')]);
    else if (el.hasAttribute('data-go')) { var to = el.getAttribute('data-go'); show(to); }
    else if (el.hasAttribute('data-retry')) { state = 'idle'; load(); refresh(); }
    else if (el.hasAttribute('data-old')) {
      // 「前から使っている人はこちら」を押した人は、次からも前の画面を出す
      if (el.getAttribute('data-old') === 'keep') { try { localStorage.setItem('kd_iri', 'app'); } catch (x) {} }
      close();
    }
  });
  $('x').onclick = closeSheet; $('dim').onclick = closeSheet;
  addEventListener('keydown', function (e) { if (on && e.key === 'Escape') closeSheet(); });
  addEventListener('resize', function () {
    if (!on || page !== 'cal') return;
    var ms = $('ms'), k = M.map(function (d) { return (d.getMonth() + 1) + '月'; }).indexOf($('mt').textContent);
    ms.scrollLeft = Math.max(0, k) * ms.clientWidth; fit();
  });
  var ms = $('ms');
  ms.addEventListener('scroll', fit, { passive: true });
  ms.addEventListener('keydown', function (e) {
    var k = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (k) { e.preventDefault(); ms.scrollBy({ left: k * ms.clientWidth, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); }
  });
  dragging();
  // ホーム画面アプリを開きっぱなしで日付が変わった時
  D_.addEventListener('visibilitychange', function () { if (on && page === 'cal' && D_.visibilityState === 'visible') calendar(); });
  var mo = new MutationObserver(function () { if (on) themeColor(); });
  mo.observe(HTML, { attributes: true, attributeFilter: ['class'] });
  var meta = D_.querySelector('meta[name=theme-color]');
  if (meta) mo.observe(meta, { attributes: true, attributeFilter: ['content'] });
}
function open(f) {
  if (!root) build();
  from = f === 'app' ? 'app' : 'first';
  on = true; HTML.classList.add('ky-on'); themeColor();
  var saved = mem.get();
  cur = saved || (from === 'app' ? ALL : null);
  if (state === 'err') state = 'idle';
  load();
  intro = from === 'first' && !saved; // 初めての人で、まだ証券会社を選んでいない時
  show(intro ? 'in1' : cur ? 'cal' : 'pick');
}
function close() {
  if (!on) return;
  closeSheet();
  on = false; HTML.classList.remove('ky-on'); themeColor();
  window.scrollTo(0, 0);
  // 隠れていた間は高さが測れないので、前の画面を作り直す
  if (window.KD_READY && window.renderAll) window.renderAll();
}
window.KOYOMI = { open: open, close: close };
})();

# KABU DROP：IPOの銘柄ごとのページ（検索から来てもらうための静的ページ）を作る
# 入力：kabu-data/ipo_hist.json（過去も含む全IPO）・ipo.json（今の一覧）・ipo_first.json（初値）
# 　　　yoso.json（判断の元にする予想）・kanji.json（扱う証券会社）・bunbai.json（立会外分売）
# 出力：kabu-drop/ipo/<コード>.html・kabu-drop/ipo/index.html・kabu-drop/bunbai/index.html・kabu-drop/sitemap.xml（sitemap-pages.xml も同じ中身）
# GitHub Actions（kabu-drop data）で kabu-data の更新のあとに毎回動く。外のサイトには触らない
import json, os, sys, html, re, datetime, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kdstats import judge_word, stats

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'kabu-data')
OUT = os.path.join(ROOT, 'kabu-drop', 'ipo')
BASE = 'https://inaba-tools.github.io/kabu-drop/'
JST = datetime.timezone(datetime.timedelta(hours=9))
TODAY = datetime.datetime.now(JST).date()
WD = '月火水木金土日'


def load(name, default):
    try:
        with open(os.path.join(DATA, name), encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def pd(s):
    try:
        return datetime.datetime.strptime((s or '').strip(), '%Y/%m/%d').date()
    except Exception:
        return None


def num(s):
    try:
        return float(str(s).replace(',', '').replace('円', '').strip())
    except Exception:
        return None


def md(d):
    return f'{d.month}月{d.day}日（{WD[d.weekday()]}）' if d else '未定'


def ymd(d):
    return f'{d.year}年{d.month}月{d.day}日' if d else '未定'


def yen(v):
    if v is None:
        return '未定'
    return f'{int(round(v)):,}円'


def man(v):
    # 金額を「12.4万円」のように短く
    a = abs(v)
    if a >= 10000:
        s = f'{a / 10000:.1f}'.rstrip('0').rstrip('.') + '万円'
    else:
        s = f'{int(round(a)):,}円'
    return s


def sign_man(d):
    if abs(d) < 0.5:
        return '±0円'
    return ('+' if d > 0 else '−') + man(d)


def e(s):
    return html.escape(str(s or ''), quote=True)


def br(s):
    # 画面の文章は「。」で改行（元データの<br>も改行にする）
    s = re.sub(r'<br\s*/?>', '\n', str(s or ''), flags=re.I)
    t = re.sub(r'。(?!$)', '。\n', e(s.strip()))
    return re.sub(r'\n+', '<br>', t)


def code_ok(c):
    return bool(re.fullmatch(r'[0-9A-Z]{4,5}', c or ''))


hist = load('ipo_hist.json', {})
for x in load('ipo.json', []):
    if isinstance(x, dict) and code_ok(x.get('code')):
        hist[x['code']] = x
first = load('ipo_first.json', {})
yoso = load('yoso.json', {})
kanji = load('kanji.json', {})
PR_EXTRA = ('iwaicosmo',)  # おすすめ(rec)ではないが紹介枠に出す会社
try:
    with open(os.path.join(ROOT, 'kabu-drop', 'data', 'brokers.json'), encoding='utf-8') as _f:
        BROKERS = [b for b in json.load(_f).get('items', []) if b.get('aff') and (b.get('rec') or b.get('id') in PR_EXTRA)]
except Exception:
    BROKERS = []

items = []
for code, x in hist.items():
    if not code_ok(code) or not x.get('data1'):
        continue
    unit = int(num(x.get('data8')) or 100)
    price = num(x.get('data10'))
    fo = first.get(code) or {}
    fopen = fo.get('open')
    it = {
        'code': code,
        'name': x.get('data1', '').strip(),
        'mkt': (x.get('data19') or '').strip(),
        'biz': re.sub(r'<br\s*/?>', '\n', (x.get('data22') or ''), flags=re.I).strip(),
        'site': (x.get('com') or '').strip(),
        'kari': (x.get('data3') or '').strip(),
        'price': price,
        'price_day': pd(x.get('data9')),
        'bb1': pd(x.get('data4')), 'bb2': pd(x.get('data6')),
        'draw': pd(x.get('data15')),
        'buy1': pd(x.get('data11')), 'buy2': pd(x.get('data13')),
        'list': pd(x.get('data18')),
        'unit': unit,
        'open': fopen,
        'raw': x,
        'kj': kanji.get(code) or {},
    }
    if price and fopen:
        it['diff'] = (fopen - price) * unit
        it['pct'] = (fopen / price - 1) * 100
    items.append(it)

items.sort(key=lambda i: (i['list'] or datetime.date(2100, 1, 1)), reverse=True)


def modified(i):
    # 上場から1週間たった株は内容が変わらないので、日付を固定（毎日の無駄な更新を防ぐ）
    if i['list'] and (TODAY - i['list']).days >= 7:
        return i['list'] + datetime.timedelta(days=1)
    return TODAY


def status(i):
    t = TODAY
    if i.get('open') is not None or (i['list'] and i['list'] < t):
        return '上場済み'
    if i['list'] and i['list'] == t:
        return '本日上場'
    if i['bb1'] and i['bb2'] and i['bb1'] <= t <= i['bb2']:
        return '抽選申込中'
    if i['bb1'] and t < i['bb1']:
        return '申込前'
    if i['buy1'] and i['buy2'] and i['buy1'] <= t <= i['buy2']:
        return '購入申込中'
    return '上場前'


CSS = """
:root{--bg:#f4f5f7;--card:#fff;--ink:#16181b;--sub:#3d434a;--mute:#6b727c;--faint:#9aa0a8;--line:#eef0f3;--bar:#dfe3e8;--g:#0f7a3d;--r:#c5221f;--b:#0b57d0;--gy:#5f6670;--on:#fff;--onsub:rgba(255,255,255,.82)}
@media (prefers-color-scheme:dark){:root{--bg:#0f1012;--card:#1b1e22;--ink:#eceef1;--sub:#c3c8ce;--mute:#9aa1a9;--faint:#7d838b;--line:#2b2f35;--bar:#33383f;--g:#1f8f4e;--r:#c74440;--b:#2f6fe0;--gy:#4a5058}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;line-height:1.5;-webkit-text-size-adjust:100%}
a{color:inherit;text-decoration:none}
.w{max-width:560px;margin:0 auto;padding:0 0 28px}
.bar{display:flex;align-items:center;gap:6px;font-weight:800;font-size:13px;padding:10px 16px 0}
.bar img{width:20px;height:20px;border-radius:5px}
.crumb{font-size:11px;color:var(--faint);margin:2px 16px 0}
h1{font-size:20px;line-height:1.35;margin:6px 16px 2px;font-weight:800}
.meta{font-size:12px;color:var(--mute);margin:0 16px}
.chip{display:inline-block;font-size:11px;font-weight:800;border-radius:999px;padding:1px 8px;margin-left:4px;vertical-align:1px;background:var(--bar);color:var(--sub)}
.chip.now{background:var(--b);color:#fff}
.prog{margin:10px 16px 0;display:flex;gap:4px}
.prog div{flex:1;text-align:center;font-size:10.5px;color:var(--faint)}
.prog div:before{content:"";display:block;height:5px;border-radius:3px;background:var(--bar);margin-bottom:4px}
.prog .done{color:var(--g)}.prog .done:before{background:var(--g)}
.prog .now{color:var(--b);font-weight:800}.prog .now:before{background:var(--b)}
.g{margin:8px 12px 0;display:grid;grid-template-columns:1fr 1fr;gap:8px}
.tile{background:var(--card);border-radius:16px;padding:11px 12px}
.tile .q{font-size:11.5px;color:var(--mute)}
.tile .a{font-size:19px;font-weight:900;line-height:1.25;margin-top:2px}
.tile .a.sm{font-size:15px}
.tile .a.mu{color:var(--mute)}
.tile .n{font-size:11px;color:var(--mute);margin-top:2px;line-height:1.4}
.tile.big{grid-column:1/3;color:var(--on)}
.tile.big .q,.tile.big .n{color:var(--onsub)}
.tile.big .a{font-size:30px;letter-spacing:-.3px}
.tile.big .a.dt{font-size:26px}
.tile.big.g1{background:var(--g)}.tile.big.r1{background:var(--r)}.tile.big.b1{background:var(--b)}.tile.big.y1{background:var(--gy)}
.box{margin:8px 12px 0;background:var(--card);border-radius:16px;padding:11px 12px}
.box .q{font-size:11.5px;color:var(--mute)}
.box p{margin:2px 0 0;font-size:13px;color:var(--sub)}
.box p.vd{font-size:19px;font-weight:900;color:var(--ink)}
.box p.s{font-size:11.5px;color:var(--mute)}
.box p a{text-decoration:underline}
.box .lk{display:inline-block;margin-top:4px;font-size:12px;color:var(--mute);text-decoration:underline}
details{margin:8px 12px 0;background:var(--card);border-radius:14px;padding:0 14px}
summary{list-style:none;cursor:pointer;font-size:14px;font-weight:800;padding:11px 0;display:flex;justify-content:space-between;align-items:center}
summary::-webkit-details-marker{display:none}
summary:after{content:"＋";color:var(--faint);font-weight:400}
details[open] summary:after{content:"－"}
.qa{border-top:1px solid var(--line);padding:9px 0}
.qa b{display:block;font-size:13px}
.qa span{font-size:13px;color:var(--sub)}
.sub{display:block;text-align:center;font-size:13px;color:var(--mute);text-decoration:underline;margin:10px 12px 0}
.pr{margin:8px 12px 0;background:var(--card);border-radius:16px;padding:11px 12px}
.pr .q{font-size:11.5px;color:var(--mute);display:flex;justify-content:space-between}
.pr .q i{font-style:normal;font-size:10px;border:1px solid var(--faint);border-radius:4px;padding:0 4px;color:var(--mute)}
.pr a{display:flex;align-items:center;gap:10px;padding:9px 0;border-top:1px solid var(--line)}
.pr a:first-of-type{border-top:0}
.pr a b{display:block;font-size:14px}
.pr a span{display:block;font-size:12px;color:var(--mute);line-height:1.4;margin-top:1px}
.pr a em{margin-left:auto;font-style:normal;font-size:12px;font-weight:800;color:var(--b);white-space:nowrap}
.pr .nt{font-size:10.5px;color:var(--faint);margin-top:4px}
.btn{display:block;margin:10px 12px 0;background:var(--ink);color:var(--bg);text-align:center;font-weight:800;font-size:15px;border-radius:14px;padding:13px}
.list{padding-bottom:4px}
.list a{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:10px 0;border-top:1px solid var(--line);font-size:13.5px}
.sec .list a:first-child{border-top:0}
.rw{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:9px 0;border-top:1px solid var(--line);font-size:13.5px}
.list .rw:first-child{border-top:0}
.rw small{font-size:11.5px;color:var(--mute)}
.list .r{font-size:12px;color:var(--mute);white-space:nowrap}
.list .gv{font-weight:800;color:var(--g)}.list .rv{font-weight:800;color:var(--r)}.list .bv{font-weight:800;color:var(--b)}
.sec{margin:8px 12px 0;background:var(--card);border-radius:16px;padding:11px 14px 4px}
.sec h2{font-size:14px;margin:0 0 2px}
.note{font-size:11.5px;color:var(--mute);margin:0 0 4px}
footer{font-size:10.5px;color:var(--faint);margin:12px 16px 0;line-height:1.6}
footer a{text-decoration:underline}
"""


def short(name):
    # 「株式会社」などを外し、全角英数を半角に（見出し用の短い会社名）
    s = unicodedata.normalize('NFKC', name)
    s = re.sub(r'^(株式会社|\(株\))\s*|\s*(株式会社|\(株\))$', '', s).strip()
    return s or name


def q(name):
    return f'"{e(short(name))}"'


def head(title, desc, url, ld):
    return f"""<!doctype html>
<html lang="ja"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}ogp.png">
<meta property="og:locale" content="ja_JP">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f4f5f7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1012" media="(prefers-color-scheme: dark)">
<link rel="icon" href="../favicon.png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body><div class="w">
<a class="bar" href="../"><img src="../icon-192.png" alt="" width="20" height="20">KABU DROP</a>
"""


FOOT = """<footer>
日程と値段は、証券会社・取引所の発表をもとに自動でまとめています。<br>
変わることがあるので、申し込む前に証券会社の画面で確かめてください。<br>
投資は自己判断でお願いします。<br>
<a href="../privacy.html">プライバシーポリシー</a>
</footer>
</div><script src="/kabu-drop/kd.js" defer></script></body></html>
"""


def crumbs_ld(name, url):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "KABU DROP", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "IPO日程一覧", "item": BASE + 'ipo/'},
        {"@type": "ListItem", "position": 3, "name": name, "item": url}]}


def rng(a, b):
    if a and b and a != b:
        return f'{md(a)}〜{md(b)}'
    return md(a or b)


def sd(d):
    # 短い日付「12/7(月)」
    return f'{d.month}/{d.day}({WD[d.weekday()]})' if d else '未定'


def srng(a, b):
    if a and b and a != b:
        return f'{sd(a)}〜{sd(b)}'
    return sd(a or b)


def need_money(i):
    # 当たった時に払うお金（決まっていなければ仮の値段の上限で目安）
    if i['price']:
        return i['price'] * i['unit'], False
    m = re.findall(r'[\d,]+', i['kari'] or '')
    if m:
        v = num(m[-1])
        if v:
            return v * i['unit'], True
    return None, False


def listed(i):
    return status(i) == '上場済み'


def prog(i):
    # ①申し込む→②当たりが分かる→③「買う」を押す→④上場 の進み具合（済み・今ここ）
    t = TODAY
    raw = [(i['bb1'], i['bb2'], '申し込む'), (i['draw'], i['draw'], '当たりが分かる'),
           (i['buy1'], i['buy2'], '「買う」を押す'), (i['list'], i['list'], '上場')]
    out = []
    for a, b, label in raw:
        end = b or a
        if listed(i) or (end and end < t):
            cls = 'done'
        elif a and a <= t <= end:
            cls = 'now'
        else:
            cls = ''
        out.append(f'<div class="{cls}">{label}</div>')
    return '<div class="prog">' + ''.join(out) + '</div>'


def left(d):
    n = (d - TODAY).days
    return '今日まで' if n <= 0 else f'あと{n}日'


def tile(q_, a, n='', cls='', acls=''):
    nn = f'<div class="n">{n}</div>' if n else ''
    return f'<div class="tile {cls}"><div class="q">{q_}</div><div class="a {acls}">{a}</div>{nn}</div>'


def tiles(i):
    # 知りたいことに答えるマス（いちばん大事な1つを大きく）
    t = TODAY
    need, est = need_money(i)
    ku = 'くらい' if est else ''
    unit = f'{i["unit"]:,}株'
    money_t = tile('当たったらいくら要る？', f'{man(need)}{ku}' if need else '未定',
                   (f'{unit}・{srng(i["buy1"], i["buy2"])}に払う' if i['buy1'] else f'{unit}・当たった人だけ') +
                   ('<br>値段が決まるまでの目安' if est else ''))
    if listed(i):
        if i.get('open') is not None and i['price']:
            d = i['diff']
            if d > 0.5:
                c, qq = 'g1', '当たって、上場した日に売ったら、いくら増えた？'
            elif d < -0.5:
                c, qq = 'r1', '当たって、上場した日に売ったら、いくら減った？'
            else:
                c, qq = 'y1', '当たって、上場した日に売ったら？'
            big = tile(qq, sign_man(d),
                       f'{man(i["price"] * i["unit"])}で買えた株が、上場した日に{man(i["open"] * i["unit"])}に（{unit}）', 'big ' + c)
        else:
            big = tile(f'{md(i["list"])}に上場しました', '結果をまとめ中', '上場した日の値段が分かったら、ここに出します', 'big y1', 'dt')
        return ('<div class="g">' + big +
                tile('いつ申し込めた？', srng(i['bb1'], i['bb2']), '受付は終わりました', '', 'sm mu') +
                tile('当たったらいくら要った？', man(need) if need else '未定', f'{unit}・当たった人だけ') + '</div>')
    if i['bb1'] and i['bb2'] and i['bb1'] <= t <= i['bb2']:
        big = tile('いつまで申し込める？', f'{md(i["bb2"])}まで',
                   f'{left(i["bb2"])}・証券会社のアプリで申し込む。<br>申し込むだけならタダ。', 'big b1', 'dt')
        second = tile('いつ当たりが分かる？', sd(i['draw']), f'上場は{sd(i["list"])}')
    elif i['bb1'] and t < i['bb1']:
        n = (i['bb1'] - t).days
        big = tile('いつ申し込める？', srng(i['bb1'], i['bb2']),
                   f'あと{n}日で始まる。<br>申し込むだけならタダ。', 'big b1', 'dt')
        second = tile('いつ当たりが分かる？', sd(i['draw']), f'上場は{sd(i["list"])}')
    elif i['draw'] and t <= i['draw'] and (not i['buy1'] or t < i['buy1']):
        big = tile('当たったか分かるのは？', md(i['draw']),
                   '申し込みは締め切りました。<br>証券会社のアプリで結果を見られます。', 'big b1', 'dt')
        second = tile('上場はいつ？', sd(i['list']), i['mkt'])
    elif i['buy2'] and t <= i['buy2']:
        big = tile('当たった人は「買う」をいつまでに押す？', f'{md(i["buy2"])}まで',
                   f'{left(i["buy2"])}・押さないと当たりが取り消し。<br>外れた人は何もしなくていい。', 'big b1', 'dt')
        second = tile('上場はいつ？', sd(i['list']), i['mkt'])
    elif i['list'] and i['list'] == t:
        big = tile('上場はいつ？', '今日上場します', '上場した日の値段が分かったら、ここに結果を出します。', 'big b1', 'dt')
        second = tile('抽選の申し込み', srng(i['bb1'], i['bb2']), '受付は終わりました', '', 'sm mu')
    else:
        big = tile('上場はいつ？', md(i['list']),
                   (f'{left(i["list"]).replace("まで", "")}・' if i['list'] else '') + '上場した日の値段が分かったら、ここに結果を出します。',
                   'big b1', 'dt')
        second = tile('抽選の申し込み', srng(i['bb1'], i['bb2']), '受付は終わりました', '', 'sm mu')
    return '<div class="g">' + big + money_t + second + '</div>'


SRC = '<a href="https://96ut.com/ipo/yoso.php" rel="nofollow noopener" target="_blank">96ut.com</a>'


def verdict(i):
    # KABU DROPの判断（アプリの画面・SNSの数え方と同じ judge_word を使う）
    y = yoso.get(i['code'])
    if not y:
        return None
    k = judge_word(i['raw'], y)[0]
    early = not (y.get('last') or y.get('bb'))
    return k, early


def verdict_box(i):
    v = verdict(i)
    if not v:
        return ''
    k, early = v
    if listed(i):
        d = i.get('diff')
        if d is None or k == 'wait':
            return ''
        up = d > 0.5
        hit = (k == 'all') == up
        word = '申し込む' if k == 'all' else '見送り'
        res = '上がった' if up else ('下がった' if d < -0.5 else '変わらなかった')
        return ('<div class="box"><div class="q">KABU DROPの判断は当たった？</div>'
                f'<p class="vd">「{word}」→ {res}<span class="chip">{"当たり" if hit else "外れ"}</span></p>'
                f'<p>予想は外れることもあります。<br>元にした予想：{SRC}</p></div>\n')
    if k == 'wait':
        t, n = '予想待ち', '予想が出たら、ここに判断を出します。'
    elif k == 'all':
        t, n = '申し込む', '買う値段より上がる予想で、人気の評価も高めです。'
    else:
        t, n = '見送り寄り', '人気の評価か予想の値段が、「申し込む」の基準に届いていません。'
    if early and k != 'wait':
        t = '今のところ' + t
        n += '<br>まだ予想が少ないので、変わることがあります。'
    return (f'<div class="box"><div class="q">申し込む？見送る？（KABU DROPの判断）</div><p class="vd">{t}</p>'
            f'<p>{n}<br>予想は外れることもあります。<br>元にした予想：{SRC}</p></div>\n')


def handled(i):
    # この株を扱うと発表された証券会社（主幹事を先に）
    kj = i['kj']
    return list(dict.fromkeys((kj.get('lead') or []) + (kj.get('list') or []) + (kj.get('add') or [])))


def kanji_box(i):
    hs = handled(i)
    if not hs:
        return ''
    lead = kj_names(i['kj'].get('lead') or [])
    rest = [h for h in hs if h not in (i['kj'].get('lead') or [])]
    h = f'<div class="box"><div class="q">{"どこで申し込めた？" if listed(i) else "どこで申し込める？"}</div>'
    if lead:
        h += f'<p><b>{lead}</b>（主幹事＝いちばん多く配る会社）</p>'
    if rest:
        h += f'<p>{kj_names(rest)}</p>'
    h += '<p class="s">ネットでは申し込めない会社もあります。'
    if not listed(i):
        h += '<br>扱う会社は、あとから増えることがあります。'
    return h + '</p></div>\n'


def kj_names(a):
    return '、'.join(e(x) for x in a)


def biz_text(s):
    s = s.strip()
    if s and not s.endswith('。'):
        s += '。' if '会社' in s else 'の会社。'
    return s


def pr_box(i):
    # 抽選に申し込むための証券口座（紹介リンク。どの株を扱うかは各社で確認）
    if not BROKERS:
        return ''
    hs = handled(i)
    ok = [b for b in BROKERS if b['name'] in hs]
    if listed(i) or not hs:
        groups = [('次のIPOの抽選に申し込むなら' if listed(i) else 'IPOの抽選には証券口座が要る', BROKERS)]
    elif ok:
        groups = [('この株の抽選に申し込める証券口座', ok)]
    else:
        groups = [('ほかのIPOの抽選で使える証券口座', BROKERS)]
    h = ''
    for hd, bs in groups:
        h += f'<div class="pr"><div class="q">{hd}<i>PR</i></div>'
        for b in bs:
            h += (f'<a href="{e(b["aff"])}" target="_blank" rel="nofollow noopener sponsored">'
                  f'<div><b>{e(b["name"])}</b><span>{e(b.get("feat", ""))}</span></div><em>口座を作る ›</em></a>')
        nt = '口座を作るのはタダ。<br>'
        if not listed(i) and hs and not ok:
            nt += 'この株を扱うかは、まだ発表されていません。'
        else:
            nt += 'この株を扱うかは、申し込む前に各社の画面で確かめてください。' if not listed(i) else 'どの株を扱うかは、各社の画面で確かめてください。'
        h += f'<div class="nt">{nt}</div></div>\n'
    return h


def stock_page(i):
    code, name = i['code'], i['name']
    sn = short(name)
    url = f'{BASE}ipo/{code}.html'
    st = status(i)
    if listed(i):
        title = f'{sn}（{code}）のIPOの初値と結果｜抽選日程・申し込めた証券会社｜KABU DROP'
    else:
        title = f'{sn}（{code}）のIPOは申し込む？抽選日程・証券会社・必要なお金｜KABU DROP'
    need, est = need_money(i)
    parts = [f'{sn}（{code}）のIPOの抽選の申込期間・抽選日・上場日']
    if i.get('open') is not None and i['price']:
        parts.append(f'公開価格{yen(i["price"])}・初値{yen(i["open"])}（{i["unit"]:,}株で{sign_man(i["diff"])}）')
    elif need:
        parts.append(f'当たったら必要なお金{man(need)}{"くらい" if est else ""}')
    desc = '、'.join(parts) + 'を、初めての人にも分かる言葉でまとめています。'

    sq = f'"{sn}"'
    faq = []
    if i['bb1'] and i['bb2']:
        faq.append((f'{sq}のIPOの抽選はいつ申し込める？',
                    f'{ymd(i["bb1"])}から{ymd(i["bb2"])}までです。当たったかどうかは{ymd(i["draw"])}に分かります。'))
    if need:
        faq.append((f'{sq}のIPOに当たったらいくら必要？',
                    f'{man(need)}{"くらい" if est else ""}です（{i["unit"]:,}株）。お金を払うのは当たった人だけです。'))
    hs = handled(i)
    if hs:
        ld_ = i['kj'].get('lead') or []
        faq.append((f'{sq}のIPOはどの証券会社で申し込める？',
                    (f'主幹事は{"、".join(ld_)}です。' if ld_ else '') + f'扱うと発表されているのは{"、".join(hs)}です。ネットでは申し込めない会社もあります。'))
    if i['list']:
        faq.append((f'{sq}の上場日はいつ？', f'{ymd(i["list"])}です{"（" + i["mkt"] + "）" if i["mkt"] else ""}。'))
    if i.get('open') is not None and i['price']:
        d = i['diff']
        if abs(d) < 0.5:
            a = f'上場した日の最初の値段（初値）は{yen(i["open"])}で、買った値段と同じでした。'
        else:
            a = f'上場した日の最初の値段（初値）は{yen(i["open"])}でした。{i["unit"]:,}株をその値段で売った場合、{man(d)}{"増えました" if d > 0 else "減りました"}。'
        faq.append((f'{sq}の初値はいくら？', a))

    ld = {"@context": "https://schema.org", "@graph": [
        crumbs_ld(sn, url),
        {"@type": "WebPage", "name": title, "url": url, "description": desc, "inLanguage": "ja",
         "dateModified": modified(i).isoformat(), "isPartOf": {"@type": "WebSite", "name": "KABU DROP", "url": BASE}},
    ]}
    if faq:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": qq, "acceptedAnswer": {"@type": "Answer", "text": aa}} for qq, aa in faq]})

    h = head(title, desc, url, ld)
    h += f'<div class="crumb"><a href="./">IPO日程一覧</a> › {e(sn)}</div>\n'
    chip = {'上場済み': '<span class="chip">上場済み</span>', '抽選申込中': '<span class="chip now">抽選申込中</span>',
            '購入申込中': '<span class="chip now">「買う」を押す期間</span>', '本日上場': '<span class="chip now">今日上場</span>',
            '申込前': '<span class="chip">申し込みはこれから</span>'}.get(st, '<span class="chip">上場前</span>')
    if st == '上場前' and i['draw'] and i['bb2'] and i['bb2'] < TODAY <= i['draw'] and (not i['buy1'] or TODAY < i['buy1']):
        chip = f'<span class="chip now">{"抽選結果の日" if TODAY == i["draw"] else "抽選結果待ち"}</span>'
    mk = f'{e(i["mkt"])}・' if i['mkt'] else ''
    h += f'<h1>{q(name)}のIPO</h1><div class="meta">{mk}{md(i["list"])}上場{chip}</div>\n'
    h += prog(i) + '\n' + tiles(i) + '\n'
    h += verdict_box(i)
    if not listed(i):
        h += kanji_box(i) + pr_box(i)

    if i['biz']:
        h += f'<div class="box"><div class="q">どんな会社？</div><p>{br(biz_text(i["biz"]))}</p>'
        if i['site'].startswith('http'):
            h += f'<a class="lk" href="{e(i["site"])}" rel="nofollow noopener" target="_blank">会社のサイトを見る</a>'
        h += '</div>\n'

    if listed(i):
        h += kanji_box(i) + pr_box(i)
    if faq:
        h += '<details><summary>よくある質問</summary>'
        for qq, aa in faq:
            h += f'<div class="qa"><b>{e(qq)}</b><span>{e(aa)}</span></div>'
        h += '</details>\n'

    h += '<a class="btn" href="../">これから抽選がある株を見る</a>\n'
    h += '<a class="sub" href="week.html">今週申し込めるIPOの一覧 ›</a>\n'
    h += '<a class="sub" href="../bunbai/">立会外分売の予定と結果 ›</a>\n'
    others = [o for o in items if o['code'] != code and status(o) != '上場済み'][:3]
    others += [o for o in items if o['code'] != code and status(o) == '上場済み'][:6 - len(others)]
    if others:
        h += '<details><summary>ほかの株のIPO</summary><div class="list">'
        for o in others:
            h += f'<a href="{o["code"]}.html"><span>{q(o["name"])}</span>{right(o)}</a>'
        h += '</div></details>\n'
    h += FOOT
    return h


def right(o):
    if o.get('diff') is not None:
        d = o['diff']
        c = 'gv' if d > 0.5 else ('rv' if d < -0.5 else '')
        return f'<span class="r {c}">{sign_man(d)}</span>'
    st = status(o)
    if st == '抽選申込中':
        return f'<span class="r bv">申し込める（{sd(o["bb2"])}まで）</span>'
    if st == '申込前':
        return f'<span class="r">申し込み {sd(o["bb1"])}から</span>'
    return f'<span class="r">{sd(o["list"])}上場</span>'


def index_page():
    url = BASE + 'ipo/'
    years = sorted({i['list'].year for i in items if i['list']}, reverse=True)
    ytxt = f'{years[0]}年' if years else ''
    title = f'IPO日程一覧（{ytxt}）｜抽選日・上場日・初値の結果｜KABU DROP'
    desc = f'{ytxt}のIPO（新しく上場する株）の抽選の申込期間・上場日・当たった人がいくら増えたかを、初めての人にも分かる言葉で一覧にしています。毎日自動で更新しています。'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "KABU DROP", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "IPO日程一覧", "item": url}]},
        {"@type": "CollectionPage", "name": title, "url": url, "description": desc, "inLanguage": "ja",
         "dateModified": TODAY.isoformat()},
    ]}
    up = sorted([i for i in items if status(i) != '上場済み'], key=lambda i: i['list'] or datetime.date(2100, 1, 1))
    done = [i for i in items if status(i) == '上場済み']
    wins = [i for i in done if i.get('diff') is not None]
    plus = [i for i in wins if i['diff'] > 0.5]
    h = head(title, desc, url, ld)
    h += '<div class="crumb"><a href="../">KABU DROP</a> › IPO日程一覧</div>\n'
    h += f'<h1>IPO日程一覧</h1><div class="meta">{ytxt}に上場する株・上場した株</div>\n'
    if wins:
        best = max(wins, key=lambda i: i['diff'])
        h += ('<div class="g">' + tile('上場した日に値段が上がった株は？', f'{len(plus)}社 / {len(wins)}社',
                                        f'いちばん増えたのは{q(best["name"])}の{sign_man(best["diff"])}（当たった人が上場した日に売った場合）', 'big g1') + '</div>\n')
    if up:
        h += '<div class="sec"><h2>これから上場する株</h2><div class="list">'
        for i in up:
            h += f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>{right(i)}</a>'
        h += '</div></div>\n'
    h += '<a class="btn" href="../">今日申し込める株をKABU DROPで見る</a>\n'
    h += '<a class="sub" href="week.html">今週申し込めるIPOの一覧 ›</a>\n'
    h += '<a class="sub" href="../bunbai/">立会外分売の予定と結果 ›</a>\n'
    h += '<a class="sub" href="../broker/">証券会社ごとの日程 ›</a>\n'
    if done:
        h += '<div class="sec"><h2>上場した株と、当たった人の結果</h2><p class="note">多くの株は100株から買えます。<br>その株数を上場した日の最初の値段で売った場合の差です。</p><div class="list">'
        for i in done:
            h += f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>{right(i)}</a>'
        h += '</div></div>\n'
    h += FOOT
    return h


def week_page():
    # 「今週申し込めるIPO」：今申し込める株・7日以内に申し込みが始まる株・7日以内に上場する株
    url = BASE + 'ipo/week.html'
    t = TODAY
    end = t + datetime.timedelta(days=7)
    now = sorted([i for i in items if i['bb1'] and i['bb2'] and i['bb1'] <= t <= i['bb2']], key=lambda i: i['bb2'])
    soon = sorted([i for i in items if i['bb1'] and t < i['bb1'] <= end], key=lambda i: i['bb1'])
    lst = sorted([i for i in items if i['list'] and t <= i['list'] <= end and not listed(i)], key=lambda i: i['list'])
    nxt = sorted([i for i in items if i['bb1'] and i['bb1'] > end], key=lambda i: i['bb1'])
    rng_txt = f'{t.month}月{t.day}日〜{end.month}月{end.day}日'
    title = '今週申し込めるIPO｜抽選の締切日・当たったら要るお金（毎日更新）｜KABU DROP'
    names = '、'.join(short(i['name']) for i in (now + soon)[:4])
    desc = (f'{rng_txt}に抽選に申し込めるIPO（新しく上場する株）を、締切日と当たったら要るお金つきでまとめています。'
            + (f'{names}など。' if names else '') + '毎日自動で更新しています。')
    allx = now + soon + lst
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "KABU DROP", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "IPO日程一覧", "item": BASE + 'ipo/'},
            {"@type": "ListItem", "position": 3, "name": "今週申し込めるIPO", "item": url}]},
        {"@type": "CollectionPage", "name": title, "url": url, "description": desc, "inLanguage": "ja",
         "dateModified": TODAY.isoformat()},
        {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "name": short(i['name']), "url": f'{BASE}ipo/{i["code"]}.html'}
            for n, i in enumerate(allx)]},
    ]}

    def money(i):
        need, est = need_money(i)
        return f'{man(need)}{"くらい" if est else ""}' if need else '未定'

    def row(i, right_txt, cls=''):
        return (f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>'
                f'<span class="r {cls}">{right_txt}<br><span style="font-weight:400;color:var(--mute)">当たったら{money(i)}</span></span></a>')

    h = head(title, desc, url, ld)
    h += '<div class="crumb"><a href="./">IPO日程一覧</a> › 今週申し込めるIPO</div>\n'
    h += f'<h1>今週申し込めるIPO</h1><div class="meta">{rng_txt}・毎日自動で更新</div>\n'
    if now:
        first = now[0]
        big = tile('今、抽選に申し込める株は？', f'{len(now)}社',
                   f'いちばん早い締切は{q(first["name"])}の{md(first["bb2"])}（{left(first["bb2"])}）。<br>申し込むだけならタダ。', 'big b1')
    elif soon:
        first = soon[0]
        big = tile('次に申し込めるのは？', md(first['bb1']),
                   f'{q(first["name"])}から。あと{(first["bb1"] - t).days}日で始まる。<br>申し込むだけならタダ。', 'big b1', 'dt')
    elif nxt:
        first = nxt[0]
        big = tile('今週は申し込める株がありません', f'次は{md(first["bb1"])}から',
                   f'{q(first["name"])}の抽選が始まる予定です。', 'big y1', 'dt')
    else:
        big = tile('今週は申し込める株がありません', '発表待ち', '新しい株が発表されたら、ここに出します。', 'big y1', 'dt')
    h += '<div class="g">' + big + '</div>\n'
    if now:
        h += '<div class="sec"><h2>今、申し込める株</h2><div class="list">'
        h += ''.join(row(i, f'{sd(i["bb2"])}まで', 'bv') for i in now)
        h += '</div></div>\n'
    if soon:
        h += '<div class="sec"><h2>今週中に申し込みが始まる株</h2><div class="list">'
        h += ''.join(row(i, f'{sd(i["bb1"])}から') for i in soon)
        h += '</div></div>\n'
    if lst:
        h += '<div class="sec"><h2>今週上場する株</h2><div class="list">'
        h += ''.join(row(i, f'{sd(i["list"])}上場') for i in lst)
        h += '</div></div>\n'
    h += ('<div class="box"><div class="q">申し込みの流れ</div><p>①証券会社のアプリで抽選に申し込む（タダ）。<br>'
          '②数日後に当たったか分かる。<br>③当たった人だけ「買う」を押してお金を払う。<br>④上場した日から売れる。</p></div>\n')
    h += '<a class="btn" href="../">KABU DROPで毎日の申し込みを見る</a>\n'
    h += '<details><summary>上場した株と、当たった人の結果</summary><div class="list">'
    h += ''.join(f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>{right(i)}</a>' for i in [x for x in items if listed(x)][:8])
    h += '</div></details>\n'
    h += FOOT
    return h


def bunbai_page():
    # 立会外分売：これからの予定と、過去の結果（100株ずつ、その日の最初の値段で売った場合）
    url = BASE + 'bunbai/'
    bun = load('bunbai.json', {})
    b = stats()['bunbai']
    iso = TODAY.isoformat()
    plan = sorted([x for x in bun.get('items', []) if x.get('kind') != 'past' and (x.get('end') or x.get('start') or '') >= iso],
                  key=lambda x: x.get('start') or '')
    past = sorted([x for x in bun.get('past', []) if x.get('open') and x.get('price')], key=lambda x: x['date'], reverse=True)
    dd = datetime.date.fromisoformat
    y = f'{TODAY.year}年'
    title = f'立会外分売の予定と結果（{y}）｜100株でいくら増えた？｜KABU DROP'
    desc = (f'立会外分売のこれからの予定と、過去{b["n"]}回の結果（100株を買って、その日の最初の値段で売ったらいくら増減したか）を、'
            '初めての人にも分かる言葉でまとめています。毎日自動で更新しています。')
    faq = [('立会外分売って何？', 'すでに上場している株を、前の日の終わりの値段より少し安く買える仕組みです。朝の取引が始まる前に売り出されます。'),
           ('いつ申し込む？', '証券会社の画面で、行われる日の前の日の夕方から当日の朝8時台までに申し込みます。時間は証券会社で違います。'),
           ('必ず買える？', '買えないこともあります。申し込みが多いと抽選などになります。買えなければお金は減りません。'),
           ('必ず得する？', f'いいえ。記録した{b["n"]}回では、増えた日が{b["win"]}回、減った日が{b["lose"]}回でした。いちばん大きい損は{yen(abs(b["max_loss"]))}です。')]
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "KABU DROP", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "立会外分売の予定と結果", "item": url}]},
        {"@type": "CollectionPage", "name": title, "url": url, "description": desc, "inLanguage": "ja", "dateModified": iso},
        {"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q1, "acceptedAnswer": {"@type": "Answer", "text": a1}} for q1, a1 in faq]}]}

    def res(x):
        d = (x['open'] - x['price']) * (x.get('unit') or 100)
        c = 'gv' if d > 0.5 else ('rv' if d < -0.5 else '')
        t = '±0円' if abs(d) < 0.5 else ('+' if d > 0 else '−') + yen(abs(d))
        return (f'<div class="rw"><span>{e(short(x["name"]).replace("ョ ン", "ョン"))}（{e(x["code"])}）<br><small>{sd(dd(x["date"]))}・{man(x["price"] * (x.get("unit") or 100))}で買えた</small></span>'
                f'<span class="r {c}">{t}</span></div>')

    h = head(title, desc, url, ld)
    h += '<div class="crumb"><a href="../">KABU DROP</a> › 立会外分売の予定と結果</div>\n'
    h += '<h1>立会外分売の予定と結果</h1><div class="meta">上場している株を、前の日より少し安く買える日・毎日自動で更新</div>\n'
    if plan:
        x = plan[0]
        s0, e0 = dd(x['start']), dd(x.get('end') or x['start'])
        h += '<div class="g">' + tile('次の立会外分売は？', srng(s0, e0), f'{q(x["name"])}（{e(x["code"])}）', 'big b1', 'dt') + '</div>\n'
        h += '<div class="sec"><h2>これからの予定</h2><div class="list">'
        for x in plan:
            s0, e0 = dd(x['start']), dd(x.get('end') or x['start'])
            pr = f'{man(x["price"] * (x.get("unit") or 100))}で買える' if x.get('price') else '値段は前の日の夕方に決まる'
            h += f'<div class="rw"><span>{e(short(x["name"]))}（{e(x["code"])}）<br><small>{pr}</small></span><span class="r bv">{srng(s0, e0)}</span></div>'
        h += '</div></div>\n'
    else:
        h += '<div class="g">' + tile('次の立会外分売は？', '発表待ち', '新しい予定が発表されたら、ここに出します。', 'big y1', 'dt') + '</div>\n'
    h += ('<div class="g">' + tile('増えた日は？', f'{b["win"]}回 / {b["n"]}回', f'{b["period"]}・減った日は{b["lose"]}回') +
          tile('1回の平均は？', f'{"+" if b["avg"] >= 0 else "−"}{yen(abs(b["avg"]))}', f'いちばん大きい損は−{yen(abs(b["max_loss"]))}') + '</div>\n')
    h += '<div class="sec"><h2>過去の結果</h2><p class="note">100株を買って、その日の最初の値段で売った場合の差です。<br>手数料と税金は入れていません。</p><div class="list">'
    h += ''.join(res(x) for x in past[:8]) + '</div></div>\n'
    if len(past) > 8:
        h += f'<details><summary>それより前の{len(past) - 8}回</summary><div class="list">' + ''.join(res(x) for x in past[8:]) + '</div></details>\n'
    ma = [x for x in BROKERS if x.get('id') == 'matsui']
    if ma:
        m = ma[0]
        h += (f'<div class="pr"><div class="q">立会外分売に申し込める証券口座<i>PR</i></div><a href="{e(m["aff"])}" target="_blank" rel="nofollow noopener sponsored">'
              f'<div><b>{e(m["name"])}</b><span>行われる日の朝8:30まで申し込める</span></div><em>口座を作る ›</em></a>'
              '<div class="nt">口座を作るのはタダ。<br>どの株を扱うかは、松井証券の画面で確かめてください。</div></div>\n')
    h += '<details><summary>よくある質問</summary>' + ''.join(f'<div class="qa"><b>{e(q1)}</b><span>{e(a1)}</span></div>' for q1, a1 in faq) + '</details>\n'
    h += '<a class="btn" href="../">KABU DROPで毎日の申し込みを見る</a>\n<a class="sub" href="../ipo/">IPO日程一覧 ›</a>\n'
    return h + FOOT


def sitemap():
    urls = [(BASE, TODAY, 'daily', '1.0'), (BASE + 'ipo/', TODAY, 'daily', '0.9'), (BASE + 'ipo/week.html', TODAY, 'daily', '0.9'), (BASE + 'bunbai/', TODAY, 'daily', '0.9'), (BASE + 'start.html', datetime.date(2026, 12, 22), 'monthly', '0.8')]
    for i in items:
        last = modified(i)
        urls.append((f'{BASE}ipo/{i["code"]}.html', last, 'daily' if status(i) != '上場済み' else 'monthly', '0.7'))
    # 証券会社ごとのページ（broker_pages.py が作った分）
    bdir = os.path.join(ROOT, 'kabu-drop', 'broker')
    for fn in sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []:
        if fn.endswith('.html'):
            urls.append((BASE + 'broker/' + ('' if fn == 'index.html' else fn), TODAY, 'daily', '0.9'))
    urls.append((BASE + 'privacy.html', datetime.date(2026, 12, 21), 'yearly', '0.3'))
    s = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u, d, c, p in urls:
        s += f'  <url><loc>{u}</loc><lastmod>{d.isoformat()}</lastmod><changefreq>{c}</changefreq><priority>{p}</priority></url>\n'
    return s + '</urlset>\n'


def write(path, text):
    old = None
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            old = f.read()
    if old != text:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    keep = set()
    for i in items:
        fn = f'{i["code"]}.html'
        keep.add(fn)
        write(os.path.join(OUT, fn), stock_page(i))
    keep.add('index.html')
    write(os.path.join(OUT, 'week.html'), week_page())
    write(os.path.join(OUT, 'index.html'), index_page())
    os.makedirs(os.path.join(ROOT, 'kabu-drop', 'bunbai'), exist_ok=True)
    write(os.path.join(ROOT, 'kabu-drop', 'bunbai', 'index.html'), bunbai_page())
    for fn in ('sitemap.xml', 'sitemap-pages.xml'):
        write(os.path.join(ROOT, 'kabu-drop', fn), sitemap())
    print(f'銘柄ページ {len(items)} 件を作成')

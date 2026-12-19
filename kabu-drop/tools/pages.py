# KABU DROP：IPOの銘柄ごとのページ（検索から来てもらうための静的ページ）を作る
# 入力：kabu-data/ipo_hist.json（過去も含む全IPO）・ipo.json（今の一覧）・ipo_first.json（初値）
# 出力：kabu-drop/ipo/<コード>.html・kabu-drop/ipo/index.html・kabu-drop/sitemap.xml
# GitHub Actions（kabu-drop data）で kabu-data の更新のあとに毎回動く。外のサイトには触らない
import json, os, html, re, datetime, unicodedata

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
:root{--bg:#f4f6f8;--card:#fff;--ink:#1a1d21;--sub:#5f6670;--mute:#8a919a;--line:#e8ebef;--g:#0f7a3d;--g2:#e6f4ea;--r:#c5221f;--r2:#fce8e6;--b:#0b57d0;--b2:#e8f0fe;--dot:#d5d9de}
@media (prefers-color-scheme:dark){:root{--bg:#0f1012;--card:#1b1e22;--ink:#eceef1;--sub:#b2b8bf;--mute:#8a919a;--line:#2b2f35;--g:#6fcf8e;--g2:#15281b;--r:#f28b82;--r2:#301a19;--b:#8ab4f8;--b2:#1b2738;--dot:#3a3f46}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;line-height:1.6;-webkit-text-size-adjust:100%}
a{color:inherit;text-decoration:none}
.w{max-width:560px;margin:0 auto;padding:0 0 36px}
.bar{display:flex;align-items:center;gap:8px;font-weight:800;font-size:15px;padding:14px 18px}
.bar img{width:26px;height:26px;border-radius:7px}
.crumb{font-size:12px;color:var(--mute);margin:0 18px 10px}
.hero{margin:0 14px;border-radius:24px;color:#fff;padding:22px 20px 20px;background:linear-gradient(160deg,#0f7a3d,#0a5a2c)}
.hero.dn{background:linear-gradient(160deg,#9b2c2c,#6e1f1f)}
.hero.ev{background:linear-gradient(160deg,#4a5563,#343c46)}
.hero.up{background:linear-gradient(160deg,#1d5fd6,#123f96)}
.hero .k{font-size:13px;opacity:.88}
.hero h1{font-size:21px;margin:2px 0 14px;line-height:1.4;font-weight:800}
.hero .big{font-size:44px;font-weight:900;letter-spacing:-1px;line-height:1.05;margin:2px 0}
.hero .mid{font-size:30px;font-weight:900;line-height:1.2;margin:2px 0}
.hero .s{font-size:14px;margin-top:8px;opacity:.95}
.pair{display:flex;gap:8px;margin:12px 14px 0}
.pair div{flex:1;background:var(--card);border-radius:16px;padding:12px 10px;text-align:center}
.pair b{display:block;font-size:20px}
.pair span{font-size:12px;color:var(--sub)}
.sec{margin:12px 14px 0;background:var(--card);border-radius:20px;padding:18px 18px 8px}
.sec h2{font-size:15px;margin:0 0 14px}
.tl{position:relative;padding-left:26px}
.tl:before{content:"";position:absolute;left:8px;top:8px;bottom:22px;width:2px;background:var(--line)}
.st{position:relative;padding:0 0 18px}
.st:before{content:"";position:absolute;left:-23px;top:5px;width:14px;height:14px;border-radius:50%;background:var(--card);border:2px solid var(--dot)}
.st.done:before{background:var(--g);border-color:var(--g)}
.st.now:before{background:var(--b);border-color:var(--b);box-shadow:0 0 0 4px var(--b2)}
.st .d{font-size:13px;font-weight:800;color:var(--sub)}
.st.done .d{color:var(--g)}.st.now .d{color:var(--b)}
.st .t{font-size:17px;font-weight:800}
.st .n{font-size:13px;color:var(--sub)}
.now-tag{display:inline-block;font-size:11px;font-weight:800;background:var(--b);color:#fff;border-radius:999px;padding:1px 8px;margin-left:6px;vertical-align:2px}
.p{font-size:15px;margin:0 0 12px}
.qa{border-top:1px solid var(--line);padding:12px 0}
.qa:first-of-type{border-top:0;padding-top:0}
.qa b{display:block;font-size:14px}
.qa span{font-size:14px;color:var(--sub)}
.btn{display:block;margin:14px 14px 0;background:var(--ink);color:var(--bg);text-align:center;font-weight:800;border-radius:16px;padding:16px}
.list a{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:13px 0;border-top:1px solid var(--line);font-size:15px}
.list a:first-child{border-top:0;padding-top:2px}
.list .r{font-size:13px;color:var(--sub);white-space:nowrap}
.list .gv{font-weight:800;color:var(--g)}.list .rv{font-weight:800;color:var(--r)}
.note{font-size:12px;color:var(--mute);margin:0 0 10px}
footer{font-size:12px;color:var(--mute);margin:18px 18px 0}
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
<meta name="theme-color" content="#f4f6f8">
<link rel="icon" href="../favicon.png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body><div class="w">
<a class="bar" href="../"><img src="../icon-192.png" alt="" width="26" height="26">KABU DROP</a>
"""


FOOT = """<footer>
日程と値段は、証券会社・取引所の発表をもとに自動でまとめています。<br>
変わることがあるので、申し込む前に証券会社の画面で確かめてください。<br>
投資は自己判断でお願いします。<br>
<a href="../privacy.html">プライバシーポリシー</a>
</footer>
</div></body></html>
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


def steps(i):
    t = TODAY
    raw = [
        (i['bb1'], i['bb2'], '抽選に申し込む', '証券会社のアプリで「欲しい」と出すだけ。お金はかからない'),
        (i['draw'], i['draw'], '当たったか分かる', '外れたら何も起きない'),
        (i['buy1'], i['buy2'], '当たった人は「買う」を押す', None),
        (i['list'], i['list'], '上場。売れるようになる', None),
    ]
    need, est = need_money(i)
    out = []
    for n, (a, b, title, note) in enumerate(raw):
        if n == 2:
            note = f'ここで{man(need)}{"くらい" if est else ""}が必要' if need else '当たった人だけお金を払う'
        if n == 3:
            note = f'この日の最初の値段は{man(i["open"] * i["unit"])}' if i.get('open') else 'この日から売れる'
        end = b or a
        if end and end < t:
            cls = 'done'
        elif a and a <= t <= (b or a):
            cls = 'now'
        else:
            cls = ''
        out.append((cls, rng(a, b), f'{"①②③④"[n]} {title}', note))
    return out


def hero(i):
    st = status(i)
    name = q(i['name'])
    need, est = need_money(i)
    if i.get('open') is not None and i['price']:
        d = i['diff']
        cls = 'hero' if d > 0.5 else ('hero dn' if d < -0.5 else 'hero ev')
        return (f'<div class="{cls}"><div class="k">{ymd(i["list"])}に上場した株</div><h1>{name}のIPO</h1>'
                f'<div class="k">抽選に当たって、上場した日に売った人は</div><div class="big">{sign_man(d)}</div>'
                f'<div class="s">{man(i["price"] * i["unit"])}で買えた株が、上場した日に{man(i["open"] * i["unit"])}に</div></div>')
    if st == '抽選申込中':
        k, big, s = '今、抽選に申し込めます', f'{md(i["bb2"])}まで', f'上場は{md(i["list"])}'
    elif st == '申込前':
        days = (i['bb1'] - TODAY).days if i['bb1'] else None
        k = f'抽選の申し込みまで あと{days}日' if days is not None else '抽選の申し込みはこれから'
        big, s = rng(i['bb1'], i['bb2']), f'上場は{md(i["list"])}'
    elif st == '購入申込中':
        k, big, s = '当たった人が「買う」を押す期間です', f'{md(i["buy2"])}まで', f'上場は{md(i["list"])}'
    elif st == '本日上場':
        k, big, s = '今日、上場します', md(i['list']), '最初の値段がついたら、ここに結果を出します'
    else:
        k, big, s = 'もうすぐ上場します', md(i['list']), '上場した日の値段が出たら、ここに結果を出します'
    money = f'<div class="s">当たったら払うお金：{man(need)}{"くらい" if est else ""}（{i["unit"]:,}株）</div>' if need else ''
    return (f'<div class="hero up"><div class="k">{ymd(i["list"])}に上場{"" if st == "本日上場" else "予定"}</div><h1>{name}のIPO</h1>'
            f'<div class="k">{k}</div><div class="mid">{big}</div><div class="s">{s}</div>{money}</div>')


def stock_page(i):
    code, name = i['code'], i['name']
    sn = short(name)
    url = f'{BASE}ipo/{code}.html'
    st = status(i)
    title = f'{sn}（{code}）のIPO｜抽選日程・当たったら必要なお金・初値の結果｜KABU DROP'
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
    h += f'<div class="crumb"><a href="../">KABU DROP</a> › <a href="./">IPO日程一覧</a> › {e(sn)}</div>\n'
    h += hero(i) + '\n'

    if i.get('open') is not None and i['price']:
        h += (f'<div class="pair"><div><b>{man(i["price"] * i["unit"])}</b><span>当たった時に<br>払ったお金</span></div>'
              f'<div><b>{man(i["open"] * i["unit"])}</b><span>上場した日の<br>最初の値段</span></div></div>\n')

    h += f'<div class="sec"><h2>{"いつ何をした？" if st == "上場済み" else "いつ何をする？"}</h2><div class="tl">'
    for cls, d, t, n in steps(i):
        tag = '<span class="now-tag">今ここ</span>' if cls == 'now' else ''
        h += f'<div class="st {cls}"><div class="d">{d}{tag}</div><div class="t">{e(t)}</div><div class="n">{e(n)}</div></div>'
    h += '</div></div>\n'

    if i['biz']:
        h += f'<div class="sec"><h2>どんな会社？</h2><p class="p">{br(i["biz"])}</p>'
        if i['site'].startswith('http'):
            h += f'<p class="note"><a href="{e(i["site"])}" rel="nofollow noopener" target="_blank" style="text-decoration:underline">会社のサイト</a>・{e(i["mkt"])}</p>'
        h += '</div>\n'

    if faq:
        h += '<div class="sec"><h2>よくある質問</h2>'
        for qq, aa in faq:
            h += f'<div class="qa"><b>{e(qq)}</b><span>{e(aa)}</span></div>'
        h += '</div>\n'

    h += '<a class="btn" href="../">これから抽選がある株を見る</a>\n'
    others = [o for o in items if o['code'] != code and status(o) != '上場済み'][:3]
    others += [o for o in items if o['code'] != code and status(o) == '上場済み'][:6 - len(others)]
    if others:
        h += '<div class="sec"><h2>ほかの株のIPO</h2><div class="list">'
        for o in others:
            h += f'<a href="{o["code"]}.html"><span>{q(o["name"])}</span>{right(o)}</a>'
        h += '</div></div>\n'
    h += FOOT
    return h


def right(o):
    if o.get('diff') is not None:
        d = o['diff']
        c = 'gv' if d > 0.5 else ('rv' if d < -0.5 else '')
        return f'<span class="r {c}">{sign_man(d)}</span>'
    st = status(o)
    if st == '抽選申込中':
        return f'<span class="r" style="color:var(--b);font-weight:800">申し込める（{md(o["bb2"])}まで）</span>'
    if st == '申込前':
        return f'<span class="r">申し込み {md(o["bb1"])}から</span>'
    return f'<span class="r">{md(o["list"])}上場</span>'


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
    if wins:
        best = max(wins, key=lambda i: i['diff'])
        h += (f'<div class="hero"><div class="k">{ytxt}に上場した株</div><h1>IPO日程一覧</h1>'
              f'<div class="k">上場した日に値段が上がった株</div><div class="big">{len(plus)}社 / {len(wins)}社</div>'
              f'<div class="s">いちばん増えたのは{q(best["name"])}の{sign_man(best["diff"])}</div></div>\n')
    if up:
        h += '<div class="sec"><h2>これから上場する株</h2><div class="list">'
        for i in up:
            h += f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>{right(i)}</a>'
        h += '</div></div>\n'
    h += '<a class="btn" href="../">今日申し込める株をKABU DROPで見る</a>\n'
    if done:
        h += '<div class="sec"><h2>上場した株と、当たった人の結果</h2><p class="note">多くの株は100株から買えます。<br>その株数を上場した日の最初の値段で売った場合の差です。</p><div class="list">'
        for i in done:
            h += f'<a href="{i["code"]}.html"><span>{q(i["name"])}</span>{right(i)}</a>'
        h += '</div></div>\n'
    h += FOOT
    return h


def sitemap():
    urls = [(BASE, TODAY, 'daily', '1.0'), (BASE + 'ipo/', TODAY, 'daily', '0.9')]
    for i in items:
        last = modified(i)
        urls.append((f'{BASE}ipo/{i["code"]}.html', last, 'daily' if status(i) != '上場済み' else 'monthly', '0.7'))
    urls.append((BASE + 'privacy.html', datetime.date(2026, 12, 17), 'yearly', '0.3'))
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
    write(os.path.join(OUT, 'index.html'), index_page())
    write(os.path.join(ROOT, 'kabu-drop', 'sitemap.xml'), sitemap())
    print(f'銘柄ページ {len(items)} 件を作成')

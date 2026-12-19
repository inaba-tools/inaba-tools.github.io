# KABU DROP：IPOの銘柄ごとのページ（検索から来てもらうための静的ページ）を作る
# 入力：kabu-data/ipo_hist.json（過去も含む全IPO）・ipo.json（今の一覧）・ipo_first.json（初値）
# 出力：kabu-drop/ipo/<コード>.html・kabu-drop/ipo/index.html・kabu-drop/sitemap.xml
# GitHub Actions（kabu-drop data）で kabu-data の更新のあとに毎回動く。外のサイトには触らない
import json, os, html, re, datetime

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
    # 画面の文章は「。」で改行
    return re.sub(r'。(?!$)', '。<br>', e(s))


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
        'biz': (x.get('data22') or '').strip(),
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
:root{--bg:#fff;--surf:#f4f6fa;--card:#fff;--ink:#1f1f1f;--sub:#5f6368;--mute:#8a9096;--line:#e6e9ef;--blue:#0b57d0;--blue2:#e8f0fe;--up:#137333;--upbg:#e6f4ea;--dn:#c5221f;--dnbg:#fce8e6}
@media (prefers-color-scheme:dark){:root{--bg:#0f1012;--surf:#17191c;--card:#1c1f23;--ink:#e8eaed;--sub:#b0b5bb;--mute:#8a9096;--line:#2c3036;--blue:#8ab4f8;--blue2:#1d2a3d;--up:#81c995;--upbg:#16291c;--dn:#f28b82;--dnbg:#301a19}}
*{box-sizing:border-box}
body{margin:0;background:var(--surf);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;line-height:1.7;-webkit-text-size-adjust:100%}
a{color:var(--blue);text-decoration:none}
.w{max-width:680px;margin:0 auto;padding:16px 16px 40px}
.top{display:flex;align-items:center;gap:8px;font-weight:700;color:var(--ink);margin:4px 0 12px}
.top img{width:28px;height:28px;border-radius:7px}
.crumb{font-size:12px;color:var(--mute);margin-bottom:8px}
.crumb a{color:var(--mute)}
h1{font-size:22px;line-height:1.4;margin:0 0 6px}
h2{font-size:16px;margin:0 0 8px}
.lead{color:var(--sub);font-size:14px;margin:0 0 14px}
.tag{display:inline-block;font-size:12px;font-weight:700;padding:2px 10px;border-radius:999px;background:var(--blue2);color:var(--blue);margin-right:6px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:16px;margin:0 0 12px}
dl{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:0;font-size:14px}
dt{color:var(--sub)}
dd{margin:0;font-weight:600}
.big{font-size:26px;font-weight:800;margin:2px 0}
.up{color:var(--up)}.dn{color:var(--dn)}
.note{font-size:12px;color:var(--mute)}
.cta{display:block;text-align:center;background:var(--blue);color:#fff;font-weight:700;border-radius:14px;padding:14px;margin:4px 0 12px}
@media (prefers-color-scheme:dark){.cta{color:#0f1012}}
ul.list{list-style:none;padding:0;margin:0}
ul.list li{border-top:1px solid var(--line)}
ul.list li:first-child{border-top:0}
ul.list a{display:flex;justify-content:space-between;gap:10px;padding:11px 2px;color:var(--ink);font-size:14px}
ul.list .r{color:var(--sub);white-space:nowrap;font-size:13px}
footer{font-size:12px;color:var(--mute);margin-top:18px}
"""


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
<link rel="icon" href="../favicon.png">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<style>{CSS}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head><body><div class="w">
<a class="top" href="../"><img src="../icon-192.png" alt="" width="28" height="28">KABU DROP</a>
"""


FOOT = """<footer>
日程と価格は各証券会社・取引所の公表をもとに自動でまとめています。<br>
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


def stock_page(i):
    code, name = i['code'], i['name']
    url = f'{BASE}ipo/{code}.html'
    st = status(i)
    y = i['list'].year if i['list'] else TODAY.year
    title = f'{name}（{code}）のIPO｜抽選日程・公開価格・初値｜KABU DROP'
    parts = [f'{name}（{code}）のIPOの抽選申込期間・抽選日・上場日']
    if i.get('open') is not None:
        parts.append(f'公開価格{yen(i["price"])}・初値{yen(i["open"])}')
    elif i['price']:
        parts.append(f'公開価格{yen(i["price"])}')
    elif i['kari']:
        parts.append(f'仮条件{i["kari"]}')
    desc = '、'.join(parts) + f'をまとめています。{i["mkt"] + "に" if i["mkt"] else ""}{ymd(i["list"])}上場{"" if st == "上場済み" else "予定"}。'

    faq = []
    if i['bb1'] and i['bb2']:
        faq.append((f'{name}のIPOの抽選はいつ申し込める？',
                    f'抽選の申込期間（ブックビルディング期間）は{ymd(i["bb1"])}から{ymd(i["bb2"])}までです。抽選日は{ymd(i["draw"])}です。'))
    if i['list']:
        faq.append((f'{name}の上場日はいつ？', f'{ymd(i["list"])}に{i["mkt"] or "取引所"}へ上場{"しました" if st == "上場済み" else "する予定です"}。'))
    if i['price']:
        need = i['price'] * i['unit']
        faq.append((f'{name}のIPOに当たったらいくら必要？',
                    f'公開価格は{yen(i["price"])}で、{i["unit"]:,}株から買えるので、当たった時に必要なお金は{yen(need)}です。'))
    if i.get('open') is not None and i['price']:
        d = i['diff']
        if abs(d) < 0.5:
            ans = f'初値は{yen(i["open"])}で、公開価格と同じでした。{i["unit"]:,}株を初値で売った場合、損も利益も出ません。'
        else:
            ans = f'初値は{yen(i["open"])}で、公開価格{yen(i["price"])}より{abs(i["pct"]):.1f}%{"高く" if d > 0 else "低く"}なりました。{i["unit"]:,}株を初値で売った場合、{man(d)}の{"利益" if d > 0 else "損"}です。'
        faq.append((f'{name}の初値はいくら？', ans))

    ld = {"@context": "https://schema.org", "@graph": [
        crumbs_ld(name, url),
        {"@type": "WebPage", "name": title, "url": url, "description": desc, "inLanguage": "ja",
         "dateModified": modified(i).isoformat(), "isPartOf": {"@type": "WebSite", "name": "KABU DROP", "url": BASE}},
    ]}
    if faq:
        ld["@graph"].append({"@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]})

    h = head(title, desc, url, ld)
    h += f'<div class="crumb"><a href="../">KABU DROP</a> › <a href="./">IPO日程一覧</a> › {e(name)}</div>\n'
    h += f'<h1>{e(name)}（{code}）のIPO</h1>\n'
    h += f'<p class="lead"><span class="tag">{st}</span>{e(i["mkt"])}{"・" if i["mkt"] else ""}{ymd(i["list"])}上場{"" if st == "上場済み" else "予定"}</p>\n'

    if i.get('open') is not None and i['price']:
        d = i['diff']
        cls = 'up' if d > 0.5 else ('dn' if d < -0.5 else '')
        h += '<div class="card"><h2>初値の結果</h2>'
        pct = '公開価格と同じ' if abs(d) < 0.5 else f'公開価格比 {"+" if d > 0 else "−"}{abs(i["pct"]):.1f}%'
        h += f'<div class="big {cls}">{sign_man(d)}</div>'
        h += f'<p class="note" style="margin:0">{i["unit"]:,}株を公開価格{yen(i["price"])}で買い、初値{yen(i["open"])}で売った場合（{pct}）</p></div>\n'

    h += '<div class="card"><h2>抽選と上場の日程</h2><dl>'
    h += f'<dt>抽選の申込</dt><dd>{md(i["bb1"])} 〜 {md(i["bb2"])}</dd>'
    h += f'<dt>抽選日</dt><dd>{md(i["draw"])}</dd>'
    h += f'<dt>購入の申込</dt><dd>{md(i["buy1"])} 〜 {md(i["buy2"])}</dd>'
    h += f'<dt>上場日</dt><dd>{md(i["list"])}</dd>'
    h += '</dl></div>\n'

    h += '<div class="card"><h2>価格</h2><dl>'
    if i['kari']:
        h += f'<dt>仮条件</dt><dd>{e(i["kari"])}</dd>'
    h += f'<dt>公開価格</dt><dd>{yen(i["price"])}</dd>'
    if i['price']:
        h += f'<dt>当たった時に必要なお金</dt><dd>{yen(i["price"] * i["unit"])}（{i["unit"]:,}株）</dd>'
    if i.get('open') is not None:
        h += f'<dt>初値</dt><dd>{yen(i["open"])}</dd>'
    h += '</dl></div>\n'

    if i['biz']:
        h += f'<div class="card"><h2>何をしている会社？</h2><p style="margin:0;font-size:14px">{br(i["biz"])}</p>'
        if i['site'].startswith('http'):
            h += f'<p class="note" style="margin:8px 0 0"><a href="{e(i["site"])}" rel="nofollow noopener" target="_blank">会社の公式サイト</a></p>'
        h += '</div>\n'

    if faq:
        h += '<div class="card"><h2>よくある質問</h2>'
        for q, a in faq:
            h += f'<p style="margin:0 0 4px;font-weight:700;font-size:14px">{e(q)}</p><p style="margin:0 0 12px;font-size:14px">{br(a)}</p>'
        h += '</div>\n'

    h += '<a class="cta" href="../">ほかのIPOの日程もKABU DROPで見る</a>\n'
    others = [o for o in items if o['code'] != code][:6]
    if others:
        h += '<div class="card"><h2>ほかのIPO</h2><ul class="list">'
        for o in others:
            h += f'<li><a href="{o["code"]}.html"><span>{e(o["name"])}</span><span class="r">{md(o["list"])}上場</span></a></li>'
        h += '</ul></div>\n'
    h += FOOT
    return h


def index_page():
    url = BASE + 'ipo/'
    years = sorted({i['list'].year for i in items if i['list']}, reverse=True)
    ytxt = f'{years[0]}年' if years else ''
    title = f'IPO日程一覧（{ytxt}）｜抽選日・上場日・初値の結果｜KABU DROP'
    desc = f'{ytxt}のIPO（新規上場株）の抽選申込期間・抽選日・上場日・公開価格・初値の結果を一覧でまとめています。毎日自動で更新しています。'
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "KABU DROP", "item": BASE},
            {"@type": "ListItem", "position": 2, "name": "IPO日程一覧", "item": url}]},
        {"@type": "CollectionPage", "name": title, "url": url, "description": desc, "inLanguage": "ja",
         "dateModified": TODAY.isoformat()},
    ]}
    h = head(title, desc, url, ld)
    h += '<div class="crumb"><a href="../">KABU DROP</a> › IPO日程一覧</div>\n'
    h += f'<h1>IPO日程一覧（{ytxt}）</h1>\n'
    h += '<p class="lead">新しく上場する株（IPO）の抽選日・上場日・初値の結果です。<br>毎日自動で更新しています。</p>\n'
    up = [i for i in items if status(i) != '上場済み']
    done = [i for i in items if status(i) == '上場済み']
    up.sort(key=lambda i: i['list'] or datetime.date(2100, 1, 1))
    if up:
        h += '<div class="card"><h2>これから上場</h2><ul class="list">'
        for i in up:
            h += f'<li><a href="{i["code"]}.html"><span>{e(i["name"])}</span><span class="r">{status(i)}・{md(i["list"])}上場</span></a></li>'
        h += '</ul></div>\n'
    h += '<a class="cta" href="../">今日申し込むIPOをKABU DROPで見る</a>\n'
    if done:
        h += '<div class="card"><h2>上場した株と初値の結果</h2><ul class="list">'
        for i in done:
            if i.get('diff') is not None:
                d = i['diff']
                r = f'<span class="{"up" if d > 0.5 else ("dn" if d < -0.5 else "")}">{sign_man(d)}</span>'
            else:
                r = md(i['list'])
            h += f'<li><a href="{i["code"]}.html"><span>{e(i["name"])}</span><span class="r">{r}</span></a></li>'
        h += '</ul><p class="note" style="margin:8px 0 0">金額は、売買の単位（多くは100株）を公開価格で買って初値で売った場合の差です。</p></div>\n'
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

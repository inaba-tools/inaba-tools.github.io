# KABU DROP：証券会社ごとのページ（「SBI証券 IPO」などの検索から来てもらう静的ページ）を作る
# 入力：kabu-data の ipo / ipo_hist / ipo_first / kanji / yoso / updated と kabu-drop/data の brokers / yasashii
# 出力：1画面をタブ（暦・一覧・決まり・結果）で分けた kabu-drop/broker/<id>.html と kabu-drop/broker/index.html（--only <id> --out <dir> で1社だけ）
# 見た目と暦の並べ方は kabu-drop/koyomi.js と同じ。pages.py は import すると書き出すので、小さい道具はここに持つ
import argparse, calendar, datetime, html, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from kdstats import judge_word

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'kabu-data')
KD = os.path.join(ROOT, 'kabu-drop')
BASE = 'https://inaba-tools.github.io/kabu-drop/'
JST = datetime.timezone(datetime.timedelta(hours=9))
COLORS = ['#a2845e', '#5b6fd6', '#6f8f1f', '#1a8fa8', '#c8487a', '#c06a2b', '#8a5cb8', '#2f9d6b']
HOL = set('''2027-01-01 2027-01-11 2027-02-11 2027-02-23 2027-03-22 2027-04-29 2027-05-03 2027-05-04 2027-05-05
2027-07-19 2027-08-11 2027-09-20 2027-09-23 2027-10-11 2027-11-03 2027-11-23 2027-12-31 2028-01-03 2028-01-10
2028-02-11 2028-02-23 2028-03-20 2028-05-03 2028-05-04 2028-05-05 2028-07-17 2028-08-11 2028-09-18 2028-09-22
2028-10-09 2028-11-03 2028-11-23 2028-12-29'''.split())


def load(path, default):
    try:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return default


def e(s):
    return html.escape(str(s or ''), quote=True)


def num(s):
    try:
        return float(str(s).replace(',', '').replace('円', '').strip())
    except Exception:
        return 0


def pd(s):
    m = re.match(r'\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})', str(s or ''))
    try:
        return datetime.date(*map(int, m.groups())) if m else None
    except ValueError:
        return None


def md(d):
    return f'{d.month}月{d.day}日'


def period(a, z):
    return f'{md(a)}〜{z.day}日' if (a.year, a.month) == (z.year, z.month) else f'{md(a)}〜{md(z)}'


def lines(text):
    # 「。」ごとに1行
    return ''.join(f'<span class="s">{e(s)}</span>' for s in re.split(r'(?<=。)', str(text or '').strip()) if s.strip())


# brokers.json の短い言葉を「です・ます」にする（意味は変えない）。表に無い言葉はそのまま出す
PLAIN = {
    '抽選日の18時まで': '抽選日の18時までに入れます。',
    '抽選日まで（同じお金でほかのIPOにも申し込める）': '抽選日までに入れます。同じお金で、ほかのIPOにも申し込めます。',
    '当たってから': '当たってから入れます。',
    '当たってから（申込のときはいらない）': '当たってから入れます。申し込む時は要りません。',
    '申込のとき（抽選が終わるまで使えない）': '申し込む時に要ります。抽選が終わるまで、そのお金は使えません。',
    '申込のとき（同じお金でほかのIPOにも申し込める）': '申し込む時に要ります。同じお金で、ほかのIPOにも申し込めます。',
    '申込のとき': '申し込む時に要ります。',
    '購入申込のとき（抽選の前）': '購入を申し込む時に要ります。抽選の前です。',
    '購入申込の最終日15時まで': '購入を申し込む最終日の、15時までに入れます。',
    '全部が抽選。100株までのことが多い': '全部が抽選です。100株までの事が多いです。',
    '多く申し込むほど当たりやすい＋ポイントの枠': '多く申し込むほど当たりやすいです。ポイントの枠も有ります。',
    '抽選': '抽選です。',
    '1口座1票の平等抽選': '1つの口座で1票の、平等な抽選です。',
    '1人1回の平等抽選': '1人1回の、平等な抽選です。',
    '平等抽選': '平等な抽選です。',
    '完全平等抽選': '完全に平等な抽選です。',
    'ネットは1人1票の平等抽選（10%）': 'ネットは、1人1票の平等な抽選です（10%）。',
    '結果が出たらすぐ使える': '結果が出たら、すぐ使えます。',
    '結果が出たら使える': '結果が出たら使えます。',
    'お金は拘束されない': 'お金は拘束されません。',
    '入金していないので何もなし': 'まだ入金していないので、何も起きません。',
    'そのまま使える': 'そのまま使えます。',
    '落選がわかったらすぐ使える': '外れたと分かったら、すぐ使えます。',
}


def sentence(text):
    t = str(text or '').strip()
    if not t:
        return lines('証券会社の画面で確認してください。')
    return lines(PLAIN.get(t) or t.rstrip('。') + '。')


def short_name(s):
    return re.sub(r'株式会社|（株）|\(株\)', '', str(s or '')).strip()


def describe(h, easy):
    if easy:
        return str(easy)
    s = re.sub(r'<[^>]*>', '', str(h.get('data22') or '')).strip()
    k = s.find('。')
    return s[:k + 1] if len(s) > 40 and k > 0 else s


def names_of(k):
    k = k or {}
    return set((k.get('lead') or []) + (k.get('list') or []) + (k.get('add') or []))


def stopped(h):
    return any(k not in ('data1', 'data22') and re.search('中止|延期', str(v)) for k, v in h.items())


class Data:
    def __init__(self, today):
        self.today = today
        ipo = load(os.path.join(DATA, 'ipo.json'), [])
        self.ipo = [h for h in (ipo if isinstance(ipo, list) else ipo.values()) if isinstance(h, dict)]
        self.hist = load(os.path.join(DATA, 'ipo_hist.json'), {})
        for h in self.ipo:
            self.hist[h.get('code')] = h
        self.first = load(os.path.join(DATA, 'ipo_first.json'), {})
        self.kanji = load(os.path.join(DATA, 'kanji.json'), {})
        self.yoso = load(os.path.join(DATA, 'yoso.json'), {})
        self.easy = load(os.path.join(KD, 'data', 'yasashii.json'), {})
        self.brokers = load(os.path.join(KD, 'data', 'brokers.json'), {}).get('items', [])
        try:
            with open(os.path.join(DATA, 'updated.txt'), encoding='utf-8') as f:
                u = datetime.datetime.fromisoformat(f.read().strip().replace('Z', '+00:00')).astimezone(JST)
            self.updated = f'{u.year}年{u.month}月{u.day}日 {u:%H:%M}の日程です。'
        except Exception:
            self.updated = ''

    def items(self):
        out = []
        for h in self.ipo:
            a, z = pd(h.get('data4')), pd(h.get('data6'))
            if not a or not z or z < a or z < self.today or stopped(h):
                continue
            c = str(h.get('code') or '')
            y = self.yoso.get(c) or {}
            p = num(h.get('data10'))
            if not p:
                p = max([num(s) for s in re.findall(r'\d[\d,]*(?:\.\d+)?', str(h.get('data3') or ''))] or [0])
            p = p or y.get('sotei') or 0
            unit = int(num(h.get('data8')) or 100)
            cost = f'{p * unit / 10000:.1f}'.removesuffix('.0') + '万円' if p else ''
            out.append(dict(code=c, name=short_name(h.get('data1')), desc=describe(h, self.easy.get(c)), a=a, z=z,
                            unit=unit, cost=cost, judge=judge_word(h, y)[0], brokers=names_of(self.kanji.get(c))))
        out.sort(key=lambda i: (i['a'], i['z']))
        for n, i in enumerate(out):
            i['color'] = COLORS[n % len(COLORS)]
            i['short'] = i['name']
            if len(i['name']) > 10:
                s = re.split(r'[ 　・]', i['name'])[0]
                i['short'] = s if len(s) > 2 else i['name']
        return out

    def results(self, broker):
        out = []
        for c, f in self.first.items():
            h = self.hist.get(c)
            d, op = pd(f.get('date')), num(f.get('open'))
            if not h or broker not in names_of(self.kanji.get(c)) or not d or d > self.today:
                continue
            price = num(h.get('data10'))
            if price and op:
                unit = int(num(h.get('data8')) or 100)
                out.append((d, short_name(h.get('data1')), round((op - price) * unit), unit, c))
        return sorted(out, reverse=True)


def month_html(y, m, items, today, hint=''):
    n = calendar.monthrange(y, m)[1]
    f = (datetime.date(y, m, 1).weekday() + 1) % 7
    h = f'<div class="mo"><h3>{m}月<small>{hint}</small></h3><div class="wd">' + ''.join(f'<i>{d}</i>' for d in '日月火水木金土') + '</div>'
    for s in range(1 - f, n + 1, 7):
        lo, hi = max(1, s), min(n, s + 6)
        d_lo, d_hi = datetime.date(y, m, lo), datetime.date(y, m, hi)
        lanes, bars = [], ''
        for i in items:
            if i['a'] > d_hi or i['z'] < d_lo:
                continue
            p = lo if i['a'] < d_lo else i['a'].day
            q = hi if i['z'] > d_hi else i['z'].day
            l = 0
            while l < len(lanes) and lanes[l] >= p:
                l += 1
            lanes[l:l + 1] = [q]
            before, after = i['a'] < d_lo, i['z'] > d_hi
            rgb = ','.join(str(int(i['color'][k:k + 2], 16)) for k in (1, 3, 5))
            bars += (f'<b class="ev{" a" if before else ""}{" z" if after else ""}" style="--c:{i["color"]};--cbg:rgba({rgb},.22);'
                     f'left:calc({(p - s) / 7 * 100:.4f}% + 2px);width:calc({(q - p + 1) / 7 * 100:.4f}% - 4px);top:{28 + l * 15}px">'
                     f'{"" if before else e(i["short"])}</b>')
        h += f'<div class="wk" style="height:{30 + len(lanes) * 15 if lanes else 29}px">'
        for k in range(7):
            d = s + k
            cls = []
            if k in (0, 6) or (0 < d <= n and f'{y}-{m:02d}-{d:02d}' in HOL):
                cls.append('o')
            if 0 < d <= n and datetime.date(y, m, d) == today:
                cls.append('t')
            h += f'<i class="{" ".join(cls)}"><span>{d if 0 < d <= n else ""}</span></i>'
        h += bars + '</div>'
    return h + '</div>'


def calendar_html(items, today):
    if not items:
        return ''
    # 次の始まりの月（受付中があれば今月）。抽選の期間が次の月に掛かる時は、次の月も出す
    start = max(items[0]['a'], today).replace(day=1)
    nxt = (start + datetime.timedelta(days=32)).replace(day=1)
    months = [start] + ([nxt] if any(i['z'] >= nxt for i in items) else [])
    out = ''
    for n, d in enumerate(months):
        hint = '' if len(months) < 2 else (f'横にすべらせると{months[1].month}月' if n == 0 else f'戻ると{months[0].month}月')
        out += month_html(d.year, d.month, items, today, hint)
    return ('<div class="card cal"><div class="ms" tabindex="0" role="group" aria-label="申し込める期間の暦">'
            + out + '</div></div>')


CSS = '''
:root{color-scheme:light dark;--bg:#f2f2f7;--card:#fff;--ink:#000;--sub:#6c6c70;--line:#c6c6c8;--tint:#5f7a1e;--ontint:#fff;--press:#e5e5ea;--up:#248a3d;--m:88%;--mc:#000}
@media (prefers-color-scheme:dark){:root{--bg:#000;--card:#1c1c1e;--ink:#fff;--sub:#98989f;--line:#38383a;--tint:#a9c95a;--ontint:#16200a;--press:#2c2c2e;--up:#30d158;--m:65%;--mc:#fff}}
*{box-sizing:border-box;min-width:0;margin:0;padding:0;-webkit-tap-highlight-color:transparent}
body{background:var(--bg);color:var(--ink);font:15px/20px -apple-system,BlinkMacSystemFont,"Hiragino Sans","Hiragino Kaku Gothic ProN","Noto Sans JP",sans-serif;-webkit-text-size-adjust:100%;overflow-wrap:anywhere;line-break:strict;word-break:auto-phrase}
a{color:inherit;text-decoration:none}:focus-visible{outline:3px solid var(--tint);outline-offset:-3px}
main{display:block;max-width:430px;margin:auto;padding:env(safe-area-inset-top) 0 env(safe-area-inset-bottom)}
.s{display:block}.nw{display:inline-block}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.home{display:inline-flex;align-items:center;gap:7px;min-height:44px;padding:0 20px;font-size:14px;font-weight:600;color:var(--sub)}
.home img{width:22px;height:22px;border-radius:6px}
h1{font-size:23px;line-height:29px;font-weight:700;letter-spacing:-.02em;padding:0 20px}
.ans{padding:4px 20px 0}
.tabs>input{position:absolute;opacity:0;width:1px;height:1px}
.seg{display:flex;margin:8px 16px 0;padding:2px;border-radius:24px;background:var(--press)}
.seg label{flex:1;display:grid;place-items:center;min-height:44px;border-radius:22px;font-weight:600;cursor:pointer}
.pane{display:none}
#t1:checked~#p1,#t2:checked~#p2,#t3:checked~#p3,#t4:checked~#p4{display:block}
#t1:checked~.seg [for=t1],#t2:checked~.seg [for=t2],#t3:checked~.seg [for=t3],#t4:checked~.seg [for=t4]{background:var(--card);box-shadow:0 1px 6px rgba(0,0,0,.14)}
#t1:focus-visible~.seg [for=t1],#t2:focus-visible~.seg [for=t2],#t3:focus-visible~.seg [for=t3],#t4:focus-visible~.seg [for=t4]{outline:3px solid var(--tint)}
.card{background:var(--card);border-radius:26px;margin:8px 16px 0;overflow:hidden}
.ms{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none}.ms::-webkit-scrollbar{display:none}
.mo{flex:0 0 100%;scroll-snap-align:start;scroll-snap-stop:always;padding:0 8px 6px}
.mo h3{display:flex;justify-content:space-between;align-items:baseline;font-size:17px;line-height:22px;padding:10px 10px 4px}
.mo h3 small{font-size:12px;font-weight:400;color:var(--sub)}
.wd,.wk{display:grid;grid-template-columns:repeat(7,1fr);position:relative}
.wd i{font-style:normal;font-size:11px;line-height:16px;font-weight:600;text-align:center;color:var(--sub)}
.wk i{font-style:normal;font-size:16px;line-height:28px;text-align:center}.wk .o{color:var(--sub)}
.wk span{display:inline-block;width:28px;height:28px;border-radius:50%}.wk .t span{background:var(--tint);color:var(--ontint);font-weight:600}
.ev{position:absolute;height:14px;font-size:10.5px;line-height:14px;font-weight:600;padding-left:5px;white-space:nowrap;overflow:hidden;border-radius:4px;background:var(--cbg)}
.ev.a{border-top-left-radius:0;border-bottom-left-radius:0}.ev.z{border-top-right-radius:0;border-bottom-right-radius:0}
@supports (color:color-mix(in srgb,red 50%,blue)){.ev{background:color-mix(in srgb,var(--c) 20%,var(--card));color:color-mix(in srgb,var(--c) var(--m),var(--mc))}}
.r{display:flex;align-items:center;gap:10px;min-height:48px;padding:7px 14px 7px 16px;position:relative}
.r+.r:before,.lead+.r:before{content:"";position:absolute;top:0;left:16px;right:0;border-top:.5px solid var(--line)}a.r:active{background:var(--press)}
.tx{flex:1}.r small{display:block;font-size:13px;line-height:18px;color:var(--sub)}
.bar{align-self:stretch;flex:none;width:4px;border-radius:2px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:8px}.name{font-weight:600}
.amt{flex:none;white-space:nowrap;font-variant-numeric:tabular-nums}
.two{display:block;font-size:13px;line-height:18px}.two .up{color:var(--up);font-weight:600}
.r .one{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ch{flex:none;width:8px;height:14px;stroke:var(--line);stroke-width:2.2;fill:none;stroke-linecap:round;stroke-linejoin:round}
.head{font-size:20px;line-height:26px;font-weight:700;padding:11px 16px 0;letter-spacing:-.01em}
.lead{padding:1px 16px 8px;font-size:12px;line-height:17px;color:var(--sub)}
.res .r{min-height:46px;padding-top:5px;padding-bottom:5px}.res small{line-height:16px;font-size:12px}
.val{flex:none;font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}.val.up{color:var(--up)}
.rule{padding:11px 16px}
.ft{padding:6px 28px 0;font-size:12px;line-height:17px;color:var(--sub)}
.q{display:flex;align-items:center;justify-content:center;min-height:44px;margin:4px 16px 0;color:var(--tint);text-align:center}
.cta{display:grid;place-items:center;min-height:44px;margin:10px 16px 0;border-radius:22px;background:var(--tint);color:var(--ontint);font-weight:600}
footer{padding:6px 16px 0;font-size:12px;line-height:17px;color:var(--sub);text-align:center}
footer a{display:inline-flex;align-items:center;min-height:44px;padding:0 12px;text-decoration:underline}
footer a.cta{display:grid;margin:0 0 6px;text-decoration:none;font-size:15px}
.list{margin-top:6px}.list .r{min-height:44px;padding-top:4px;padding-bottom:4px}
.links{display:flex;justify-content:center;gap:8px}.links a{display:inline-flex;align-items:center;min-height:44px;padding:0 8px;font-size:13px;color:var(--tint)}
@media (max-height:660px){.home{padding-top:0}h1{font-size:20px;line-height:25px}.ans{padding-top:2px;font-size:14px;line-height:19px}.seg{margin-top:4px}.card{margin-top:6px}.r{padding-top:4px;padding-bottom:4px}.res .r{min-height:44px;padding-top:3px;padding-bottom:3px}.rule{padding-top:8px;padding-bottom:8px}.mo h3{padding-top:6px;padding-bottom:0}.ft{padding-top:4px;font-size:11px;line-height:14px}footer{padding-top:0;font-size:11px;line-height:14px}footer a.cta{margin-top:6px;margin-bottom:4px}.q{margin-top:0}}
'''

CHEV = '<svg class="ch" viewBox="0 0 8 14" aria-hidden="true"><path d="M1 1l6 6-6 6"/></svg>'


def page(url, title, desc, crumbs, body):
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': n, 'name': name, 'item': u} for n, (name, u) in enumerate(crumbs, 1)]},
        ensure_ascii=False).replace('<', '\\u003c')
    return f'''<!doctype html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="KABU DROP">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(url)}"><meta property="og:image" content="{BASE}ogp.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f2f2f7" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<link rel="icon" href="../favicon.png"><link rel="apple-touch-icon" href="../apple-touch-icon.png">
<script type="application/ld+json">{ld}</script>
<style>{CSS}</style></head><body><main>
<a class="home" href="../"><img src="../icon-192.png" alt="" width="24" height="24">KABU DROP</a>
{body}
</main><script src="/kabu-drop/kd.js" defer></script></body></html>
'''


def nw(*parts):
    return ''.join(f'<span class="nw">{e(p)}</span>' for p in parts)


def broker_page(d, b, all_items):
    name, today = b['name'], d.today
    items = [i for i in all_items if name in i['brokers']]
    now = [i for i in items if i['a'] <= today]
    nxt = next((i for i in items if i['a'] > today), None)
    month = nxt['a'] if nxt and not now else today
    res = d.results(name)

    ans = f'<span class="s">今日申し込めるのは{len(now)}社。</span>'
    if nxt:
        ans += f'<span class="s">次は{md(nxt["a"])}の{e(nxt["short"])}です。</span>'
    elif not now:
        ans += '<span class="s">次の抽選は、まだ分かりません。</span>'

    check = f'申し込む前に、{name}の画面で確認してください。'
    empty = '<div class="card"><div class="r">今分かっている抽選は有りません。</div></div>'

    # 暦
    cal = (calendar_html(items, today) or empty) + '<p class="ft">' + lines(d.updated + check) + '</p>'

    # 一覧（4社までは、会社の説明も1行出す）
    rows = ''
    for i in items:
        guess = {'all': '<span class="up">上がりそう</span>', 'wait': 'まだ分かりません'}.get(i['judge'], '見送り寄り')
        link = os.path.isfile(os.path.join(KD, 'ipo', i['code'] + '.html')) and re.fullmatch(r'[0-9A-Z]{4,5}', i['code'])
        tag, href = ('a', f' href="../ipo/{i["code"]}.html"') if link else ('div', '')
        cost = i['cost'] + 'くらい' if i['cost'] else '金額は未定'
        if i['unit'] != 100:
            cost = f'{i["unit"]:,}株で{cost}'
        easy = f'<small class="one">{e(i["desc"])}</small>' if len(items) <= 4 else ''
        rows += (f'<{tag} class="r"{href}><span class="bar" style="background:{i["color"]}"></span><span class="tx">'
                 f'<span class="top"><span class="name">{e(i["name"])}</span><span class="amt">{cost}</span></span>'
                 f'<span class="two">申し込み {period(i["a"], i["z"])}・予想は{guess}</span>{easy}</span>'
                 f'{CHEV if link else ""}</{tag}>')
    lst = f'<div class="card">{rows}</div>' if rows else empty
    lst += ('<p class="ft">' + lines(('金額は100株の分です。' if items else '')
                                     + '予想は外れる事が有ります。買った株は、値下がりする事も有ります。予想は96ut.comの数字を元にしています。' + check) + '</p>')

    # 決まり
    rules = '<div class="card">' + ''.join(
        f'<div class="r rule"><span class="tx"><small>{label}</small>{sentence(b.get(key))}</span></div>'
        for label, key in (('お金がいつ要るか', 'fund'), ('抽選のしかた', 'kuji'), ('外れた時のお金', 'back'))) + '</div>'
    rules += '<p class="ft">' + lines('条件は変わる事が有ります。' + check) + '</p>'
    if str(b.get('url') or '').startswith('https://'):
        rules += f'<a class="q" href="{e(b["url"])}" target="_blank" rel="noopener">{e(name)}の公式ページ</a>'

    tabs = [('暦', '申し込める期間の暦', cal), ('一覧', 'これからの抽選', lst), ('決まり', f'{name}の抽選の決まり', rules)]

    # 結果
    if len(res) >= 3:
        up, down = sum(r[2] > 0 for r in res), sum(r[2] < 0 for r in res)
        flat = len(res) - up - down
        since = res[-1][0]
        lead = (f'{since.year}年{since.month}月から上場した{len(res)}社です。' + (f'同じ値段は{flat}社です。' if flat else '')
                + '抽選の値段と、上場した日の最初の値段の差です。')
        out = ''
        for day, n, diff, unit, c in res[:5]:
            sign = '+' if diff > 0 else '−' if diff < 0 else '±'
            out += (f'<div class="r"><span class="tx"><span class="s">{e(n)}</span><small>{day.year}年{md(day)}・{unit:,}株</small></span>'
                    f'<span class="val{" up" if diff > 0 else ""}">{sign}{abs(diff):,}円</span></div>')
        tabs.append(('結果', f'{name}が扱った株の、上場した日',
                     f'<div class="card res"><p class="head">{nw(f"上がった{up}社・", f"下がった{down}社")}</p>'
                     f'<p class="lead">{lines(lead)}</p>{out}</div><p class="ft">'
                     + lines(f'新しい順の{len(res[:5])}社です。税金と手数料は入れていません。買った株は、値下がりする事も有ります。') + '</p>'))

    body = [f'<h1>{nw(name + "の", "株の抽選（IPO）")}</h1>', f'<p class="ans">{ans}</p>', '<div class="tabs">']
    body += [f'<input type="radio" name="tab" id="t{n}"{" checked" if n == 1 else ""}>' for n in range(1, len(tabs) + 1)]
    body.append('<div class="seg">' + ''.join(f'<label for="t{n}">{t[0]}</label>' for n, t in enumerate(tabs, 1)) + '</div>')
    body += [f'<section class="pane" id="p{n}"><h2 class="vh">{e(t[1])}</h2>{t[2]}</section>' for n, t in enumerate(tabs, 1)]
    body.append('</div>')
    body.append(f'<footer><a class="cta" href="./">ほかの証券会社</a><span class="s">{nw(name + "とは関係の無い", "個人のサイトです。")}</span>'
                '<a href="../privacy.html">プライバシーポリシー</a></footer>')

    ym = f'{month.year}年{month.month}月'
    title = f'{name}のIPO抽選｜{ym}に申し込める株と日程'
    if items:
        who = '、'.join(f'{i["name"]}（{period(i["a"], i["z"])}）' for i in items[:3]) + ('など' if len(items) > 3 else '')
        desc = f'{name}で申し込める株の抽選（IPO）の日程です。{who}。金額と今の予想も分かります。'
    else:
        desc = f'{name}で申し込める株の抽選（IPO）は、今分かっている物は有りません。'
        if res:
            desc += f'{res[0][1]}など、扱った株が上場した日の値段も分かります。'
    url = f'{BASE}broker/{b["id"]}.html'
    return page(url, title, desc, [('KABU DROP', BASE), ('証券会社ごとのIPO抽選の日程', BASE + 'broker/'),
                                   (f'{name}のIPO抽選', url)], '\n'.join(body))


def index_page(d, brokers, items):
    url = BASE + 'broker/'
    rows = ''.join(f'<a class="r" href="{e(b["id"])}.html"><span class="tx">{e(b["name"])}</span>'
                   f'<span class="val">これから{sum(b["name"] in i["brokers"] for i in items)}社</span>{CHEV}</a>' for b in brokers)
    body = (f'<h1>証券会社ごとのIPO抽選の日程</h1><div class="card list">{rows}</div>'
            '<div class="links"><a href="../?koyomi">暦の画面を開く</a><a href="../privacy.html">プライバシーポリシー</a></div>')
    return page(url, '証券会社ごとのIPO抽選の日程｜KABU DROP', '証券会社ごとに、申し込める株の抽選（IPO）の日程が分かります。',
                [('KABU DROP', BASE), ('証券会社ごとのIPO抽選の日程', url)], body)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only', help='brokers.json の id を1つだけ作る')
    ap.add_argument('--out', default=os.path.join(KD, 'broker'))
    ap.add_argument('--today', type=datetime.date.fromisoformat, help='確認用の日付 YYYY-MM-DD')
    a = ap.parse_args()
    d = Data(a.today or datetime.datetime.now(JST).date())
    brokers = [b for b in d.brokers if re.fullmatch(r'[0-9a-z_-]+', b.get('id', ''))]
    # kanji.json に一度も出てこない会社は、ページを作らない
    seen = set().union(*map(names_of, d.kanji.values()))
    shown = [b for b in brokers if b['name'] in seen]
    targets = [b for b in shown if not a.only or b['id'] == a.only]
    if not targets:
        sys.exit('証券会社が見つかりません')
    os.makedirs(a.out, exist_ok=True)
    items = d.items()
    pages = {b['id'] + '.html': broker_page(d, b, items) for b in targets}
    if not a.only:
        pages['index.html'] = index_page(d, shown, items)
        for b in brokers:
            old = os.path.join(a.out, b['id'] + '.html')
            if b not in shown and os.path.isfile(old):
                os.remove(old)
    for f, text in pages.items():
        with open(os.path.join(a.out, f), 'w', encoding='utf-8') as fp:
            fp.write(text)
    print(f'{len(pages)}ページを書き出しました: {a.out}')


if __name__ == '__main__':
    main()

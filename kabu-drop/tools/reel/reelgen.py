"""カブドロ リールを毎日自動で作る（GitHub Actions の kabudrop-reels が動かす）。
数字は kdstats.py（KABU DROPの記録）だけ。Geminiは使わない（文も型から作る）。
1日3本：8時台＝過去の実例（日曜は分売の積み上げ）、12時台＝速報（前の日の結果。無ければ実例）、21時台＝予定（無ければ実例）。
作るのは明日と明後日の分。明後日の12時台は次の日に結果を見てから作る。
出力：kabu-drop/reel/auto/<日付>_<時>.mp4、kabu-drop/gen/reels/<日付>.json（Apps Script が読んでInstagramに下書きで入れる）
"""
import json
import math
import os
import sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from reelkit import *  # noqa
import kdstats

ROOT = kdstats.ROOT
OUTV = os.path.join(ROOT, 'kabu-drop', 'reel', 'auto')
OUTM = os.path.join(ROOT, 'kabu-drop', 'gen', 'reels')
USED = os.path.join(OUTM, 'used.json')
URL = 'https://inaba-tools.github.io/kabu-drop/reel/auto/'
TAGS = '#IPO #分売 #株初心者 #お金の勉強 #貯金 #コツコツ投資'
man = kdstats.man


def yen(v, sign=True):
    return kdstats.yen(v, sign)


def md(d):
    d = str(d).replace('-', '/')
    y, m, dd = d.split('/')[:3]
    return f'{int(m)}月{int(dd)}日'


# ------------------------------------------------------------ 部品
def ticket2(c, x, y, w, h, t_stamp, t, top, sub, stamp):
    c.save()
    rrect(c, x - w / 2 + 6, y - h / 2 + 10, w, h, 18); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    rrect(c, x - w / 2, y - h / 2, w, h, 18); c.set_source_rgb(*PAPER); c.fill()
    c.set_source_rgb(*GOLD_D); c.set_line_width(5); rrect(c, x - w / 2, y - h / 2, w, h, 18); c.stroke()
    c.set_dash([12, 9]); c.set_line_width(3)
    c.move_to(x + w / 2 - 70, y - h / 2 + 10); c.line_to(x + w / 2 - 70, y + h / 2 - 10); c.stroke(); c.set_dash([])
    ctext(c, top, x - w * 0.25, y - 18, 44, GOLD_D, "black", align="center", maxw=w * 0.5)
    ctext(c, sub, x - w * 0.25, y + 38, 40, INK, "black", align="center", maxw=w * 0.5)
    p = ease_out_back((t - t_stamp) / 0.25)
    if p > 0:
        sc = 1.8 - 0.8 * p
        c.save(); c.translate(x + w * 0.16, y); c.rotate(-0.25); c.scale(sc * 0.9, sc * 0.9)
        c.set_source_rgba(*RED, min(1, p))
        c.new_path()
        c.set_line_width(8); c.arc(0, 0, 62, 0, 2 * math.pi); c.stroke()
        c.new_path(); c.set_line_width(3); c.arc(0, 0, 52, 0, 2 * math.pi); c.stroke()
        ctext(c, stamp, 0, 14, 44 if len(stamp) <= 2 else 30, RED, "black", align="center")
        c.restore()
    c.restore()


# ------------------------------------------------------------ 型1：銀行と比べる（v7の銀行版を、どの実例でも使えるように）
SPLIT0, SPLIT1, IN0, IN1, STAMP, OUT0, OUT1 = 0.45, 1.0, 1.05, 1.45, 1.65, 1.9, 2.7
LX, RX = 280, 800


def compare(ev, heads, notes_lines, cta_a):
    cost, sold, gain = ev['cost'], ev['sold'], ev['gain']
    bank1 = round(cost * 0.005)
    up = gain >= 0
    top, sub, stamp = ('IPO', '抽選券', '当選') if ev['kind'] == 'IPO' else ('分売', '申込券', '買えた')

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        if up:
            bg(c, (0.10, 0.12, 0.38), (0.02, 0.03, 0.12), (0.5, 0.6, 1.0))
        else:
            bg(c, (0.22, 0.10, 0.14), (0.06, 0.02, 0.04), (0.9, 0.5, 0.5))
        return s

    def frame(base, t):
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        c.set_source_surface(base, 0, 0); c.paint()
        ctext(c, heads[0], W / 2, 130, 72, WHITE, "black", align="center", maxw=1000)
        if t > IN0 - 0.05:
            a = min(1, (t - IN0 + 0.05) / 0.25)
            c.push_group()
            ctext(c, "銀行に1年", LX, 410, 50, (0.80, 0.83, 0.90), "black", align="center")
            ctext(c, heads[1], RX, 392, 40, YEL, "black", align="center", maxw=500)
            ctext(c, heads[2], RX, 440, 40, YEL, "black", align="center", maxw=500)
            c.pop_group_to_source(); c.paint_with_alpha(a)
            c.set_source_rgba(1, 1, 1, 0.25 * a); c.set_line_width(3); c.set_dash([10, 10])
            c.move_to(W / 2, 370); c.line_to(W / 2, 1030); c.stroke(); c.set_dash([])
        if up:
            burst(c, RX, 610, t, STAMP)
        qb = ease_out_back((t - SPLIT0) / 0.35)
        if qb > 0:
            c.save(); c.translate(LX, 620); c.scale(qb, qb); c.translate(-LX, -620)
            bank(c, LX, 620, 260, dim=t > STAMP)
            c.restore()
            c.save(); c.translate(RX, 610); c.scale(qb * 0.85, qb * 0.85); c.translate(-RX, -610)
            ticket2(c, RX, 610, 380, 210, STAMP, t, top, sub, stamp)
            c.restore()
        lab = man(cost)
        if t < IN1:
            if t < SPLIT0:
                notes_bundle(c, W / 2, 290, 300 * (0.7 + 0.3 * ease_out_back(t / 0.3)), lab)
            else:
                p = ease((t - SPLIT0) / (SPLIT1 - SPLIT0))
                pin = ease((t - IN0) / (IN1 - IN0))
                for tx in (LX, RX):
                    x = W / 2 + (tx - W / 2) * p
                    y = 290 + (540 - 290) * p + 80 * pin
                    sz = (300 - 60 * p) * (1 - 0.85 * pin)
                    if sz > 8:
                        notes_bundle(c, x, y, sz, lab if pin < 0.2 else None)
        if t > OUT0:
            p = ease_out_back((t - OUT0) / 0.5)
            notes_bundle(c, LX, 915, 200 * p, None, tint=0.92)
            grow = 1 + (sold / cost - 1) * ease((t - OUT0 - 0.2) / 0.8)
            notes_bundle(c, RX, 915, 200 * p * max(0.6, grow), None, tint=1.0 if up else 0.85)
            if up:
                coins(c, RX, 860, t, OUT0 + 0.1)
            lv = count(t, OUT0, OUT1, cost, cost + bank1)
            text(c, f"1年後 {int(lv):,}円", LX, 1052, 38, WHITE, "black", align="center", outline=(0.05, 0.06, 0.15), ow=9)
            text(c, f"+{int(lv - cost):,}円", LX, 800, 64, (0.80, 0.83, 0.90), "black", align="center", outline=(0.05, 0.06, 0.15), ow=8)
            rv = count(t, OUT0, OUT1, cost, sold)
            pop = 1 + 0.2 * math.exp(-max(0, t - OUT1) * 6) if t > OUT1 else 1
            text(c, f"その日に {int(rv):,}円", RX, 1052, 38, YEL, "black", align="center", outline=(0.05, 0.06, 0.15), ow=9)
            c.save(); c.translate(RX, 800); c.scale(pop, pop)
            d = int(rv - cost)
            text(c, f"{'+' if d >= 0 else '−'}{abs(d):,}円", 0, 0, 84, RED if up else (0.75, 0.78, 0.86), "black", align="center", outline=WHITE if up else (0.05, 0.06, 0.15), ow=12)
            c.restore()
        hop = abs(math.sin(t * 6)) * 14 if (t > OUT1 and up) else 0
        kabu(c, W / 2, 700 - hop, 52, ("happy" if up else "worry") if t > OUT1 else "worry")
        rrect(c, TX0, 1082, TX1 - TX0, 120, 20); c.set_source_rgba(1, 1, 1, 0.94); c.fill()
        ctext(c, notes_lines[0], W / 2, 1130, 30, INK, "black", align="center", maxw=940)
        ctext(c, notes_lines[1], W / 2, 1176, 28, SUBC, "bold", align="center", maxw=940)
        notes(c, notes_lines[2:4], 1230)
        if t > 0.6:
            cta(c, t, 1300, cta_a, "で無料")
        return s

    return static, frame, ("music/funk/make-money.mp3", 8.7, [0.5, 1.2]), OUT1 + 0.25, 2.6


# ------------------------------------------------------------ 型2：分売の積み上げ（v7の分売版を、記録が増えても使えるように）
CH0, CH1 = 0.35, 4.2
GX0, GX1, GY0, GY1 = 150, 980, 990, 640


def stack(rows, year):
    import datetime as dt
    pts, acc = [], 0
    for r in rows:
        y, m, d = map(int, r['date'].replace('/', '-').split('-'))
        acc += r['gain']
        pts.append(((dt.date(y, m, d) - dt.date(y, 1, 1)).days / 365.0, acc, r['gain']))
    tot = acc
    ymax = max(50000, math.ceil(max(p[1] for p in pts) / 50000) * 50000)
    n = len(rows); w = sum(r['gain'] > 0 for r in rows); l = sum(r['gain'] < 0 for r in rows)
    worst = min(r['gain'] for r in rows)
    avg = tot / n
    avg_cost = sum(r['cost'] for r in rows) / n

    def gx(f): return GX0 + (GX1 - GX0) * f
    def gy(v): return GY0 + (GY1 - GY0) * v / ymax

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        bg(c, (0.30, 0.18, 0.05), (0.08, 0.04, 0.01), (1.0, 0.75, 0.3))
        return s

    def frame(base, t):
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        c.set_source_surface(base, 0, 0); c.paint()
        ctext(c, f"株の「分売」は1回 平均{yen(round(avg / 100) * 100)}くらい", W / 2, 140, 52, WHITE, "black", align="center", maxw=1000)
        ctext(c, f"でも{year}年{n}回続けたら", W / 2, 260, 80, YEL, "black", align="center", maxw=1000)
        k = int(min(n, max(0, (t - CH0) / (CH1 - CH0) * n + 0.0001)))
        cur = pts[k - 1][1] if k else 0
        done = t >= CH1
        pop = 1 + 0.2 * math.exp(-max(0, t - CH1) * 6) if done else 1
        c.save(); c.translate(W / 2, 430); c.scale(pop, pop)
        text(c, f"{'+' if cur >= 0 else '−'}{abs(cur):,}円", 0, 0, 150, RED if done else WHITE, "black", align="center", outline=WHITE if done else None, ow=12)
        c.restore()
        ctext(c, f"{year}年の分売 {k}回分（100株ずつ買えた場合）", W / 2, 510, 30, (0.95, 0.88, 0.75), "bold", align="center")
        rrect(c, TX0, 545, TX1 - TX0, 500, 26); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
        c.set_source_rgba(*LINE, 0.12); c.set_line_width(2)
        for v in range(0, ymax + 1, ymax // 2):
            c.move_to(GX0, gy(v)); c.line_to(GX1, gy(v)); c.stroke()
            ctext(c, "0円" if v == 0 else f"{v // 10000}万円", GX0 - 8, gy(v) + 9, 22, SUBC, "bold", align="right")
        for m in (1, 4, 7, 10, 12):
            ctext(c, f"{m}月", gx((m - 0.5) / 12), 1030, 24, SUBC, "bold", align="center")
        c.set_line_width(7); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgb(0.85, 0.55, 0.05)
        c.move_to(gx(0), gy(0)); prev = 0
        for f, v, g in pts[:k]:
            c.line_to(gx(f), gy(prev)); c.line_to(gx(f), gy(v)); prev = v
        c.stroke()
        for f, v, g in pts[:k]:
            c.arc(gx(f), gy(v), 9 if g > 0 else 8, 0, 2 * math.pi)
            c.set_source_rgb(*((1.0, 0.78, 0.15) if g > 0 else (0.62, 0.64, 0.70) if g == 0 else RED)); c.fill()
        if 0 < k and not done:
            f, v, g = pts[k - 1]
            ctext(c, f"{k}回目", 110, 600, 30, SUBC, "black")
            ctext(c, f"{'+' if g >= 0 else '−'}{abs(g):,}円", 230, 602, 40, GRN if g > 0 else RED if g < 0 else SUBC, "black")
        tipx = gx(pts[k - 1][0]) if k else gx(0)
        hop = abs(math.sin(t * 9)) * 10
        kabu(c, min(tipx + 10, 990), gy(cur) - 52 - hop, 36, "happy" if done else "smile")
        rrect(c, TX0, 1070, TX1 - TX0, 120, 20); c.set_source_rgba(1, 1, 1, 0.94); c.fill()
        ctext(c, f"{n}回中{w}回が得。損した回も{l}回（一番大きい損 {yen(worst)}）", W / 2, 1118, 31, INK, "black", align="center", maxw=940)
        ctext(c, f"1回に使うお金は平均 約{round(avg_cost / 10000)}万円（その日のうちに売れる）", W / 2, 1166, 29, SUBC, "bold", align="center", maxw=940)
        notes(c, ["※分売＝上場している株を、前の日より少し安く買える日。申し込んでも買えないことがあります。",
                  "KABU DROPの記録。100株買えて、その日の朝の最初の値段で売った場合。手数料・税金は除く。"], 1222)
        if t > 0.6:
            cta(c, t, 1292, "次の分売は", "で無料")
        return s

    ticks = [round(CH0 + (CH1 - CH0) * i / 8, 2) for i in range(8)]
    info = {'n': n, 'w': w, 'l': l, 'tot': tot, 'avg': avg, 'worst': worst, 'avg_cost': avg_cost}
    return static, frame, ("music/upbeat/happy-dance.mp3", 8.481, ticks), CH1 + 0.25, 4.6, info


# ------------------------------------------------------------ 型3：これからの予定（新しい型）
def plan(rows):
    rows = rows[:3]

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        bg(c, (0.04, 0.30, 0.22), (0.01, 0.08, 0.06), (0.4, 1.0, 0.7))
        return s

    def frame(base, t):
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        c.set_source_surface(base, 0, 0); c.paint()
        ctext(c, "これからの予定", W / 2, 140, 56, WHITE, "black", align="center")
        ctext(c, "株の抽選と分売", W / 2, 250, 92, YEL, "black", align="center")
        ctext(c, "100株でいくら？　KABU DROPの判断は？", W / 2, 330, 34, (0.85, 0.95, 0.90), "bold", align="center")
        rh = min(230, 700 / len(rows) - 20)
        y0 = 390 + (700 - len(rows) * (rh + 20)) / 2
        for i, r in enumerate(rows):
            tin = 0.4 + i * 0.35
            p = ease_out_back((t - tin) / 0.4)
            if p <= 0:
                continue
            y = y0 + i * (rh + 20)
            c.save(); c.translate(W / 2, y + rh / 2); c.scale(p, p); c.translate(-W / 2, -(y + rh / 2))
            rrect(c, TX0 + 4, y + 8, TX1 - TX0, rh, 26); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
            rrect(c, TX0, y, TX1 - TX0, rh, 26); c.set_source_rgba(1, 1, 1, 0.97); c.fill()
            kcol = (0.86, 0.45, 0.05) if r['kind'] == 'IPO' else (0.10, 0.45, 0.75)
            rrect(c, TX0 + 22, y + 22, 150, 56, 14); c.set_source_rgb(*kcol); c.fill()
            ctext(c, "IPO" if r['kind'] == 'IPO' else "分売", TX0 + 97, y + 62, 34, WHITE, "black", align="center")
            ctext(c, r['when'], TX0 + 192, y + 62, 32, INK, "black", maxw=TX1 - TX0 - 230)
            ctext(c, r['what'], TX0 + 30, y + rh - 26, 28, SUBC, "bold", maxw=TX1 - TX0 - 60)
            ctext(c, '100株で ' + r['money'], TX0 + 30, y + rh * 0.62, 44, INK, "black", maxw=560)
            jcol = {'good': GRN, 'bad': RED, 'none': SUBC}[r['jc']]
            ctext(c, r['judge'], TX1 - 28, y + rh * 0.62, 34, jcol, "black", align="right", maxw=360)
            c.restore()
        hop = abs(math.sin(t * 6)) * 12
        kabu(c, W / 2, 1160 - hop, 40, "smile")
        notes(c, ["※100株の金額は公開価格（決まる前は仮の値段の上限）や分売の値段から。抽選なので当たるとは限りません。",
                  "KABU DROPの判断は予想。下がることもあります。特定の銘柄を勧めるものではありません。"], 1220)
        if t > 0.6:
            cta(c, t, 1300, "締め切りと予想は", "で無料")
        return s

    ticks = [round(0.4 + i * 0.35, 2) for i in range(len(rows))]
    return static, frame, ("music/upbeat/happy-dance.mp3", 8.481, ticks), 0.4 + len(rows) * 0.35 + 0.3, 2.5


# ------------------------------------------------------------ 何を作るか
def load_used():
    try:
        return json.load(open(USED, encoding='utf-8'))
    except FileNotFoundError:
        return {}


def history(S, used, today):
    """過去の実例（使ってから30日たったものは使ってよい）"""
    lim = (today - timedelta(days=30)).strftime('%Y/%m/%d')
    out = []
    for r in S['ipo']['rows']:
        if r['pick'] and r['gain'] > 0:
            out.append({'id': 'ipo:' + r['code'], 'kind': 'IPO', 'date': r['date'], 'cost': r['cost'], 'sold': r['sold'], 'gain': r['gain'], 'sel': True})
    for r in S['bunbai']['rows']:
        if r['gain'] > 0:
            out.append({'id': 'bun:' + r['name'] + ':' + r['date'].replace('-', '/'), 'kind': '分売', 'date': r['date'], 'cost': r['cost'], 'sold': r['sold'], 'gain': r['gain']})
    out = [e for e in out if used.get(e['id'], '0') < lim]
    out.sort(key=lambda e: -e['gain'])
    return out


def caption_compare(ev, mode):
    d = md(ev['date']); b = round(ev['cost'] * 0.005)
    k = 'IPO（新しく上場する株の抽選）' if ev['kind'] == 'IPO' else '分売（上場している株を前の日より少し安く買える日）'
    head = (f"{'昨日' if mode == 'sokuho' else ''}{d}の{ev['kind']}、100株{man(ev['cost'])}がその日の最初の値段で{man(ev['sold'])}に。"
            f"{yen(ev['gain'])}{'でした' if ev['gain'] >= 0 else '、下がりました'}。")
    body = f"同じ{man(ev['cost'])}を銀行の普通預金（年0.5%、税引前）に1年置くと{yen(b)}。\n\n{k}は、申し込んで外れたら、お金はそのまま戻ります。"
    if ev['kind'] == 'IPO' and ev.get('judge_w'):
        body += f"\nKABU DROPの判断は「{ev['judge_w']}」でした。"
    tail = ("\n\n上がりそうかと日程は、KABU DROP（無料）で見られます。プロフィールのリンクからどうぞ（PRを含みます）。\n"
            "分からないことはコメントで聞いてください。返信します。\n\n"
            "※KABU DROPの記録。100株買えて、その日の最初の値段で売った場合（手数料・税金は除く）。抽選なので当たるとは限りません。"
            "下がることもあります。特定の銘柄を勧めるものではありません。\n\n" + TAGS)
    return head + '\n' + body + tail


def make(kind, ev=None, rows=None, S=None, D=None):
    ds = (D or datetime.now(kdstats.JST).date()).strftime('%Y/%m/%d')
    if kind in ('history', 'sokuho'):
        when = f"{md(ev['date'])}の{ev['kind']}"
        if kind == 'sokuho':
            heads = [f"昨日の{ev['kind']}の結果", f"{md(ev['date'])}の{ev['kind']}", "100株を買えた人は"]
        elif ev['kind'] == 'IPO':
            heads = [f"同じ{man(ev['cost'])}を", "KABU DROPで選んだ", "株の抽選に当たったら"]
        else:
            heads = [f"同じ{man(ev['cost'])}を", f"{md(ev['date'])}の分売で", "100株買えたら"]
        nl = [f"右：{when}　{ev['cost']:,}円（100株）→ 最初の値段で{ev['sold']:,}円",
              "左：普通預金 年0.5%で1年（税引前）",
              "※抽選・申し込みなので買えるとは限りません。下がることもあります。",
              "KABU DROPの記録。最初の値段で売った場合。手数料・税金は除く。"]
        st, fr, mus, mend, thumb = compare(ev, heads, nl, "上がりそうかは" if ev['kind'] == 'IPO' else "次の分売は")
        return st, fr, mus, mend, thumb, caption_compare(ev, kind)
    if kind == 'stack':
        rows = S['bunbai']['rows']
        year = rows[-1]['date'][:4]
        rows = [r for r in rows if r['date'].startswith(year)]
        st, fr, mus, mend, thumb, info = stack(rows, year)
        cap = (f"株の「分売」は、1回だと平均{yen(round(info['avg'] / 100) * 100)}くらい。\n"
               f"でも{year}年の{info['n']}回を全部続けていたら、{yen(info['tot'])}でした。\n\n"
               "分売は、すでに上場している株を、前の日より少し安く買える日のこと。朝の最初の値段で売れば、その日のうちに終わります。\n"
               f"{info['n']}回中{info['w']}回が得、損した回も{info['l']}回（一番大きい損は {yen(info['worst'])}）。1回に使うお金は平均 約{round(info['avg_cost'] / 10000)}万円。\n\n"
               "次の分売の日程は、KABU DROP（無料）で見られます。プロフィールのリンクからどうぞ（PRを含みます）。\n"
               "分からないことはコメントで聞いてください。返信します。\n\n"
               "※KABU DROPの記録。100株ずつ買えて、その日の朝の最初の値段で売った場合（手数料・税金は除く）。申し込んでも買えないことがあります。"
               "これからも同じとは限りません。\n\n" + TAGS)
        return st, fr, mus, mend, thumb, cap
    if kind == 'plan':
        rs = []
        for e in rows:
            if e['kind'] == 'IPO':
                jc = {'all': 'good', 'skip': 'bad'}.get(e['judge'], 'none')
                end = e['apply'].split('〜')[1]
                rs.append({'kind': 'IPO', 'when': (f"申し込み{md(end)}まで・上場{md(e['list'])}" if end >= ds else f"上場{md(e['list'])}（申し込みは終わり）"),
                           'what': (e['what'] + 'の会社') if e['what'] else '新しく上場する会社',
                           'money': f"{'最大' if not e['fixed'] else ''}{man(e['cost'])}", 'judge': e['judge_w'].split('（')[0], 'jc': jc})
            else:
                rs.append({'kind': '分売', 'when': f"{md(e['date'])}の分売", 'what': f"{e['mkt']}の会社・前の日より約{e['disc']}%安い",
                           'money': man(e['cost']), 'judge': '朝の値段で売れる', 'jc': 'none'})
        st, fr, mus, mend, thumb = plan(rs)
        lines = [f"・{r['kind']} {r['when']}：100株で{r['money']}（{r['judge']}）" for r in rs]
        cap = ("これからの株の抽選と分売の予定をまとめたよ。\n" + '\n'.join(lines) +
               "\n\nIPOの抽選は、外れたら申し込んだお金はそのまま戻ります。KABU DROPの判断は予想なので、下がることもあります。\n\n"
               "締め切りと予想は、KABU DROP（無料）で毎日まとめています。プロフィールのリンクからどうぞ（PRを含みます）。\n"
               "分からないことはコメントで聞いてください。返信します。\n\n"
               "※100株の金額は公開価格（決まる前は仮の値段の上限）や分売の値段。特定の銘柄を勧めるものではありません。\n\n" + TAGS)
        return st, fr, mus, mend, thumb, cap


def plan_day(D, today, S, E, used, man_old, allow_sokuho):
    """日付Dの4本（8・12・17・21時台）を決める。man_old：その日にもう作った分"""
    have = {m['hour'] for m in man_old}
    out = []
    hist = [e for e in history(S, used, today) if e['id'] not in {m.get('ev') for m in man_old}]
    ipo_h = [e for e in hist if e['kind'] == 'IPO']; bun_h = [e for e in hist if e['kind'] == '分売']
    take = lambda L: L.pop(0) if L else None
    if 8 not in have:
        if D.weekday() == 6:
            out.append({'hour': 8, 'kind': 'stack'})
        else:
            e = take(ipo_h if D.day % 2 else bun_h) or take(bun_h) or take(ipo_h)
            if e:
                out.append({'hour': 8, 'kind': 'history', 'ev': e})
    if 12 not in have and allow_sokuho:
        y = (D - timedelta(days=1)).strftime('%Y/%m/%d')
        so = [e for e in E['done'] if e['date'] == y and e['id'] not in used]
        if so:
            out.append({'hour': 12, 'kind': 'sokuho', 'ev': sorted(so, key=lambda e: -abs(e['gain']))[0]})
        else:
            e = take(bun_h) or take(ipo_h)
            if e:
                out.append({'hour': 12, 'kind': 'history', 'ev': e})
    if 17 not in have:
        # 17時台もリール（2026-12-22：フォロワー0の今はカルーセルが見られないので、17時台のカルーセルをリールに変えた）
        e = take(bun_h if D.day % 2 else ipo_h) or take(bun_h) or take(ipo_h)
        if e:
            out.append({'hour': 17, 'kind': 'history', 'ev': e})
    if 21 not in have:
        ds = D.strftime('%Y/%m/%d')
        up = [e for e in E['plan'] if (e.get('list') or e.get('date')) >= ds or (e['kind'] == 'IPO' and e['apply'].split('〜')[1] >= ds)]
        up.sort(key=lambda e: (0 if (e['kind'] != 'IPO' or e['apply'].split('〜')[1] >= ds) else 1, e.get('list') or e.get('date')))
        key = 'plan:' + ','.join(sorted(e['id'] for e in up))
        if len(up) >= 2 and used.get(key, '0') < (D - timedelta(days=3)).strftime('%Y/%m/%d'):
            out.append({'hour': 21, 'kind': 'plan', 'rows': up, 'key': key})
        else:
            e = take(ipo_h) or take(bun_h)
            if e:
                out.append({'hour': 21, 'kind': 'history', 'ev': e})
    return out


def main():
    import reelkit
    reelkit.FPS = 30   # リポジトリが大きくなりすぎないように（30fpsでも動きは十分なめらか）
    from reelkit import render
    now = datetime.now(kdstats.JST)
    today = now.date()
    S = kdstats.stats()
    E = kdstats.events(today=today, back=4, ahead=10)
    used = load_used()
    os.makedirs(OUTV, exist_ok=True); os.makedirs(OUTM, exist_ok=True)
    made = []
    for k in (1, 2):
        D = today + timedelta(days=k)
        mp = os.path.join(OUTM, D.strftime('%Y%m%d') + '.json')
        old = json.load(open(mp, encoding='utf-8')) if os.path.exists(mp) else []
        todo = plan_day(D, today, S, E, used, old, allow_sokuho=(k == 1))
        for job in todo:
            name = f"{D.strftime('%Y%m%d')}_{job['hour']:02d}"
            st, fr, mus, mend, thumb, cap = make(job['kind'], ev=job.get('ev'), rows=job.get('rows'), S=S, D=D)
            if '--snap' in sys.argv:
                render(name, st, fr, mus, mend, [0.0, 1.0, thumb, 7.5], out=os.path.join(ROOT, 'tmp_snaps'))
                continue
            render(name, st, fr, mus, mend, None, out=OUTV)
            evid = (job.get('ev') or {}).get('id') or job.get('key')
            old.append({'hour': job['hour'], 'kind': job['kind'], 'key': name, 'url': URL + name + '.mp4',
                        'thumb_ms': int(thumb * 1000), 'caption': cap, 'ev': evid})
            used[evid] = D.strftime('%Y/%m/%d')
            made.append(name)
        if '--snap' not in sys.argv:
            old.sort(key=lambda m: m['hour'])
            json.dump(old, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if '--snap' not in sys.argv:
        json.dump(used, open(USED, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('作った：', made)


if __name__ == '__main__':
    main()

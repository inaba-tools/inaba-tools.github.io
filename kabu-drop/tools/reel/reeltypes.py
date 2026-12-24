"""カブドロ リールの新しい型（2026-12-24）。同じ見た目の連投をやめるために、背景・動き・音を型ごとに変える。
どの型も：最初のコマから結果の金額を出す／8秒の最後まで動かす／文字は y=250〜1520（Instagramの上下のボタンと一覧の切り抜きに隠れない所）。
音は辞書で返す：{'mus': 曲, 'st': 開始秒, 'sfx': [(ファイル, 秒, 音量)]}（すべてCC0：alvana-audio）
"""
import math
from reelkit import *  # noqa
from reelkit import cairo

SX0, SX1 = 60, 960          # 右はしは Instagram のボタンがあるので空ける
MX = (SX0 + SX1) / 2
COIN = 'sfx/money/handle-coins-2.wav'
REG = 'sfx/money/cash-register.wav'
STAMP_S = 'sfx/impact/classic-stamp.wav'
THUD = 'sfx/impact/classic-thud.wav'
DOWN = 'sfx/game/high-down.wav'
UP = 'sfx/game/high-up.wav'
BLUE = (0.12, 0.33, 0.72)


def yen(v):
    return f"{'+' if v >= 0 else '−'}{abs(int(v)):,}円"


def surf(base):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    c.set_source_surface(base, 0, 0); c.paint()
    return s, c


def pop(t, t0, d=0.35):
    return max(0.0, ease_out_back((t - t0) / d)) if t > t0 else 0.0


def scaled(c, x, y, k):
    k = max(0.001, k)      # 0だと描く処理が止まる
    c.translate(x, y); c.scale(k, k); c.translate(-x, -y)


def band(c, t, a, b="で無料", y=1345):
    """黄色の案内（右はしを空けた幅）"""
    k = 1 + 0.03 * math.exp(-(t % 1.6) * 6)
    c.save(); scaled(c, MX, y + 60, k)
    rrect(c, SX0 + 4, y + 8, SX1 - SX0, 120, 26); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    rrect(c, SX0, y, SX1 - SX0, 120, 26); c.set_source_rgb(*YEL); c.fill()
    font(c, 34, "bold"); wa, wb = tw(c, a), tw(c, b)
    font(c, 50, "black"); wk = tw(c, "KABU DROP")
    cx = (SX0 + 130 + SX1) / 2; x = cx - (wa + wk + wb + 24) / 2
    text(c, a, x, y + 54, 34, INK, "bold"); text(c, "KABU DROP", x + wa + 12, y + 58, 50, INK, "black")
    text(c, b, x + wa + wk + 24, y + 54, 34, INK, "bold")
    ctext(c, "▶ プロフィールのリンクから", cx, y + 98, 27, INK, "bold", align="center")
    c.restore()
    kabu(c, SX0 + 68, y + 66 - abs(math.sin(t * 5)) * 12, 42, "happy")


def small(c, lines, col, y=1494):
    for i, ln in enumerate(lines):
        ctext(c, ln, MX, y + i * 30, 23, col, "bold", align="center", maxw=SX1 - SX0)


def white(c, x, y, w, h, a=0.97, r=26):
    rrect(c, x + 4, y + 8, w, h, r); c.set_source_rgba(0, 0, 0, 0.16); c.fill()
    rrect(c, x, y, w, h, r); c.set_source_rgba(1, 1, 1, a); c.fill()


# ------------------------------------------------------------ 結果から見せる実例（明るい地・上から下へ進む3段）
PAL = [((1.00, 0.95, 0.80), (1.00, 0.80, 0.45)), ((0.86, 0.97, 0.90), (0.50, 0.84, 0.70)), ((1.00, 0.90, 0.90), (0.98, 0.66, 0.62))]


def flash(title, ev, steps, cta_a, pal=0, foot=()):
    top, bot = PAL[pal % 3]
    T = [1.0, 2.7, 4.4]

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
        c.set_source(g); c.paint(); return s

    def frame(base, t):
        s, c = surf(base)
        c.save(); c.translate(MX, 500); c.rotate(t * 0.12)
        for _ in range(12):
            c.rotate(2 * math.pi / 12); c.move_to(0, 0); c.line_to(-150, -1700); c.line_to(150, -1700); c.close_path()
            c.set_source_rgba(1, 1, 1, 0.28); c.fill()
        c.restore()
        coins(c, MX, 620, t, 0.05); coins(c, MX, 620, t, 6.1)
        ctext(c, title, MX, 325, 56, INK, "black", align="center", maxw=SX1 - SX0)
        k = 1 - 0.10 * math.exp(-t * 9) + (0.06 * math.exp(-(t - 6.1) * 6) if t > 6.1 else 0) + 0.012 * math.sin(t * 5)
        c.save(); scaled(c, MX, 470, k)
        text(c, yen(ev['gain']), MX, 520, 168 if len(yen(ev['gain'])) < 9 else 150, RED, "black", align="center", outline=WHITE, ow=20)
        c.restore()
        # 縦の線とカブオ
        y0, gap = 640, 232
        prog = sum(ease((t - a) / 0.9) for a in T[1:])
        c.set_source_rgba(*INK, 0.18); c.set_line_width(12); c.move_to(130, y0 + 90); c.line_to(130, y0 + 90 + 2 * gap); c.stroke()
        c.set_source_rgb(*RED); c.move_to(130, y0 + 90); c.line_to(130, y0 + 91 + prog * gap); c.stroke()
        for i, (a, b, big) in enumerate(steps):
            p = pop(t, T[i])
            y = y0 + i * gap
            if p <= 0:
                white(c, 210, y, SX1 - 210, 196, .45)
                ctext(c, "？", 585, y + 136 + math.sin(t * 6 + i) * 8, 110, (.55, .50, .42), "black", align="center")
                continue
            c.save(); scaled(c, MX, y + 95, p)
            white(c, 210, y, SX1 - 210, 196)
            ctext(c, a, 245, y + 58, 36, SUBC, "black", maxw=670)
            ctext(c, b, 245, y + 146, 72 if big else 50, RED if big == 2 else INK, "black", maxw=670)
            c.restore()
        kabu(c, 130, y0 + 84 + prog * gap - abs(math.sin(t * 7)) * 10, 50, "happy" if t > T[2] else "smile")
        band(c, t, cta_a)
        small(c, foot, (0.30, 0.25, 0.18))
        return s
    return static, frame, [(COIN, 0.05, 1.3), (UP, T[0], .35), (UP, T[1], .35), (REG, T[2], .9), (COIN, 6.1, 1.2)], 5.4


# ------------------------------------------------------------ 下がった話（暗い地・線が落ちる）
def drop(title, ev, mid, stamp, cta_a, foot=()):
    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, 0.17, 0.18, 0.22); g.add_color_stop_rgb(1, 0.05, 0.05, 0.07)
        c.set_source(g); c.paint(); return s
    G0, G1, T0, T1 = 130, 890, 1.0, 4.2
    import random
    rnd = random.Random(ev['cost'])
    rain = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(500, 900)) for _ in range(70)]

    def py(f):     # 途中の値動きは記録に無いので描かない。買った値段と最初の値段の差だけを見せる
        return 830 + 170 * f

    def frame(base, t):
        s, c = surf(base)
        c.set_source_rgba(0.6, 0.75, 1, 0.16); c.set_line_width(4)
        for x, y, v in rain:
            yy = (y + v * t) % (H + 80) - 40; c.move_to(x, yy); c.line_to(x - 9, yy + 48)
        c.stroke()
        ctext(c, title, MX, 325, 60, WHITE, "black", align="center", maxw=SX1 - SX0)
        sh = math.sin(t * 70) * 16 * math.exp(-t * 6) + (math.sin(t * 70) * 14 * math.exp(-(t - T1) * 6) if t > T1 else 0)
        text(c, yen(ev['gain']), MX + sh, 510, 160 if len(yen(ev['gain'])) < 9 else 145, (0.45, 0.72, 1.0), "black", align="center", outline=(0.04, 0.06, 0.14), ow=16)
        white(c, SX0, 580, SX1 - SX0, 500)
        c.set_dash([14, 10]); c.set_source_rgba(*INK, .35); c.set_line_width(4); c.move_to(G0, 830); c.line_to(G1, 830); c.stroke(); c.set_dash([])
        ctext(c, f"買った値段 {ev['cost']:,}円", G0, 652, 42, INK, "black", maxw=760)
        p = min(1, max(0, (t - T0) / (T1 - T0)))
        n = max(1, int(p * 120))
        c.set_source_rgb(*BLUE); c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(G0, py(0))
        for i in range(1, n + 1):
            f = p * i / n; c.line_to(G0 + (G1 - G0) * f, py(f))
        c.stroke()
        kx, ky = G0 + (G1 - G0) * p, py(p)
        kabu(c, min(kx, 880), ky - 62 + math.sin(t * 9) * 5, 44, "worry")
        if t > T1:
            k = pop(t, T1)
            c.save(); scaled(c, 360, 1010, k)
            ctext(c, f"最初の値段 {ev['sold']:,}円", G0, 1030, 44, BLUE, "black", maxw=600); c.restore()
        if True:
            k = 1 + .08 * math.exp(-(t - 5) * 7) if t > 5 else 1
            c.save(); scaled(c, MX, 1200, k)
            white(c, SX0, 1112, SX1 - SX0, 190)
            ctext(c, mid[0], MX, 1182, 40, SUBC, "black", align="center", maxw=840)
            ctext(c, mid[1] if t > 5 else '？？？', MX, 1262, 56, RED, "black", align="center", maxw=840); c.restore()
        if stamp and t > 5.9:
            k = pop(t, 5.9, .25); c.save(); c.translate(800, 690); c.rotate(-.2); q = 1.9 - .9 * k; c.scale(q, q)
            rrect(c, -125, -52, 250, 104, 16); c.set_source_rgba(1, 1, 1, .9); c.fill_preserve(); c.set_source_rgb(*RED); c.set_line_width(8); c.stroke()
            ctext(c, stamp, 0, 20, 54, RED, "black", align="center", maxw=230); c.restore()
        band(c, t, cta_a)
        small(c, foot, (0.78, 0.80, 0.86))
        return s
    return static, frame, [(THUD, 0.0, 1.0), (DOWN, T0, .5), (THUD, T1, 1.2), (STAMP_S, 5.0, .8)] + ([(STAMP_S, 5.9, 1.0)] if stamp else []), 6.6


# ------------------------------------------------------------ 選んだ会社・選ばなかった会社（1社ずつ札が積もる）
def picks(rows, period, foot=()):
    A = [r for r in rows if r['pick']]; B = [r for r in rows if not r['pick']]
    seq = []
    for i, r in enumerate(A): seq.append((1.1 + i * 4.6 / max(1, len(A)), 0, i, r))
    for i, r in enumerate(B): seq.append((1.25 + i * 4.6 / max(1, len(B)), 1, i, r))
    ncol = [max(1, math.ceil(len(A) / 9)), max(1, math.ceil(len(B) / 9))]
    colx = [(SX0, 435), (525, 435)]

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        c.set_source_rgb(1.0, 0.97, 0.90); c.paint()
        c.rectangle(0, 0, W / 2 - 30, H); c.set_source_rgb(1.0, 0.80, 0.76); c.fill()
        c.rectangle(W / 2 - 30, 0, W, H); c.set_source_rgb(0.76, 0.85, 1.0); c.fill()
        return s

    def frame(base, t):
        s, c = surf(base)
        c.set_source_rgba(1, 1, 1, .35); c.set_line_width(40)
        for i in range(-4, 14):
            x = i * 160 + (t * 60) % 160; c.move_to(x, 0); c.line_to(x - 700, H)
        c.stroke()
        white(c, SX0, 262, SX1 - SX0, 118)
        ctext(c, f"{period}に上場した{len(rows)}社", MX, 340, 50, INK, "black", align="center", maxw=860)
        for j, (L, nm, col) in enumerate(((A, "選んだ", RED), (B, "選ばなかった", BLUE))):
            x, w = colx[j]; cx = x + w / 2
            tot = sum(r['gain'] for r in L)
            v = tot if t < .9 else sum(r['gain'] for ts, jj, i, r in seq if jj == j and ts <= t)
            fin = t > 6.0
            ctext(c, f"{nm}{len(L)}社", cx, 450, 44, INK, "black", align="center", maxw=w)
            k = 1 + (-.12 * math.exp(-(t - 6) * 6) if fin else -.10 * math.exp(-t * 9))
            c.save(); scaled(c, cx, 520, k)
            ctext(c, yen(v), cx, 548, 82, RED if v >= 0 else BLUE, "black", align="center", maxw=w - 10, outline=WHITE, ow=14); c.restore()
        for ts, j, i, r in seq:
            p = min(1, (t - ts) / .3)
            if p <= 0: continue
            x, w = colx[j]; nc = ncol[j]; cw = w / nc
            yy = 1230 - (i // nc) * 72
            y = yy - (1 - ease(p)) * 500; xx = x + (i % nc) * cw
            col = RED if r['gain'] > 0 else BLUE if r['gain'] < 0 else SUBC
            rrect(c, xx + 4, y, cw - 8, 64, 14); c.set_source_rgb(*col); c.fill()
            ctext(c, yen(r['gain']), xx + cw / 2, y + 45, 36, WHITE, "black", align="center", maxw=cw - 24)
        band(c, t, "今の予想は")
        small(c, foot, (0.28, 0.28, 0.34))
        return s
    return static, frame, [(THUD, 0.0, .8)] + [(COIN, ts, .5) for ts, j, i, r in seq if j == 0] + [(REG, 6.0, 1.0)], 6.8


# ------------------------------------------------------------ 抽選の現実（10枚の抽選券が次々外れる。減ったお金は0円）
def kuji(foot=()):
    N = 10; T0, DT = 0.9, 0.42

    def static():
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
        g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, .98, .55, .16); g.add_color_stop_rgb(1, .88, .30, .10)
        c.set_source(g); c.paint(); return s

    def frame(base, t):
        s, c = surf(base)
        c.set_source_rgba(1, 1, 1, .10)
        for i in range(9):
            for j in range(15):
                c.arc(i * 140 + (t * 40) % 140 - 60, j * 140 + (t * 40) % 140 - 60, 34, 0, 2 * math.pi); c.fill()
        ctext(c, "株の抽選に10社以上で申し込む人の現実", MX, 320, 46, WHITE, "black", align="center", maxw=SX1 - SX0)
        ctext(c, "外れる方が、ずっと多い", MX, 418, 76, YEL, "black", align="center", maxw=SX1 - SX0, outline=(.45, .12, .02), ow=12)
        for i in range(N):
            cx = SX0 + 90 + (i % 5) * 180; cy = 560 + (i // 5) * 190
            ti = T0 + i * DT; p = min(1, max(0, (t - ti) / .28))
            c.save(); c.translate(cx, cy + math.sin(t * 4 + i) * 6); c.rotate(math.sin(t * 3 + i) * .03)
            c.scale(max(.06, abs(math.cos(p * math.pi))), 1)
            rrect(c, -80, -82, 160, 164, 18)
            c.set_source_rgb(*((.80, .81, .85) if p > .5 else PAPER)); c.fill_preserve(); c.set_source_rgb(*GOLD_D); c.set_line_width(5); c.stroke()
            if p > .5:
                ctext(c, "外れ", 0, 20, 56, (.33, .35, .42), "black", align="center")
            else:
                ctext(c, "IPO", 0, -8, 46, GOLD_D, "black", align="center"); ctext(c, "抽選券", 0, 42, 36, INK, "black", align="center")
            c.restore()
        k = sum(t > T0 + i * DT + .14 for i in range(N))
        white(c, SX0, 865, SX1 - SX0, 270)
        ctext(c, f"{k}回外れて、減ったお金", MX, 940, 48, INK, "black", align="center")
        q = 1 + .08 * math.exp(-((t - T0) % DT) * 12) if T0 < t < T0 + N * DT else 1 + (.25 * math.exp(-(t - 5.3) * 6) if t > 5.3 else 0)
        c.save(); scaled(c, MX, 1050, q); text(c, "0円", MX, 1104, 170, RED, "black", align="center"); c.restore()
        if t > 5.3:
            p = pop(t, 5.3); c.save(); scaled(c, MX, 1240, p); white(c, SX0, 1165, SX1 - SX0, 140)
            ctext(c, "外れたら、申し込んだお金はそのまま戻る", MX, 1252, 46, INK, "black", align="center", maxw=850); c.restore()
        band(c, t, "今の抽選は")
        small(c, foot, (1, .95, .88))
        return s
    return static, frame, [(STAMP_S, T0 + i * DT + .1, .55) for i in range(N)] + [(REG, 5.3, 1.0)], 6.2


# ============================================================ 2026-12-24 追加の6つ
def grad(a, b):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *a); g.add_color_stop_rgb(1, *b)
    c.set_source(g); c.paint()
    return s


# ------------------------------------------------------------ クイズ（上がった？下がった？ 3・2・1で答え）
def quiz(ev, foot=()):
    ANS = 4.6
    up = ev['gain'] > 0

    def frame(base, t):
        s, c = surf(base)
        c.save(); c.translate(MX, 760); c.rotate(t * .25)
        for k in range(16):
            c.rotate(math.pi / 8); c.move_to(0, 0); c.line_to(-90, -1500); c.line_to(90, -1500); c.close_path()
            c.set_source_rgba(1, 1, 1, .07); c.fill()
        c.restore()
        ctext(c, "クイズ　この株、どうなった？", MX, 325, 62, YEL, "black", align="center", maxw=SX1 - SX0)
        white(c, SX0, 370, SX1 - SX0, 210)
        ctext(c, f"{ev['label']}で買えた100株", MX, 440, 40, SUBC, "black", align="center", maxw=840)
        ctext(c, f"{ev['cost']:,}円", MX, 545, 96, INK, "black", align="center")
        for j, (lab, col, yes) in enumerate((("上がった", RED, up), ("下がった", BLUE, not up))):
            cx = 280 + j * 460; done = t > ANS
            k = 1 + .035 * math.sin(t * 7 + j * math.pi) if not done else (1.08 if yes else .9)
            c.save(); scaled(c, cx, 750, k)
            c.push_group(); white(c, cx - 200, 620, 400, 260)
            rrect(c, cx - 188, 632, 376, 236, 20); c.set_source_rgb(*col); c.fill()
            ctext(c, "▲" if j == 0 else "▼", cx, 735, 90, WHITE, "black", align="center")
            ctext(c, lab, cx, 835, 66, WHITE, "black", align="center")
            c.pop_group_to_source(); c.paint_with_alpha(1 if not done or yes else .3); c.restore()
        if t < ANS:
            n = max(1, 3 - int(max(0, t - 1.6)))
            p = (t - 1.6) % 1 if t > 1.6 else 0
            c.set_line_width(22); c.set_source_rgba(1, 1, 1, .25); c.new_path(); c.arc(MX, 1090, 130, 0, 2 * math.pi); c.stroke()
            c.set_source_rgb(*YEL); c.arc(MX, 1090, 130, -math.pi / 2, -math.pi / 2 + 2 * math.pi * (1 - p)); c.stroke()
            ctext(c, str(n) if t > 1.6 else "？", MX, 1140, 140, WHITE, "black", align="center")
        else:
            k = pop(t, ANS, .3); c.save(); scaled(c, MX, 1100, k)
            white(c, SX0, 945, SX1 - SX0, 340)
            text(c, yen(ev['gain']), MX, 1100, 140, RED if up else BLUE, "black", align="center")
            ctext(c, f"最初の値段 {ev['sold']:,}円", MX, 1175, 46, INK, "black", align="center")
            ctext(c, "当たった？ コメントで教えて", MX, 1250, 42, SUBC, "black", align="center"); c.restore()
            if up: coins(c, MX, 1000, t, ANS)
        band(c, t, "次の予想は"); small(c, foot, (.88, .85, 1))
        return s
    return (lambda: grad((.36, .16, .62), (.14, .05, .30))), frame, [('sfx/game/two-tone-1.wav', a, .6) for a in (0, 1.6, 2.6, 3.6)] + [(REG if up else DOWN, ANS, 1.0 if up else .7)], 1.0


# ------------------------------------------------------------ 会話（カブコが聞いて、カブオが答える）
def talk(title, lines, foot=()):
    """lines: [(だれ 'k'=カブコ／'o'=カブオ, [行…])] 4つ"""
    n = len(lines); T = [0.0] + [1.5 + i * 1.75 for i in range(n - 1)]

    def frame(base, t):
        s, c = surf(base)
        c.set_source_rgba(1, 1, 1, .35)
        for i in range(7):
            x = (i * 210 + t * 26) % (W + 300) - 150; y = 200 + (i * 397) % 1500
            for dx, r in ((-50, 34), (0, 52), (52, 36)):
                c.arc(x + dx, y, r, 0, 2 * math.pi); c.fill()
        white(c, SX0, 258, SX1 - SX0, 108, .97, 54)
        ctext(c, title, MX, 332, 50, INK, "black", align="center", maxw=840)
        y = 400
        for i, (who, ls) in enumerate(lines):
            h = 64 + 62 * len(ls); p = pop(t, T[i] - (.4 if i == 0 else 0), .3)
            o = who == 'o'; fx = 875 if o else 145
            if p > 0:
                f = "talk" if t < T[i] + 1.2 and int(t * 8) % 2 else ("happy" if o else "wow" if i == 0 else "smile")
                kabu(c, fx, y + h / 2 + 22 + math.sin(t * 6 + i) * 5, 56, f, drop=o)
                bx, bw = (SX0, 720) if o else (240, 720)
                c.save(); scaled(c, fx, y + h / 2, p)
                rrect(c, bx, y, bw, h, 34); c.set_source_rgb(*((1.0, .93, .66) if o else (1, 1, 1))); c.fill()
                tx = bx + bw - 6 if o else bx + 6; d = 1 if o else -1
                c.move_to(tx, y + h / 2 - 20); c.line_to(tx + d * 34, y + h / 2 + 6); c.line_to(tx, y + h / 2 + 26); c.close_path(); c.fill()
                for k, ln in enumerate(ls):
                    big = ln.startswith('*'); ctext(c, ln.lstrip('*'), bx + bw / 2, y + 74 + k * 62, 52 if big else 44, RED if big else INK, "black", align="center", maxw=bw - 50)
                c.restore()
            elif t > T[i] - .7:
                for q in range(3):
                    c.arc(fx + (-1 if o else 1) * (120 + q * 34), y + h / 2 + math.sin(t * 12 + q) * 8, 11, 0, 2 * math.pi); c.set_source_rgba(*INK, .5); c.fill()
            y += h + 24
        band(c, t, "くわしくは"); small(c, foot, (.16, .25, .36))
        return s
    return (lambda: grad((.60, .84, .98), (.36, .66, .93))), frame, [('sfx/game/pep-sound-1.wav' if w == 'k' else 'sfx/game/pep-sound-2.wav', T[i], .5) for i, (w, _) in enumerate(lines)], 6.6


# ------------------------------------------------------------ 〇×（3問）
def maru(qs, foot=()):
    """qs: [(問い1行目, 2行目, True/False, 答えの一言)] 3問"""
    D = 2.55

    def frame(base, t):
        s, c = surf(base)
        i = min(2, int(t / D)); u = t - i * D; q = qs[i]; show = u > 1.45
        c.set_source_rgba(1, 1, 1, .12); c.set_line_width(26)
        for k in range(6):
            c.arc(MX, 800, (k * 200 + t * 110) % 1200, 0, 2 * math.pi); c.stroke()
        ctext(c, "株の抽選 〇×クイズ", MX, 325, 66, WHITE, "black", align="center", maxw=SX1 - SX0)
        for k in range(3):
            c.arc(MX - 70 + k * 70, 380, 15, 0, 2 * math.pi); c.set_source_rgba(1, .92, .3, 1 if k <= i else .3); c.fill()
        dx = (1 - ease(u / .25)) * 1100 if i else 0
        c.save(); c.translate(dx, 0); white(c, SX0, 425, SX1 - SX0, 270)
        ctext(c, f"第{i + 1}問", MX, 482, 36, SUBC, "black", align="center")
        ctext(c, q[0], MX, 565, 56, INK, "black", align="center", maxw=850); ctext(c, q[1], MX, 648, 56, INK, "black", align="center", maxw=850); c.restore()
        for j, yes in enumerate((True, False)):
            cx = 285 + j * 450; hit = q[2] == yes
            k = 1 + .05 * math.sin(t * 8 + j * 3) if not show else (1 + .12 * math.exp(-(u - 1.45) * 6) if hit else .85)
            c.save(); scaled(c, cx, 900, k); c.push_group(); white(c, cx - 180, 730, 360, 340)
            c.set_line_width(44); c.set_line_cap(cairo.LINE_CAP_ROUND)
            if yes:
                c.new_path(); c.arc(cx, 900, 104, 0, 2 * math.pi); c.set_source_rgb(*RED); c.stroke()
            else:
                c.new_path(); c.set_source_rgb(*BLUE); c.move_to(cx - 88, 812); c.line_to(cx + 88, 988); c.move_to(cx + 88, 812); c.line_to(cx - 88, 988); c.stroke()
            c.pop_group_to_source(); c.paint_with_alpha(.25 if show and not hit else 1); c.restore()
        white(c, SX0, 1110, SX1 - SX0, 190)
        if show:
            c.save(); scaled(c, MX, 1205, pop(u, 1.45, .25)); ctext(c, q[3], MX, 1228, 60, RED, "black", align="center", maxw=850); c.restore()
        else:
            c.save(); rrect(c, SX0 + 40, 1180, (SX1 - SX0 - 80), 50, 25); c.set_source_rgba(*INK, .12); c.fill()
            rrect(c, SX0 + 40, 1180, max(50, (SX1 - SX0 - 80) * (1 - u / 1.45)), 50, 25); c.set_source_rgb(.96, .62, .10); c.fill(); c.restore()
        band(c, t, "今の抽選は"); small(c, foot, (.90, 1, .95))
        return s
    return (lambda: grad((.05, .62, .50), (.02, .36, .36))), frame, [x for i in range(3) for x in (('sfx/game/two-tone-1.wav', i * D, .5), (UP, i * D + 1.45, .5))], 0.7


# ------------------------------------------------------------ 順位（5位から1位へ。1位は最後）
def rank(title, sub, items, cta_a, foot=()):
    """items: 1位から5位 [(左の文字, 右の大きい文字)]"""
    T = [5.6, 4.4, 3.2, 2.0, 0.8]

    def frame(base, t):
        s, c = surf(base)
        for k in range(40):
            x = (k * 173) % W; y = (k * 311 + t * (60 + k % 5 * 25)) % H
            c.save(); c.translate(x, y); c.rotate(t * 2 + k); c.rectangle(-9, -5, 18, 10)
            c.set_source_rgba(*((1, .82, .25) if k % 2 else (1, 1, 1)), .45); c.fill(); c.restore()
        ctext(c, title, MX, 325, 64, WHITE, "black", align="center", maxw=SX1 - SX0)
        ctext(c, sub, MX, 385, 36, YEL, "black", align="center", maxw=SX1 - SX0)
        if t > T[0]: coins(c, MX, 640, t, T[0])
        for i, (a, b) in enumerate(items):
            h = 210 if i == 0 else 148; y = 420 if i == 0 else 650 + (i - 1) * 164
            on = t > T[i]; k = pop(t, T[i], .35) if on else 1
            c.save(); scaled(c, MX, y + h / 2, k if on else 1)
            white(c, SX0, y, SX1 - SX0, h, .98 if on else .22)
            col = [(.95, .70, .08), (.62, .66, .72), (.78, .48, .24)][i] if i < 3 else (.40, .30, .34)
            r = 66 if i == 0 else 48
            c.new_path(); c.arc(SX0 + 100, y + h / 2, r, 0, 2 * math.pi); c.set_source_rgb(*col); c.fill()
            ctext(c, f"{i + 1}", SX0 + 100, y + h / 2 + r * .42, r * 1.2, WHITE, "black", align="center")
            if on:
                ctext(c, a, SX0 + 190, y + (68 if i == 0 else 52), 38 if i == 0 else 32, SUBC, "black", maxw=680)
                ctext(c, b, SX0 + 190, y + (172 if i == 0 else 120), 104 if i == 0 else 66, RED, "black", maxw=680)
            else:
                ctext(c, "？", MX + 60, y + h / 2 + 34 + math.sin(t * 6 + i) * 5, 100, WHITE, "black", align="center")
            c.restore()
        band(c, t, cta_a); small(c, foot, (1, .88, .92))
        return s
    return (lambda: grad((.80, .10, .32), (.38, .02, .20))), frame, [(STAMP_S, x, .7) for x in T[1:]] + [(REG, T[0], 1.1), (COIN, T[0], 1.0)], 7.4


# ------------------------------------------------------------ いくらから（手持ちのお金が増えると、買えた会社が増えていく）
def ladder(title, rows, foot=()):
    """rows: 安い順 [(金額, 損益)]"""
    rows = rows[:12]; mx = rows[-1][0]

    def frame(base, t):
        s, c = surf(base)
        c.set_source_rgba(.2, .3, .1, .07)
        for i in range(0, W, 60): c.rectangle(i, 0, 3, H)
        for i in range(0, H, 60): c.rectangle(0, i, W, 3)
        c.fill()
        ctext(c, title, MX, 325, 60, INK, "black", align="center", maxw=SX1 - SX0)
        p = 0 if t < .9 else min(1, (t - .9) / 5.2)
        lo = rows[0][0]; v = lo + (mx - lo) * p ** 1.5
        k = sum(r[0] <= v + 1 for r in rows)
        white(c, SX0, 365, SX1 - SX0, 205)
        ctext(c, "用意したお金", SX0 + 40, 425, 36, SUBC, "black")
        ctext(c, f"{v / 10000:.1f}万円", SX0 + 40, 535, 104, RED, "black", maxw=500)
        ctext(c, "申し込めた会社", SX1 - 40, 425, 36, SUBC, "black", align="right")
        ctext(c, f"{k}社", SX1 - 40, 535, 104, INK, "black", align="right")
        n = len(rows); bw = (SX1 - SX0) / n
        for i, (cost, g) in enumerate(rows):
            on = i < k; h = 600 * cost / mx; x = SX0 + i * bw
            hh = h * (1 if on else 1); y = 1300 - hh
            rrect(c, x + 5, y, bw - 10, hh, 12); c.set_source_rgba(*((.98, .62, .12) if on else (.45, .50, .35)), 1 if on else .22); c.fill()
            if on:
                c.save(); c.translate(x + bw / 2 + 13, 1285); c.rotate(-math.pi / 2)
                ctext(c, f"{cost / 10000:.1f}万円", 0, 0, 38, WHITE, "black", maxw=hh - 20); c.restore()
        i = max(0, k - 1); hx = SX0 + (i + .5) * bw; hy = 1300 - 600 * rows[i][0] / mx
        kabu(c, hx, hy - 50 - abs(math.sin(t * 7)) * 22, 40, "happy")
        band(c, t, "今いくらかは"); small(c, foot, (.24, .28, .14))
        return s
    n = len(rows)
    return (lambda: grad((.95, .98, .82), (.80, .92, .52))), frame, [(COIN, 0.05, 1.0)] + [(UP, .9 + 5.2 * ((r[0] - rows[0][0]) / (mx - rows[0][0])) ** (1 / 1.5), .3) for r in rows[1:]] + [(REG, 6.1, .9)], 6.6


# ------------------------------------------------------------ 月ごと（カレンダーを1月から順にめくる）
def months(year, vals, foot=()):
    """vals: [(月, 損益)]"""
    n = len(vals); T0, DT = 0.9, 5.2 / n; tot = sum(v for _, v in vals)

    def frame(base, t):
        s, c = surf(base)
        for i in range(5):
            c.new_path(); c.arc((i * 260 + t * 30) % 1300 - 100, 250 + i * 330, 170, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, .16); c.fill()
        ctext(c, f"{year}年、分売を毎月続けたら", MX, 325, 60, WHITE, "black", align="center", maxw=SX1 - SX0)
        k = n if t < .8 else min(n, max(0, int((t - T0) / DT) + 1)); fin = t > T0 + DT * n
        v = tot if t < .8 or fin else sum(x for _, x in vals[:k])
        z = 1 + (.10 * math.exp(-(t - T0 - DT * n) * 6) if fin else 0) - .10 * math.exp(-t * 9)
        c.save(); scaled(c, MX, 440, z); text(c, yen(v), MX, 495, 150, YEL if v >= 0 else WHITE, "black", align="center", outline=(.02, .20, .34), ow=16); c.restore()
        for i, (m, x) in enumerate(vals):
            cx = SX0 + (i % 3) * 306; y = 560 + (i // 3) * 184; on = t > T0 + i * DT
            p = min(1, max(0, (t - T0 - i * DT) / .22))
            c.save(); c.translate(cx + 144, y + 85); c.scale(1, max(.08, abs(math.cos(math.pi * p)))); c.translate(-(cx + 144), -(y + 85))
            white(c, cx, y, 288, 168, 1 if on else .55)
            rrect(c, cx, y, 288, 52, 20); c.set_source_rgb(*(((.90, .28, .25) if x >= 0 else (.35, .42, .55)) if on else (.62, .72, .78))); c.fill()
            ctext(c, f"{m}月", cx + 144, y + 40, 36, WHITE, "black", align="center")
            if on: ctext(c, yen(x), cx + 144, y + 125, 54, RED if x >= 0 else BLUE, "black", align="center", maxw=268)
            c.restore()
        band(c, t, "次の分売は"); small(c, foot, (.90, .97, 1))
        return s
    return (lambda: grad((.10, .62, .78), (.04, .34, .56))), frame, [(COIN, .05, 1.0)] + [('sfx/game/pep-sound-1.wav', T0 + i * DT, .35) for i in range(n)] + [(REG, T0 + n * DT, 1.0)], 6.8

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

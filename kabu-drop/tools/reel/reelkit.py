"""カブドロ リールの部品（v2・v6・v7 から）。元の説明：第2版：伸びている見本（okane_tamaru・yuya_kazoku.money）に合わせた表1枚。
強い色の背景＋白い大きなパネル、題名の答えの数字を最大、表は5〜7行で画面いっぱい、
下に黄色の「KABU DROP」帯。表を隠す物は出さない。8秒・60fps・1080x1920。"""
import sys, math, subprocess, os
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.join(os.path.dirname(HERE), "carousel")
ALV = os.path.join(HERE, "audio")
sys.path.insert(0, KIT)
import cairocffi as cairo
from base import font, tw, text, rrect, kabu, WHITE, LINE

W, H, FPS, DUR = 1080, 1920, 60, 8.0
INK = (0.10, 0.13, 0.22)
SUBC = (0.36, 0.38, 0.45)
RED = (0.86, 0.12, 0.16)
GRN = (0.05, 0.52, 0.25)
YEL = (1.0, 0.86, 0.18)
YEL2 = (1.0, 0.95, 0.70)
PX0, PX1 = 34, 1046          # 白いパネルの左右
TX0, TX1 = 58, 1022          # 表の左右


def ctext(c, t, x, y, size, col, w="bold", align="left", maxw=2000, **k):
    font(c, size, w); s = size
    while tw(c, t) > maxw and s > 16:
        s -= 1; font(c, s, w)
    return text(c, t, x, y, s, col, w, align=align, **k)


def bg(c, top, bot, glow):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bot)
    c.set_source(g); c.paint()
    rg = cairo.RadialGradient(W * 0.5, 260, 40, W * 0.5, 260, 900)
    rg.add_color_stop_rgba(0, *glow, 0.55); rg.add_color_stop_rgba(1, *glow, 0)
    c.set_source(rg); c.paint()
    # 斜めの細い光の筋
    c.save(); c.set_source_rgba(1, 1, 1, 0.05); c.set_line_width(26)
    for i in range(-10, 20):
        c.move_to(i * 120, 0); c.line_to(i * 120 + 900, H)
    c.stroke(); c.restore()


def panel(c, y0, y1):
    c.save()
    rrect(c, PX0 + 6, y0 + 12, PX1 - PX0, y1 - y0, 34); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    rrect(c, PX0, y0, PX1 - PX0, y1 - y0, 34); c.set_source_rgba(1, 1, 1, 0.96); c.fill()
    c.restore()


def title_big(c, parts, y, size, maxw=980):
    """parts: [(文字, 色, 下線)] を1行で中央に。"""
    font(c, size, "black"); s = size
    while sum(tw(c, p[0]) for p in parts) > maxw:
        s -= 2; font(c, s, "black")
    tot = sum(tw(c, p[0]) for p in parts)
    x = W / 2 - tot / 2
    for t, col, ul in parts:
        w = tw(c, t)
        if ul:
            c.set_source_rgb(*YEL); c.rectangle(x - 6, y - s * 0.22, w + 12, s * 0.3); c.fill()
        text(c, t, x, y, s, col, "black")
        x += w
    return s


def header(c, y, h, cols, col):
    rrect(c, TX0, y, TX1 - TX0, h, 14); c.set_source_rgb(*col); c.fill()
    for lab, x, al in cols:
        ctext(c, lab, x, y + h / 2 + 12, 32, WHITE, "bold", align=al)


def ease(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def cta(c, t, y, label_a, label_b, h=124):
    """黄色の帯：「○○は KABU DROP で無料 ▶ プロフィールのリンク」。2秒ごとに軽く脈打つ。"""
    k = (t % 2.0)
    sc = 1 + 0.035 * math.exp(-k * 6)
    c.save(); c.translate(W / 2, y + h / 2); c.scale(sc, sc); c.translate(-W / 2, -(y + h / 2))
    c.save(); rrect(c, TX0 + 4, y + 8, TX1 - TX0, h, 26); c.set_source_rgba(0, 0, 0, 0.25); c.fill(); c.restore()
    rrect(c, TX0, y, TX1 - TX0, h, 26); c.set_source_rgb(*YEL); c.fill()
    font(c, 36, "bold"); wa = tw(c, label_a)
    font(c, 52, "black"); wk = tw(c, "KABU DROP")
    font(c, 36, "bold"); wb = tw(c, label_b)
    cx = (TX0 + 150 + TX1) / 2
    x = cx - (wa + wk + wb + 28) / 2
    text(c, label_a, x, y + 54, 36, INK, "bold")
    text(c, "KABU DROP", x + wa + 12, y + 58, 52, INK, "black")
    text(c, label_b, x + wa + wk + 26, y + 54, 36, INK, "bold")
    ctext(c, "▶ プロフィールのリンクから（分からないことはコメントで）", cx, y + 100, 26, INK, "bold", align="center", maxw=TX1 - TX0 - 170)
    c.restore()
    # 跳ねるカブオ（帯の左はし）
    hop = abs(math.sin((t % 0.5) / 0.5 * math.pi)) * 12
    kabu(c, TX0 + 66, y + 66 - hop, 44, "happy" if t > 1.8 else "smile")


def bottom(c, y):
    ctext(c, "分からないことはコメントで聞いてね。返信します", W / 2, y, 34, WHITE, "black", align="center")



GOLD_D = (0.72, 0.48, 0.05)
PAPER = (0.99, 0.97, 0.90)


def ease_out_back(x):
    x = min(max(x, 0), 1); k = 1.70158
    return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2


def passbook(c, x, y, s, val, alpha=1.0):
    """通帳：表紙と中のページに利息"""
    c.save(); c.push_group()
    rrect(c, x - s * 0.9, y - s * 0.6, s * 1.8, s * 1.2, s * 0.08); c.set_source_rgb(0.30, 0.42, 0.62); c.fill()
    rrect(c, x - s * 0.8, y - s * 0.5, s * 1.6, s * 1.0, s * 0.05); c.set_source_rgb(1, 1, 1); c.fill()
    c.set_source_rgb(0.80, 0.82, 0.86); c.set_line_width(2)
    for i in range(4):
        yy = y - s * 0.28 + i * s * 0.2
        c.move_to(x - s * 0.7, yy); c.line_to(x + s * 0.7, yy); c.stroke()
    ctext(c, "普通預金", x - s * 0.68, y - s * 0.32, s * 0.17, SUBC, "bold")
    ctext(c, "1年の利息", x - s * 0.68, y + s * 0.02, s * 0.17, SUBC, "bold")
    ctext(c, val, x + s * 0.7, y + s * 0.38, s * 0.3, SUBC, "black", align="right")
    c.pop_group_to_source(); c.paint_with_alpha(alpha); c.restore()


def ticket(c, x, y, w, h, t_stamp, t):
    """抽選券。t_stampで「当選」の判子が押される"""
    c.save()
    rrect(c, x - w / 2 + 6, y - h / 2 + 10, w, h, 18); c.set_source_rgba(0, 0, 0, 0.25); c.fill()
    rrect(c, x - w / 2, y - h / 2, w, h, 18); c.set_source_rgb(*PAPER); c.fill()
    c.set_source_rgb(*GOLD_D); c.set_line_width(5); rrect(c, x - w / 2, y - h / 2, w, h, 18); c.stroke()
    c.set_dash([12, 9]); c.set_line_width(3)
    c.move_to(x + w / 2 - 70, y - h / 2 + 10); c.line_to(x + w / 2 - 70, y + h / 2 - 10); c.stroke(); c.set_dash([])
    ctext(c, "IPO", x - w * 0.25, y - 18, 44, GOLD_D, "black", align="center")
    ctext(c, "抽選券", x - w * 0.25, y + 38, 40, INK, "black", align="center")
    p = ease_out_back((t - t_stamp) / 0.25)
    if p > 0:
        sc = 1.8 - 0.8 * p
        c.save(); c.translate(x + w * 0.16, y); c.rotate(-0.25); c.scale(sc * 0.9, sc * 0.9)
        c.set_source_rgba(*RED, min(1, p))
        c.set_line_width(8); c.arc(0, 0, 62, 0, 2 * math.pi); c.stroke()
        c.set_line_width(3); c.arc(0, 0, 52, 0, 2 * math.pi); c.stroke()
        ctext(c, "当選", 0, 16, 44, RED, "black", align="center")
        c.restore()
    c.restore()


import random
random.seed(3)
COINS = [(random.uniform(-1, 1), random.uniform(0.7, 1.3), random.uniform(0, 6.28)) for _ in range(26)]


def coins(c, x, y, t, t0):
    dt = t - t0
    if dt <= 0 or dt > 2.2:
        return
    for vx, vy, ph in COINS:
        px = x + vx * 360 * dt
        py = y - 900 * vy * dt + 900 * dt * dt
        a = max(0, 1 - dt / 2.2)
        r = 22
        sq = abs(math.cos(t * 10 + ph))
        c.save(); c.translate(px, py); c.scale(max(0.2, sq), 1)
        c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgba(1.0, 0.80, 0.20, a); c.fill()
        c.arc(0, 0, r * 0.65, 0, 2 * math.pi); c.set_source_rgba(0.85, 0.60, 0.08, a); c.set_line_width(3); c.stroke()
        c.restore()


def burst(c, x, y, t, t0):
    """当選の瞬間の光"""
    dt = t - t0
    if dt <= 0:
        return
    a = max(0, 0.7 - dt * 0.4) + 0.15
    c.save(); c.translate(x, y); c.rotate(t * 0.4)
    for k in range(14):
        c.rotate(2 * math.pi / 14)
        c.move_to(0, 0); c.line_to(-40, -520); c.line_to(40, -520); c.close_path()
        c.set_source_rgba(1, 0.92, 0.5, a * 0.35); c.fill()
    c.restore()


def notes(c, lines, y):
    for k, ln in enumerate(lines):
        ctext(c, ln, W / 2, y + k * 30, 22, (0.85, 0.88, 0.95), "bold", align="center", maxw=980)


def count(t, t0, t1, a, b):
    p = ease((t - t0) / (t1 - t0))
    return a + (b - a) * p



def notes_bundle(c, x, y, s, label, sub=None, tint=1.0):
    """お札の束（1万円札を重ねた束＋帯）。s＝束の幅"""
    w, h = s, s * 0.5
    c.save()
    for k in range(5, -1, -1):
        dx, dy = k * s * 0.012, k * s * 0.03
        rrect(c, x - w / 2 + dx, y - h / 2 + dy, w, h, s * 0.03)
        c.set_source_rgb(0.80 * tint, 0.74 * tint, 0.58 * tint); c.fill()
        rrect(c, x - w / 2 + dx, y - h / 2 + dy, w, h, s * 0.03)
        c.set_source_rgba(0.45, 0.38, 0.22, 0.6); c.set_line_width(2); c.stroke()
    rrect(c, x - w / 2, y - h / 2, w, h, s * 0.03); c.set_source_rgb(0.95 * tint, 0.91 * tint, 0.78 * tint); c.fill()
    c.set_source_rgba(0.55, 0.45, 0.25, 0.8); c.set_line_width(3)
    rrect(c, x - w / 2 + s * 0.04, y - h / 2 + s * 0.04, w - s * 0.08, h - s * 0.08, s * 0.02); c.stroke()
    c.arc(x + w * 0.28, y, h * 0.26, 0, 2 * math.pi); c.stroke()
    ctext(c, "壱万円", x - w * 0.42, y - h * 0.18, s * 0.08, (0.45, 0.36, 0.18), "black")
    # 帯
    c.rectangle(x - w * 0.16, y - h / 2 - 4, w * 0.32, h + 8); c.set_source_rgb(1, 1, 1); c.fill()
    c.set_source_rgb(0.75, 0.2, 0.2); c.set_line_width(3); c.rectangle(x - w * 0.16, y - h / 2 - 4, w * 0.32, h + 8); c.stroke()
    c.restore()
    if label:
        text(c, label, x, y + h / 2 + s * 0.22, s * 0.2, WHITE, "black", align="center", outline=(0.05, 0.06, 0.15), ow=8)
    if sub:
        text(c, sub, x, y + h / 2 + s * 0.42, s * 0.16, sub[1], "black", align="center", outline=WHITE, ow=8) if isinstance(sub, tuple) else None


def bank(c, x, y, s, dim=False):
    """銀行の建物"""
    col = (0.70, 0.73, 0.80) if not dim else (0.55, 0.58, 0.64)
    dark = (0.38, 0.41, 0.50)
    c.save()
    c.move_to(x - s * 0.62, y - s * 0.30); c.line_to(x, y - s * 0.62); c.line_to(x + s * 0.62, y - s * 0.30); c.close_path()
    c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(*dark); c.set_line_width(4); c.stroke()
    c.rectangle(x - s * 0.56, y - s * 0.30, s * 1.12, s * 0.08); c.set_source_rgb(*dark); c.fill()
    for i in range(4):
        cx = x - s * 0.42 + i * s * 0.28
        c.rectangle(cx - s * 0.06, y - s * 0.22, s * 0.12, s * 0.5); c.set_source_rgb(*col); c.fill()
    c.rectangle(x - s * 0.64, y + s * 0.28, s * 1.28, s * 0.1); c.set_source_rgb(*dark); c.fill()
    ctext(c, "銀行", x, y - s * 0.36, s * 0.16, WHITE, "black", align="center")
    c.restore()


# ---------------- B2：銀行と抽選を同時に
SPLIT0, SPLIT1 = 0.45, 1.0      # 1つの束が左右に分かれる
IN0, IN1 = 1.05, 1.45           # 銀行・抽選券へ入る
STAMP = 1.65                    # 当選の判子・1年後
OUT0, OUT1 = 1.9, 2.7           # 出てくる
LX, RX = 280, 800



def render(key, static, frame, music, marks_end, snaps=None, out="/home/user/reel/v2"):
    os.makedirs(out, exist_ok=True)
    base = static()
    if snaps:
        for ts in snaps:
            frame(base, ts).write_to_png(f"{out}/{key}_{ts:.2f}.png")
        return
    vid = f"{out}/{key}.v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "27",
                           "-pix_fmt", "yuv420p", "-an", vid], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        fr = frame(base, i / FPS); fr.flush(); ff.stdin.write(bytes(fr.get_data()))
    ff.stdin.close(); ff.wait()
    wav = f"{out}/{key}.wav"
    if isinstance(music, dict):
        # 新しい型：曲と効果音を型ごとに変える {'mus','st','sfx':[(ファイル,秒,音量)]}
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(music.get("st", 0)), "-t", "8.0", "-i", f"{ALV}/{music['mus']}"]
        fc, labs = "[0:a]volume=0.7,afade=t=in:d=0.02,afade=t=out:st=7.9:d=0.1[m];", ["[m]"]
        for i, (f, at, vol) in enumerate(music["sfx"]):
            d = max(0, int(at * 1000)); cmd += ["-i", f"{ALV}/{f}"]
            fc += f"[{i + 1}:a]volume={vol},adelay={d}|{d}[s{i}];"; labs.append(f"[s{i}]")
        fc += "".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=first,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
        subprocess.run(cmd + ["-filter_complex", fc, "-map", "[a]", "-ar", "48000", "-ac", "2", wav], check=True)
        return mux(vid, wav, f"{out}/{key}.mp4")
    mus, st, ticks = music
    fc = "[0:a]volume=0.7,afade=t=in:d=0.02,afade=t=out:st=7.97:d=0.03[m];"
    n = len(ticks)
    fc += f"[1:a]volume=1.3,asplit={n}" + "".join(f"[c{i}]" for i in range(n)) + ";"
    labs = ["[m]"]
    for i, tk in enumerate(ticks):
        d = int(tk * 1000); fc += f"[c{i}]adelay={d}|{d}[d{i}];"; labs.append(f"[d{i}]")
    rd = int((marks_end - 0.25) * 1000)
    fc += f"[2:a]volume=1.0,adelay={rd}|{rd}[r];"; labs.append("[r]")
    fc += "".join(labs) + f"amix=inputs={len(labs)}:normalize=0:duration=first,alimiter=limit=0.89,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(st), "-t", "8.0", "-i", f"{ALV}/{mus}",
                    "-i", f"{ALV}/sfx/money/handle-coins-2.wav", "-i", f"{ALV}/sfx/money/cash-register.wav",
                    "-filter_complex", fc, "-map", "[a]", "-ar", "48000", "-ac", "2", wav], check=True)
    mux(vid, wav, f"{out}/{key}.mp4")


def mux(vid, wav, dst):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", dst], check=True)
    os.remove(vid); os.remove(wav)

import math
import cairocffi as cairo

W, H = 1080, 1350
BG = (0.957, 0.937, 0.902)
INK = (0.24, 0.20, 0.15)       # こげ茶の文字
SUB = (0.45, 0.41, 0.35)
GOLD = (0.85, 0.62, 0.13)      # カブの金色
GOLD_D = (0.70, 0.48, 0.08)
OLIVE = (0.42, 0.42, 0.18)     # アイコンの背景の色
CREAM = (0.97, 0.95, 0.90)
MARK = (1.0, 0.89, 0.45)       # 黄色のマーカー
RED = (0.82, 0.30, 0.22)
LEAF = (0.38, 0.72, 0.36)
LINE = (0.30, 0.24, 0.17)
BLUSH = (0.98, 0.62, 0.60)
WHITE = (1, 1, 1)
F_BLACK = "Noto Sans CJK JP Black"
F_REG = "Noto Sans CJK JP"
N = 5
LH = 1.6  # 行間はどこでも文字の大きさ×1.6


def font(c, size, w="bold"):
    if w == "black":
        c.select_font_face(F_BLACK, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    else:
        c.select_font_face(F_REG, cairo.FONT_SLANT_NORMAL,
                           cairo.FONT_WEIGHT_BOLD if w == "bold" else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)


def tw(c, t):
    return c.text_extents(t)[4]


def text(c, t, x, y, size, color, w="bold", align="left", outline=None, ow=10, mark=False):
    font(c, size, w)
    width = tw(c, t)
    if align == "center":
        x -= width / 2
    elif align == "right":
        x -= width
    if mark:
        c.set_source_rgb(*MARK)
        c.rectangle(x - 8, y - size * 0.32, width + 16, size * 0.42)
        c.fill()
    if outline:
        c.move_to(x, y)
        c.text_path(t)
        c.set_source_rgb(*outline)
        c.set_line_width(ow)
        c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.stroke()
    c.set_source_rgb(*color)
    c.move_to(x, y)
    c.show_text(t)
    return width


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def card(c, x, y, w, h, fill=WHITE, border=None, r=24, grid=False):
    rrect(c, x, y, w, h, r)
    c.set_source_rgb(*fill)
    c.fill_preserve()
    if border:
        c.set_source_rgb(*border)
        c.set_line_width(4)
        c.stroke()
    else:
        c.new_path()
    if grid:
        c.save()
        rrect(c, x, y, w, h, r)
        c.clip()
        c.set_source_rgba(0.80, 0.74, 0.62, 0.35)
        c.set_line_width(1.5)
        for gx in range(int(x), int(x + w), 36):
            c.move_to(gx, y); c.line_to(gx, y + h)
        for gy in range(int(y), int(y + h), 36):
            c.move_to(x, gy); c.line_to(x + w, gy)
        c.stroke()
        c.restore()


def kabu(c, cx, cy, s, face="smile", drop=True):
    """カブのキャラ。cx,cyは体の中心、sは体の半径。"""
    lw = max(3, s * 0.05)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    # 根っこ
    c.set_source_rgb(*GOLD_D)
    c.set_line_width(s * 0.07)
    c.move_to(cx, cy + s * 0.92)
    c.curve_to(cx + s * 0.02, cy + s * 1.08, cx - s * 0.05, cy + s * 1.18, cx - s * 0.08, cy + s * 1.25)
    c.stroke()
    # 茎・葉
    if drop:
        c.set_source_rgb(*LEAF)
        c.set_line_width(s * 0.12)
        c.move_to(cx, cy - s * 0.9)
        c.curve_to(cx + s * 0.05, cy - s * 1.1, cx + s * 0.1, cy - s * 1.2, cx + s * 0.08, cy - s * 1.35)
        c.stroke()
    for sgn in (-1, 1):
        c.save()
        c.translate(cx + sgn * s * 0.32, cy - s * 0.92)
        c.rotate(sgn * -0.35)
        c.scale(s * 0.36, s * 0.13)
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        c.set_source_rgb(*LEAF)
        c.fill_preserve()
        c.set_source_rgb(*LINE)
        c.set_line_width(lw * 0.8)
        c.stroke()
    # しずく
    if drop:
        dx, dy, dr = cx + s * 0.08, cy - s * 1.55, s * 0.2
        c.move_to(dx, dy - dr * 1.9)
        c.curve_to(dx + dr * 0.4, dy - dr * 1.1, dx + dr, dy - dr * 0.5, dx + dr, dy)
        c.arc(dx, dy, dr, 0, math.pi)
        c.curve_to(dx - dr, dy - dr * 0.5, dx - dr * 0.4, dy - dr * 1.1, dx, dy - dr * 1.9)
        c.close_path()
        c.set_source_rgb(*GOLD)
        c.fill_preserve()
        c.set_source_rgb(*LINE)
        c.set_line_width(lw * 0.8)
        c.stroke()
        c.set_source_rgb(1, 0.97, 0.85)
        c.save(); c.translate(dx - dr * 0.35, dy - dr * 0.2); c.scale(dr * 0.18, dr * 0.32)
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()

    # 手（体の後ろ）
    for sgn in (-1, 1):
        c.save()
        c.translate(cx + sgn * s * 0.9, cy + s * 0.55)
        c.scale(s * 0.17, s * 0.15)
        c.arc(0, 0, 1, 0, 2 * math.pi)
        c.restore()
        c.set_source_rgb(*CREAM)
        c.fill_preserve()
        c.set_source_rgb(*LINE)
        c.set_line_width(lw * 0.8)
        c.stroke()

    # 体（上が金色、下が白、境目は波）
    def body_path():
        c.save()
        c.translate(cx, cy)
        c.scale(1.0, 0.92)
        c.arc(0, 0, s, 0, 2 * math.pi)
        c.restore()
    body_path()
    c.set_source_rgb(*CREAM)
    c.fill()
    c.save()
    body_path()
    c.clip()
    g = cairo.LinearGradient(0, cy - s, 0, cy)
    if drop:
        g.add_color_stop_rgb(0, 0.98, 0.80, 0.33)
        g.add_color_stop_rgb(1, GOLD[0], GOLD[1], GOLD[2])
    else:
        g.add_color_stop_rgb(0, 0.86, 0.55, 0.78)
        g.add_color_stop_rgb(1, 0.70, 0.36, 0.62)
    c.set_source(g)
    c.move_to(cx - s * 1.1, cy - s * 1.1)
    c.line_to(cx + s * 1.1, cy - s * 1.1)
    c.line_to(cx + s * 1.1, cy - s * 0.1)
    c.curve_to(cx + s * 0.7, cy + s * 0.05, cx + s * 0.6, cy - s * 0.45, cx + s * 0.3, cy - s * 0.3)
    c.curve_to(cx + s * 0.05, cy - s * 0.2, cx + s * 0.05, cy + s * 0.15, cx - s * 0.3, cy + s * 0.05)
    c.curve_to(cx - s * 0.6, cy - s * 0.05, cx - s * 0.75, cy - s * 0.25, cx - s * 1.1, cy - s * 0.05)
    c.close_path()
    c.fill()
    c.restore()
    body_path()
    c.set_source_rgb(*LINE)
    c.set_line_width(lw)
    c.stroke()

    # 顔
    ey = cy + s * 0.28
    ex = s * 0.3
    c.set_source_rgb(*LINE)
    if face in ("smile", "talk", "worry", "wow"):
        for sgn in (-1, 1):
            c.save(); c.translate(cx + sgn * ex, ey); c.scale(s * 0.085, s * 0.11)
            c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
            c.set_source_rgb(*LINE); c.fill()
            c.set_source_rgb(*WHITE)
            c.arc(cx + sgn * ex + s * 0.025, ey - s * 0.04, s * 0.03, 0, 2 * math.pi); c.fill()
    if face == "happy":
        c.set_line_width(lw)
        for sgn in (-1, 1):
            c.arc(cx + sgn * ex, ey + s * 0.03, s * 0.09, math.pi * 1.1, math.pi * 1.9)
            c.new_sub_path()
        c.stroke()
    # ほっぺ
    c.set_source_rgba(BLUSH[0], BLUSH[1], BLUSH[2], 0.8)
    for sgn in (-1, 1):
        c.save(); c.translate(cx + sgn * s * 0.55, ey + s * 0.16); c.scale(s * 0.13, s * 0.08)
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore(); c.fill()
    # 口
    c.set_source_rgb(*LINE)
    c.set_line_width(lw * 0.9)
    my = ey + s * 0.22
    if face in ("smile", "happy"):
        c.arc(cx, my - s * 0.05, s * 0.1, 0.15 * math.pi, 0.85 * math.pi); c.stroke()
    elif face == "talk":
        c.move_to(cx - s * 0.1, my - s * 0.03)
        c.curve_to(cx - s * 0.08, my + s * 0.12, cx + s * 0.08, my + s * 0.12, cx + s * 0.1, my - s * 0.03)
        c.close_path()
        c.set_source_rgb(0.75, 0.30, 0.25); c.fill_preserve()
        c.set_source_rgb(*LINE); c.stroke()
    elif face == "worry":
        c.arc(cx, my + s * 0.08, s * 0.08, 1.15 * math.pi, 1.85 * math.pi); c.stroke()
        # 汗
        c.set_source_rgb(0.55, 0.78, 0.95)
        sx, sy = cx + s * 0.78, cy - s * 0.2
        c.move_to(sx, sy - s * 0.12)
        c.curve_to(sx + s * 0.08, sy, sx + s * 0.07, sy + s * 0.08, sx, sy + s * 0.08)
        c.curve_to(sx - s * 0.07, sy + s * 0.08, sx - s * 0.08, sy, sx, sy - s * 0.12)
        c.fill()
    elif face == "wow":
        c.save(); c.translate(cx, my + s * 0.02); c.scale(s * 0.06, s * 0.08)
        c.arc(0, 0, 1, 0, 2 * math.pi); c.restore()
        c.set_source_rgb(0.75, 0.30, 0.25); c.fill_preserve()
        c.set_source_rgb(*LINE); c.stroke()


def bubble(c, x, y, w, h, tail_x, tail_y, lines, size=40, fill=WHITE):
    """吹き出し。linesは(文字, 強調か)のリスト。"""
    rrect(c, x, y, w, h, 28)
    c.set_source_rgb(*fill)
    c.fill_preserve()
    c.set_source_rgb(*GOLD)
    c.set_line_width(5)
    c.stroke()
    # しっぽ（キャラのいる側の横から出す）
    if tail_x < x:
        ex = x
    else:
        ex = x + w
    ey = min(max(tail_y, y + 50), y + h - 50)
    c.move_to(ex, ey - 22)
    c.line_to(tail_x, tail_y)
    c.line_to(ex, ey + 22)
    c.set_source_rgb(*fill)
    c.fill_preserve()
    c.set_source_rgb(*GOLD)
    c.set_line_width(5)
    c.stroke()
    c.set_source_rgb(*fill)
    c.rectangle(ex - 6, ey - 19, 12, 38)
    c.fill()
    lh = size * LH
    ty = y + (h - lh * len(lines)) / 2 + size * 1.05
    for t, em in lines:
        text(c, t, x + 44, ty, size, INK, "bold", mark=em)
        ty += lh


def page(i, nxt=None, swipe=False):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(s)
    c.set_source_rgb(*BG)
    c.paint()
    # 上の見出し
    font(c, 32, "bold")
    hw = tw(c, "カブドロのお金ノート")
    hx = W / 2 - hw / 2 + 25
    kabu(c, hx - 38, 86, 17, "smile")
    text(c, "カブドロのお金ノート", hx, 92, 32, SUB, "bold")
    c.set_source_rgb(*SUB)
    c.set_line_width(2)
    c.move_to(80, 80); c.line_to(hx - 80, 80)
    c.move_to(W - 80, 80); c.line_to(hx + hw + 25, 80)
    c.stroke()
    # 下
    c.set_source_rgb(*OLIVE)
    c.rectangle(0, H - 22, W, 22)
    c.fill()
    c.set_source_rgb(*SUB)
    c.set_line_width(2)
    c.move_to(80, H - 92); c.line_to(W - 80, H - 92)
    c.stroke()
    lab = "Swipe" if swipe else (f"次は {nxt}" if nxt else None)
    if lab:
        text(c, lab, W - 112, H - 45, 34, SUB if swipe else INK, "bold", align="right")
        c.set_source_rgb(*(SUB if swipe else INK))
        c.move_to(W - 100, H - 70); c.line_to(W - 80, H - 57); c.line_to(W - 100, H - 44); c.close_path(); c.fill()
    text(c, f"{i}/{N}", 80, H - 45, 30, SUB, "reg")
    return s, c



def block(c, items, x, top, h, size, align="center"):
    """箱の中に文字を上下まん中・同じ行間で並べる。itemsは(文字, 色, 太さ, マーカー)"""
    lh = size * LH
    ty = top + (h - lh * len(items)) / 2 + size * 1.05
    for t, col, w, mk in items:
        text(c, t, x, ty, size, col, w, align=align, mark=mk)
        ty += lh


def head(c, title, col=GOLD):
    card(c, 70, 150, W - 140, 90, fill=col)
    text(c, title, W / 2, 213, 52, WHITE, "black", align="center")



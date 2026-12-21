"""KABU DROPの記録の数え方を1か所にまとめたもの（投稿・リール・カルーセルで数字を食い違わせないため）。

数え方（index.html の judge()・recMode() と同じ）：
- KABU DROPが選んだIPO＝予想の評価が S・A・B（評価なしも含む）で、予想の値段が公開価格より上のもの。評価Dは選ばない。
- 結果＝上場した日の最初の値段（初値）で、100株（1単元）を売った場合。手数料・税金は除く。
- 比べる会社＝KABU DROPの予想（yoso.json）と初値（ipo_first.json）が両方ある会社。期間は、その会社の上場した月の最初〜最後。
- 分売＝bunbai.json の過去の記録。100株ずつ買えて、その日の最初の値段で売った場合。

使い方：
  python3 kabu-drop/tools/kdstats.py            # kabu-drop/gen/facts.json を作る
  from kdstats import stats; s = stats()          # リールなどで同じ数字を使う
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'kabu-data')
OUT = os.path.join(ROOT, 'kabu-drop', 'gen', 'facts.json')
JST = timezone(timedelta(hours=9))


def _num(s):
    try:
        return float(str(s or '').replace(',', '')) or 0.0
    except ValueError:
        return 0.0


def _load(name):
    with open(os.path.join(DATA, name), encoding='utf-8') as f:
        return json.load(f)


def _ym(s):
    s = str(s or '').replace('-', '/')
    try:
        y, m = s.split('/')[:2]
        return int(y), int(m)
    except ValueError:
        return None


def _period(yms):
    yms = sorted(set(yms))
    (y0, m0), (y1, m1) = yms[0], yms[-1]
    return f'{y0}年{m0}〜{m1}月' if y0 == y1 else f'{y0}年{m0}月〜{y1}年{m1}月'


def _day(s):
    s = str(s or '').replace('-', '/')
    y, m, d = s.split('/')[:3]
    return f'{int(y)}年{int(m)}月{int(d)}日'


def pick(h, y):
    """KABU DROPが「全部の口座で申し込む」と判断するか（index.html の recMode()==='all' と同じ）"""
    y = y or {}
    base = _num(h.get('data10')) or y.get('sotei')
    p = y.get('last') or y.get('bb') or y.get('reader')
    if y.get('rank') == 'D' or not p or not base:
        return False
    return p > base and (not y.get('rank') or y['rank'] in 'SAB')


def stats():
    hist, first, yoso = _load('ipo_hist.json'), _load('ipo_first.json'), _load('yoso.json')
    bun = _load('bunbai.json')
    ipo = []
    for c, h in hist.items():
        if c not in first or c not in yoso:
            continue
        price, unit = _num(h.get('data10')), _num(h.get('data8')) or 100
        if not price:
            continue
        op = float(first[c]['open'])
        ipo.append({
            'code': c, 'name': h.get('data1', ''), 'date': h.get('data18', ''), 'rank': yoso[c].get('rank') or '',
            'pick': pick(h, yoso[c]), 'cost': round(price * unit), 'sold': round(op * unit), 'gain': round((op - price) * unit),
        })
    ipo.sort(key=lambda r: r['date'])
    sel = [r for r in ipo if r['pick']]
    non = [r for r in ipo if not r['pick']]
    ipo_s = {
        'period': _period([_ym(r['date']) for r in ipo]),
        'n': len(ipo),
        'sel': {'n': len(sel), 'up': sum(r['gain'] > 0 for r in sel), 'down': sum(r['gain'] < 0 for r in sel),
                'sum': sum(r['gain'] for r in sel), 'cost': sum(r['cost'] for r in sel)},
        'non': {'n': len(non), 'up': sum(r['gain'] > 0 for r in non), 'down': sum(r['gain'] < 0 for r in non),
                'sum': sum(r['gain'] for r in non)},
        'rows': ipo,
    }
    past = [r for r in (bun.get('past') or []) if r.get('open') and r.get('price')]
    rows = []
    for r in past:
        u = float(r.get('unit') or 100)
        rows.append({'name': r.get('name', ''), 'date': r['date'], 'cost': round(float(r['price']) * u),
                     'sold': round(float(r['open']) * u), 'gain': round((float(r['open']) - float(r['price'])) * u)})
    rows.sort(key=lambda r: r['date'])
    g = [r['gain'] for r in rows]
    bun_s = {
        'period': _period([_ym(r['date']) for r in rows]) if rows else '',
        'n': len(rows), 'win': sum(x > 0 for x in g), 'lose': sum(x < 0 for x in g), 'same': sum(x == 0 for x in g),
        'win_sum': sum(x for x in g if x > 0), 'lose_sum': sum(x for x in g if x < 0), 'sum': sum(g),
        'avg': sum(g) / len(g) if g else 0, 'avg_cost': sum(r['cost'] for r in rows) / len(rows) if rows else 0,
        'max_loss': min(g) if g else 0, 'rows': rows,
    }
    return {'ipo': ipo_s, 'bunbai': bun_s, 'upcoming': _upcoming()}


def _upcoming():
    today = datetime.now(JST).strftime('%Y/%m/%d')
    try:
        ipo = _load('ipo.json')
    except FileNotFoundError:
        return {'today': today, 'open': 0, 'next': 0}
    rows = ipo if isinstance(ipo, list) else list(ipo.values())
    return {'today': today, 'open': sum(str(r.get('data6') or '') >= today for r in rows),
            'next': sum(str(r.get('data18') or '') >= today for r in rows)}


def yen(v, sign=True):
    v = round(v)
    s = f'{abs(v):,}円'
    return ('+' if v > 0 else '−' if v < 0 else '±') + s if sign else s


def man(v):
    """148000 → 14.8万円"""
    x = round(v / 1000) / 10
    return (f'{x:.1f}'.rstrip('0').rstrip('.')) + '万円'


def facts(s=None):
    """Geminiに渡す「使ってよい数字」の文と、文に出してよい数字の一覧"""
    s = s or stats()
    lines, nums = [], []

    def add(text, vals=()):
        lines.append(text)
        for v in vals:
            v = abs(v)
            nums.extend([round(v * 1000) / 1000, round(v)])
            if v >= 10000:
                nums.extend([round(v / 10000) * 10000, round(v / 1000) * 1000])
            elif v >= 1000:
                nums.append(round(v / 100) * 100)

    I, B = s['ipo'], s['bunbai']
    sel, non = I['sel'], I['non']
    add(f"【IPO・KABU DROPで選んだ株の結果】{I['period']}に上場した{I['n']}社を、KABU DROPの予想で「申し込む」と選んだ{sel['n']}社と、"
        f"選ばなかった{non['n']}社に分けた。100株ずつ当たって上場した日の最初の値段（初値）で売った場合（手数料・税金は除く）："
        f"選んだ{sel['n']}社は{sel['up']}社が上がり、合計{yen(sel['sum'])}。選ばなかった{non['n']}社で上がったのは{non['up']}社だけ、合計{yen(non['sum'])}",
        [I['n'], sel['n'], sel['up'], sel['sum'], non['n'], non['up'], non['sum']])
    for r in I['rows']:
        if not r['pick']:
            continue
        add(f"【IPOの実例・選んだ株】{_day(r['date'])}に上場した1社：100株を{yen(r['cost'], False)}（{man(r['cost'])}）で買えて、"
            f"上場した日の初値で売ると{yen(r['sold'], False)}（{man(r['sold'])}）。{yen(r['gain'])}。"
            f"同じ{man(r['cost'])}を大手銀行の普通預金（年0.5%、税引前）に1年置くと{yen(r['cost'] * 0.005)}",
            [r['cost'], r['sold'], r['gain'], r['cost'] * 0.005])
    worst = min((r for r in I['rows'] if r['pick']), key=lambda r: r['gain'], default=None)
    if worst and worst['gain'] < 0:
        add(f"【IPOの実例・選んだのに下がった株】{_day(worst['date'])}に上場した1社は{yen(worst['gain'])}（上場した日に下がることもある）", [worst['gain']])
    add('【IPOの決まり】抽選に外れたら、申し込んだお金はそのまま戻る（減らない）。当たった人だけが公開価格で買う。多くは100株が1単元', [100])
    if B['n']:
        add(f"【分売の結果】{B['period']}にKABU DROPで記録した分売（すでに上場している株を、前の日より少し安く買える日）は{B['n']}回。"
            f"100株ずつ買えて（申し込んでも買えない日もある）、その日の最初の値段で売った場合：得{B['win']}回（{yen(B['win_sum'])}）、損{B['lose']}回（{yen(B['lose_sum'])}）、"
            f"同じ{B['same']}回、全部続けると合計{yen(B['sum'])}。1回の平均{yen(B['avg'])}（約{yen(round(B['avg'] / 100) * 100)}）。"
            f"1回に使うお金は平均約{round(B['avg_cost'] / 10000)}万円。いちばん大きい損は1回{yen(B['max_loss'])}",
            [B['n'], B['win'], B['win_sum'], B['lose'], B['lose_sum'], B['same'], B['sum'], B['avg'], B['avg_cost'],
             round(B['avg_cost'] / 10000), B['max_loss']])
        best = sorted(B['rows'], key=lambda r: -r['gain'])[:4]
        for r in best:
            add(f"【分売の実例】{_day(r['date'])}の分売：100株を{yen(r['cost'], False)}（{man(r['cost'])}）で買えて、"
                f"その日の最初の値段で売ると{yen(r['sold'], False)}（{man(r['sold'])}）。{yen(r['gain'])}。"
                f"同じ{man(r['cost'])}を大手銀行の普通預金（年0.5%、税引前）に1年置くと{yen(r['cost'] * 0.005)}",
                [r['cost'], r['sold'], r['gain'], r['cost'] * 0.005])
    # 銀行と比べる（同じお金を1年。大手銀行の普通預金 年0.5%、税引前）
    c = I['rows'] and max((r for r in I['rows'] if r['pick']), key=lambda r: r['gain'])
    if c:
        add(f"【銀行と比べる】{man(c['cost'])}を大手銀行の普通預金（年0.5%、2026年12月時点、税引前）に1年置くと{yen(c['cost'] * 0.005)}",
            [c['cost'], c['cost'] * 0.005, 0.5])
    U = s['upcoming']
    add(f"【これから】{U['today']}の時点で、抽選の申し込みがまだ締め切られていないIPOは{U['open']}社、これから上場するIPOは{U['next']}社",
        [U['open'], U['next']])
    add('【決まった数字】証券口座を作るのは0円。そのIPOを扱っている証券会社の口座の数だけ申し込める', [0])
    add('【決まった数字】普通の口座（特定口座の源泉徴収あり）では、株の利益に約2割（20.315%）の税金。2万円のプラスなら約4,000円', [20.315, 20000, 4000, 2])
    add('【本人の体験】IPOの抽選は10社以上の証券口座で申し込んでいる（外れる方がずっと多い）', [10])
    seen = []
    for v in nums:
        if v not in seen:
            seen.append(v)
    return {'today': U['today'], 'lines': lines, 'nums': seen,
            'summary': {'ipo_period': I['period'], 'sel': sel, 'non': non, 'bunbai_period': B['period'], 'bunbai_n': B['n'],
                        'bunbai_sum': B['sum'], 'bunbai_avg': B['avg']}}


if __name__ == '__main__':
    f = facts()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fp:
        json.dump(f, fp, ensure_ascii=False, indent=1)
    if '-v' in sys.argv:
        print('\n'.join(f['lines']))

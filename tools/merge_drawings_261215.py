"""図面の枠をまとめる（2026-12-15 本人指示・一度だけ）。同じ図が 2 つの枠にあると片方だけ古くなるので、1 つの枠の版の履歴にする。
- 平面図: スタディ（plan_sheet）の版と、v13m の PDF の 1 ページ目を、申請の平面図（app_plan）の前の版に。拡大（plan_1F / plan_2F）は消す（同じ図の切り出し）
- 立面図: v13m の PDF の 2 ページ目を app_elev の前の版に
- 展開図: v13m の PDF の 3〜18 ページを tenkai の前の版に
- 建具表: 文字の建具リスト（fittings）を app_fittings の前の版に
- 「その他」の v13m の PDF（drawings_pdf）は上に振り分けたので消す。工房の断面スタディは断面図のまとまりへ（organize_drawings.py）
画像のファイルは消さない（元の img/<slot>/ を版から指す）
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
m = json.load(open(MAN, encoding='utf-8'))
S = {s['id']: s for s in m['slots']}


def merge(target, olds):
    """olds: 前の版（dict）のリスト。日付順に target の版の前へ並べ、v を付け直す"""
    t = S[target]
    vs = sorted(olds, key=lambda v: v['date']) + t['versions']
    for i, v in enumerate(vs, 1):
        v['v'] = i
    t['versions'] = vs
    print(target, len(vs), 'versions')


dp = S['drawings_pdf']['versions'][-1]
pages = dp['pages']
base = dict(date=dp['date'], source='drawings_pdf', orig=dp.get('orig', ''), pdf=dp.get('pdf'), type='image')
merge('app_plan', [dict(v, pages=[v['file']]) for v in S['plan_sheet']['versions']] +
      [dict(base, note='v13m（平面・立面・展開図の PDF の平面図）', file=pages[0], thumb=dp.get('thumb'), pages=[pages[0]])])
merge('app_elev', [dict(base, note='v13m（平面・立面・展開図の PDF の立面図）', file=pages[1], pages=[pages[1]])])
merge('tenkai', [dict(base, note='v13m（2 階を一室にする前）', file=pages[2], pages=pages[2:])])
merge('app_fittings', [dict(v, note=(v.get('note') or '') + '（文字の建具リスト）') for v in S['fittings']['versions']])
drop = {'plan_sheet', 'plan_1F', 'plan_2F', 'fittings', 'drawings_pdf'}
m['slots'] = [s for s in m['slots'] if s['id'] not in drop]
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('dropped', sorted(drop))

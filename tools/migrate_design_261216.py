"""今ある版に、設計データの台帳の版の印（design）を付ける（2026-12-16、1 回だけ）。日付で前史の版、2 階の照明のスタディは案ごと、12/16 のそれ以外は本線 第 1 版"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
DAY = {'2026-12-12': '1bf6e4cc', '2026-12-13': 'f7c5cfe8', '2026-12-14': 'c554640a', '2026-12-15': 'b03af06c', '2026-12-16': 'a021f479'}
SP = {('cmp_2f_light', 1): '4738f16a', ('cmp_2f_light2', 1): '4738f16a', ('cmp_2f_light', 2): '14c89483', ('cmp_2f_light', 3): '3a41b3b7',
      ('cmp_2f_light', 4): '5ebc5e32', ('cmp_2f_cove_section', 1): '5ebc5e32', ('cmp_2f_light', 5): '4a8019a2', ('cmp_2f_light', 6): '40061660', ('cmp_2f_light', 7): '40061660'}
m = json.load(open(MAN, encoding='utf-8')); n = 0
for s in m['slots']:
    for v in s['versions']:
        if v.get('design'):
            continue
        v['design'] = SP.get((s['id'], v['v'])) or DAY.get(v['date']) or ('1bf6e4cc' if v['date'] < '2026-12-12' else 'a021f479'); n += 1
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('marked', n)

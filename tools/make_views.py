"""パースのカメラ（sl_edit/rh13/shots_night.json の cam = [x, y, 高さ, 見る先 x, 見る先 y, レンズ mm, シフト y]、家ローカル m）
→ 3D ビューワーの視点プリセット assets/views.json。glTF は (x, 高さ, -y)。
uv run --no-project python tools/make_views.py
"""
import json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = r'C:\Users\toshiki_mini\Documents\gh-codify\_scratch\sl_edit\rh13\shots_night.json'
GROUPS = [('外観', ('X',)), ('LDK・吹抜', ('N14', 'N1', 'N6', 'F1', 'N12', 'N10', 'N8')), ('キッチン・ダイニング', ('N7', 'N2')),
          ('小さがり', ('N11', 'N16', 'N17', 'N3')), ('2階', ('N4', 'N13', 'F2', 'N9'))]
shots = json.load(open(SRC, encoding='utf-8'))
out = []
for g, keys in GROUPS:
    for k in keys:
        for s in shots:
            code = s['name'].split('_')[0]
            if (k == 'X' and code.startswith('X')) or code == k:
                cx, cy, cz, tx, ty, lens, shift = s['cam']
                label = re.sub(r'^[A-Z]\d+_(夜_)?', '', s['name']).replace('_', ' ')
                out.append(dict(id=code, group=g, label=label, pos=[cx, cz, -cy], target=[tx, cz, -ty], lens=lens, shift=shift))
json.dump(dict(source='shots_night.json', views=out), open(os.path.join(ROOT, 'assets', 'views.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'views')

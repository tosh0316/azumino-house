"""3D ビューワーの視点プリセット assets/views.json を、定点（azumino-design\\config\\views.json の外観・内観）から作る（2026-12-16〜）。
cam = [x, y, 高さ, 見る先 x, 見る先 y, レンズ mm, シフト y]（家ローカル m）→ glTF は (x, 高さ, -y)。
uv run --no-project python tools/make_views.py
"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(os.path.dirname(ROOT), 'azumino-design', 'config', 'views.json')
out = []
for i, v in enumerate(json.load(open(SRC, encoding='utf-8'))['views'], 1):
    if v['kind'] not in ('ext', 'int'):
        continue
    cx, cy, cz, tx, ty, lens, shift = v['cam']
    out.append(dict(id=v['id'], group=v['group'], label=f"{i:02d} {v['name']}", pos=[cx, cz, -cy], target=[tx, cz, -ty], lens=lens, shift=shift))
json.dump(dict(source='azumino-design/config/views.json（定点）', views=out), open(os.path.join(ROOT, 'assets', 'views.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'views')

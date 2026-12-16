"""解析の冷房 CFD を 1 トピック（1 つの枠 cfd_cooling）にまとめる（2026-12-16 本人「解析 1 回をワンセット＝1 トピックとして PDF で」）
- v1: 最初の比較（2F の候補 C2・C5 の 4 ケース）の図と表を 1 つの PDF にしたもの
- v2: 冷房 CFD レポート（1F A・B × 2F Y6 の下がり壁）
- 前の枠 cfd_cool_v26 / cfd_cool_v26_table / cfd_cool_v27_report は manifest から外す（画像ファイルは消さない）
"""
import json
import os
import subprocess

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F26 = r'C:\Users\toshiki_mini\Documents\thermal-sim\runs\cfd_thermal_v26\figures'
PDF26 = os.path.join(F26, '冷房CFD_最初の比較_v26.pdf')
ims = [Image.open(os.path.join(F26, n)).convert('RGB') for n in ('cooling_v26_compare.png', 'cooling_v26_table.png')]
ims[0].save(PDF26, save_all=True, append_images=ims[1:], resolution=110)
print('pdf', PDF26)

MAN = os.path.join(ROOT, 'manifest.json')
m = json.load(open(MAN, encoding='utf-8'))
old = {s['id']: s for s in m['slots'] if s['id'] in ('cfd_cool_v26', 'cfd_cool_v26_table', 'cfd_cool_v27_report')}
m['slots'] = [s for s in m['slots'] if s['id'] not in old and s['id'] != 'cfd_cooling']
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('外した枠', list(old))

env = dict(os.environ, PYTHONIOENCODING='utf-8')
P = ['uv', 'run', '--no-project', '--with', 'pillow', '--with', 'pymupdf', 'python', os.path.join(ROOT, 'tools', 'publish.py'), 'add', 'cfd_cooling']
r1 = subprocess.run(P + [PDF26, '--tab', '解析', '--group', '冷房（エアコンの位置）', '--view', '冷房 CFD（エアコンの位置）', '--design', 'a021f479',
                    '--note', '最初の比較: 1F A（下がり壁→東）・B（北の壁→南）× 2F C2（子ども部屋の西の壁→東）・C5（Y6 の壁の北面→北）の 4 ケース。図と比較表'],
                   capture_output=True, text=True, encoding='utf-8', env=env)
print(r1.stdout.strip()[-200:], r1.stderr.strip()[-300:])
r2 = subprocess.run(P + [r'C:\Users\toshiki_mini\Documents\thermal-sim\runs\cfd_thermal_v27\figures\冷房CFDレポート_v27.pdf', '--design', 'a021f479',
                         '--note', 'レポート: 2F は Y6 の下がり壁（X5〜X6・X6Y6 に柱）から南向き、1F A・B（ルーバー水平）を比較。結論・場所ごとの早見表・案ごとの図（◎△×を書き込み）・前提'],
                   capture_output=True, text=True, encoding='utf-8', env=env)
print(r2.stdout.strip()[-200:], r2.stderr.strip()[-300:])

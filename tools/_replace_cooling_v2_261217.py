"""冷房 CFD の枠 cfd_cooling の v2 を、構成を直したレポート（概要＝解析の概要→結果の概要、案ごと＝条件→図→読み取り）に差し替える（2026-12-17）"""
import json
import os
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
TS = r'C:\Users\toshiki_mini\Documents\thermal-sim\runs'
m = json.load(open(MAN, encoding='utf-8'))
s = next(x for x in m['slots'] if x['id'] == 'cfd_cooling')
v1, v2 = s['versions'][0], s['versions'][1]
m['slots'] = [x for x in m['slots'] if x['id'] != 'cfd_cooling']
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
env = dict(os.environ, PYTHONIOENCODING='utf-8')
ADD = ['uv', 'run', '--no-project', '--with', 'pillow', '--with', 'pymupdf', 'python', os.path.join(ROOT, 'tools', 'publish.py'), 'add', 'cfd_cooling']
for f, v, first in ((os.path.join(TS, 'cfd_thermal_v26', 'figures', '冷房CFD_最初の比較_v26_縦.pdf'), v1, True),
                    (os.path.join(TS, 'cfd_thermal_v27', 'figures', '冷房CFDレポート_v27.pdf'), v2, False)):
    a = ADD + [f, '--note', v['note'], '--date', v['date'], '--design', v.get('design', 'auto')]
    if first:
        a += ['--tab', s['tab'], '--group', s['group'], '--view', s['view'], '--order', str(s.get('order', 999))]
    r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', env=env)
    print(r.stdout.strip()[-120:], r.stderr.strip()[-200:] if r.returncode else '')

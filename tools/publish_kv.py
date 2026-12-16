"""定点（azumino-design\\config\\views.json）の画像を検討ボードの枠 kvNN_day / kvNN_night に載せる。
uv run --no-project --with pillow --with pymupdf python publish_kv.py <render_kv の出力フォルダ> [--note "..."] [--design auto|study/<slug>]
- 枠がまだなければ作る（tab パース・group＝定点のまとまり・view＝定点の名前・variant 昼／夜）。
  そのとき、カメラがまったく同じ昔の枠（SEED）の版を、その定点の前の版として取り込む（画像はそのまま参照）
- フォルダの <id>_day.png / <id>_night.png を add（版の印は台帳のいまの版）
"""
import argparse
import copy
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
VIEWS = json.load(open(os.path.join(os.path.dirname(ROOT), 'azumino-design', 'config', 'views.json'), encoding='utf-8'))['views']
SEED = {   # 定点と同じカメラで描いた昔の枠（2026-12-16 に照合）
    ('kv01', 'day'): 'ext_sw_day', ('kv02', 'day'): 'ext_n_porch_day',
    ('kv04', 'day'): 'day_I1', ('kv04', 'night'): 'night_N1', ('kv05', 'night'): 'night_N6', ('kv06', 'night'): 'night_N14',
    ('kv07', 'night'): 'night_F1', ('kv08', 'night'): 'night_N12', ('kv09', 'night'): 'night_N7',
    ('kv10', 'day'): 'day_I2', ('kv10', 'night'): 'night_N2', ('kv11', 'night'): 'night_N11',
    ('kv12', 'day'): 'day_I3', ('kv12', 'night'): 'night_N3', ('kv13', 'night'): 'night_N8', ('kv14', 'day'): 'day_I5',
    ('kv15', 'day'): 'day_D1', ('kv16', 'day'): 'day_I4', ('kv16', 'night'): 'night_N4', ('kv17', 'night'): 'night_N18', ('kv18', 'night'): 'night_N9',
}
VN = {'day': '昼', 'night': '夜'}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dir'); ap.add_argument('--note', default='定点'); ap.add_argument('--design', default='auto')
    a = ap.parse_args()
    m = json.load(open(MAN, encoding='utf-8'))
    have = {s['id']: s for s in m['slots']}
    made = 0
    for i, v in enumerate(VIEWS):
        if v['kind'] == 'kobo':
            continue
        for var in ('day', 'night'):
            sid = f"{v['id']}_{var}"
            if sid in have:
                continue
            s = dict(id=sid, title=v['name'], cat=v['group'], order=i, versions=[], tab='パース', group=v['group'], view=v['name'], variant=VN[var])
            src = have.get(SEED.get((v['id'], var)))
            if src:
                for n, ver in enumerate(src['versions'], 1):
                    x = copy.deepcopy(ver); x['v'] = n; x['from_slot'] = src['id']; s['versions'].append(x)
            m['slots'].append(s); have[sid] = s; made += 1
    json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('新しい定点の枠', made)
    wj = os.path.join(a.dir, '_when.json')
    when = json.load(open(wj, encoding='utf-8')) if os.path.exists(wj) else None   # render_kv が書く（昼の季節・時刻）
    for v in VIEWS:
        for var in ('day', 'night'):
            f = os.path.join(a.dir, f"{v['id']}_{var}.png")
            if os.path.exists(f):
                extra = ['--when', when['label']] if (var == 'day' and when) else []
                r = subprocess.run(['uv', 'run', '--no-project', '--with', 'pillow', '--with', 'pymupdf', 'python', os.path.join(ROOT, 'tools', 'publish.py'), 'add',
                                    f"{v['id']}_{var}", f, '--note', a.note, '--design', a.design] + extra, capture_output=True, text=True, encoding='utf-8',
                                   env=dict(os.environ, PYTHONIOENCODING='utf-8'))
                print((r.stdout.strip().splitlines() or [''])[-1], r.stderr.strip()[-200:] if r.returncode else '')


if __name__ == '__main__':
    main()

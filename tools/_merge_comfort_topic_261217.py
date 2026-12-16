"""解析の「体感温度（CFD）」10 枠（5 つの時刻・条件 × 平面／断面）を 1 トピック（枠 cfd_comfort）の PDF にまとめる（2026-12-17 本人「やって」）
- 表紙（何の解析か・条件の一覧・見方）＋ 各ページの上に「条件 — 平面／断面」の見出しを付けた 10 ページ
- 元の枠 cfd_0_plan〜cfd_4_sec は manifest から外す（画像ファイルは消さない。コメントは付いていなかった）
- 版の印は 12/12 の前史（1bf6e4cc）。v24（もみ殻断熱・エアコン③・版築の蓄熱壁）の解析
"""
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
OUTD = r'C:\Users\toshiki_mini\Documents\thermal-sim\runs\cfd_thermal_v24\figures'
PDF = os.path.join(OUTD, '体感温度CFD_v24_まとめ.pdf')
F = 'C:/Windows/Fonts/YuGothM.ttc'; FB = 'C:/Windows/Fonts/YuGothB.ttc'
COND = [   # 枠の番号, 見出し, 説明
    (0, '冬 6時', '朝晩 2 回焚き（朝焚く前の余熱）＋夜は 1F の窓に障子・2F にロールスクリーン＋地中を通した給気'),
    (1, '冬 8時', '朝晩 2 回焚き（朝 6〜8 時に焚いた直後）＋障子・ロールスクリーン＋地中を通した給気'),
    (2, '冬 18時', '朝晩 2 回焚き（夕方 16 時から 2 時間焚いたところ）'),
    (3, '夏 14時', '冷房（2F のエアコン①＋LDK の③）・窓閉め'),
    (4, '中間期 14時', '窓を開けて南風 2 m/s・空調なし'),
]
INK, SUB = (38, 45, 53), (92, 104, 115)

m = json.load(open(MAN, encoding='utf-8'))
by = {s['id']: s for s in m['slots']}
pages = []
W = 2400
# 表紙
cov = Image.new('RGB', (W, int(W * 0.707)), 'white'); d = ImageDraw.Draw(cov)
d.text((120, 110), '安曇野の家　体感温度のシミュレーション（CFD・v24）', font=ImageFont.truetype(FB, 64), fill=INK)
d.text((120, 210), '2026-12-12　もみ殻断熱・暖炉まわりに版築 30cm の蓄熱壁・エアコン③（LDK）を足した形（v24）で、5 つの時刻・条件を計算', font=ImageFont.truetype(F, 34), fill=SUB)
y = 330
d.text((120, y), 'このまとめの中身', font=ImageFont.truetype(FB, 44), fill=INK); y += 80
for i, (n, h, t) in enumerate(COND):
    d.text((150, y), f'{h}', font=ImageFont.truetype(FB, 38), fill=INK)
    d.text((400, y + 6), f'p.{2 + i * 2}–{3 + i * 2}', font=ImageFont.truetype(F, 28), fill=SUB)
    d.text((560, y + 2), t, font=ImageFont.truetype(F, 34), fill=INK); y += 70
y += 40
d.text((120, y), '見方', font=ImageFont.truetype(FB, 44), fill=INK); y += 80
for t in ('体感温度＝空気の温度に、まわりの壁・床・窓・暖炉からの放射（ほてりや冷え）を合わせた、人が感じる温度（作用温度）',
          '色は体感温度（緑が快適 20〜27℃、青いほど寒い・赤いほど暑い）。矢印は風（灰色の細線・長いほど強い）',
          '平面は 1 階の足元・1 階の床から 1.1m・2 階の床から 1.1m、断面は家を縦に切った温度の分布',
          '仕様の比べ合わせ（相対比較）のための計算で、温度そのものを正確に当てるものではありません'):
    d.text((150, y), '・' + t, font=ImageFont.truetype(F, 34), fill=INK); y += 62
pages.append(cov)
for n, h, t in COND:
    for kind, lab in (('plan', '平面'), ('sec', '断面')):
        im = Image.open(os.path.join(ROOT, 'img', f'cfd_{n}_{kind}', '2026-12-12_v1.png')).convert('RGB')   # 元の枠の画像（ファイルは残してある）
        k = W / im.width; im = im.resize((W, int(im.height * k)))
        head = 130
        pg = Image.new('RGB', (W, im.height + head), 'white'); dd = ImageDraw.Draw(pg)
        dd.text((60, 28), f'{h}　—　{lab}', font=ImageFont.truetype(FB, 52), fill=INK)
        dd.text((60 + 60 * (len(h) + len(lab)) + 160, 44), t, font=ImageFont.truetype(F, 32), fill=SUB)
        pg.paste(im, (0, head))
        pages.append(pg)
pages[0].save(PDF, save_all=True, append_images=pages[1:], resolution=150)
print('pdf', PDF, len(pages), 'pages')

old = [f'cfd_{n}_{k}' for n in range(5) for k in ('plan', 'sec')]
m['slots'] = [s for s in m['slots'] if s['id'] not in old and s['id'] != 'cfd_comfort']
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
r = subprocess.run(['uv', 'run', '--no-project', '--with', 'pillow', '--with', 'pymupdf', 'python', os.path.join(ROOT, 'tools', 'publish.py'), 'add', 'cfd_comfort', PDF,
                    '--tab', '解析', '--group', '体感温度（CFD）', '--view', '体感温度 CFD（冬・夏・中間期）', '--order', '65', '--date', '2026-12-12', '--design', '1bf6e4cc',
                    '--note', 'v24（もみ殻断熱・版築の蓄熱壁・エアコン③）。冬 6時・8時・18時（朝晩 2 回焚きなど）・夏 14時（冷房）・中間期 14時（窓開け）の平面と断面'],
                   capture_output=True, text=True, encoding='utf-8', env=dict(os.environ, PYTHONIOENCODING='utf-8'))
print(r.stdout.strip()[-200:], r.stderr.strip()[-200:] if r.returncode else '')

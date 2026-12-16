"""解析の PDF を A4 縦に作り直して、検討ボードの版を差し替える（2026-12-17 本人「横向きは見づらい・紙を縦に」）
- 冷房 v1（最初の比較）: 図と比較表を 1 枚の縦のページに
- 冷房 v2: report_cooling_v27_portrait.py で作った縦のレポート（先に作ってある）
- 体感温度: 表紙＋条件ごとに 1 ページ（上に平面・下に断面）
枠 cfd_cooling・cfd_comfort を作り直す（同じ版・同じ説明・同じ版の印。中身の向きだけ変える）
"""
import json
import os
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
TS = r'C:\Users\toshiki_mini\Documents\thermal-sim\runs'
F, FB = 'C:/Windows/Fonts/YuGothM.ttc', 'C:/Windows/Fonts/YuGothB.ttc'
INK, SUB = (38, 45, 53), (92, 104, 115)
PW, PH, M = 1654, 2339, 70          # A4 縦 200dpi・余白


def page():
    return Image.new('RGB', (PW, PH), 'white')


def fit(im, w, h):
    k = min(w / im.width, h / im.height)
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)


def wrap(d, text, font, width):
    out, line = [], ''
    for ch in text:
        if d.textlength(line + ch, font=font) > width:
            out.append(line); line = ch
        else:
            line += ch
    return out + [line]


def text_block(d, x, y, text, size, bold=False, color=INK, width=PW - 2 * M, lh=1.5):
    f = ImageFont.truetype(FB if bold else F, size)
    for ln in wrap(d, text, f, width):
        d.text((x, y), ln, font=f, fill=color); y += int(size * lh)
    return y


# ---- 冷房 v1（最初の比較）
F26 = os.path.join(TS, 'cfd_thermal_v26', 'figures')
p = page(); d = ImageDraw.Draw(p)
y = text_block(d, M, M, '冷房 CFD　最初の比較（4 ケース）', 46, True)
y = text_block(d, M, y + 4, '1 階 A（ダイニングの下がり壁 → 東）・B（玄関と WIC の間の壁 → 南）× 2 階 C2（子ども部屋の西の壁 → 東）・C5（Y6 の壁の北面 → 北）。夏 7/24 14 時・窓閉め・吹出し 16℃。色＝温度（26℃ が白）・矢印＝気流', 24, color=SUB)
fig = fit(Image.open(os.path.join(F26, 'cooling_v26_compare.png')).convert('RGB'), PW - 2 * M, 1450)
p.paste(fig, (M, y + 20)); y += 20 + fig.height
tab = fit(Image.open(os.path.join(F26, 'cooling_v26_table.png')).convert('RGB'), PW - 2 * M, PH - y - M - 20)
p.paste(tab, (M, y + 20))
PDF26 = os.path.join(F26, '冷房CFD_最初の比較_v26_縦.pdf'); p.save(PDF26, resolution=200)
print('pdf', PDF26)

# ---- 体感温度
COND = [(0, '冬 6時', '朝晩 2 回焚き（朝焚く前の余熱）＋夜は 1F の窓に障子・2F にロールスクリーン＋地中を通した給気'),
        (1, '冬 8時', '朝晩 2 回焚き（朝 6〜8 時に焚いた直後）＋障子・ロールスクリーン＋地中を通した給気'),
        (2, '冬 18時', '朝晩 2 回焚き（夕方 16 時から 2 時間焚いたところ）'),
        (3, '夏 14時', '冷房（2F のエアコン①＋LDK の③）・窓閉め'),
        (4, '中間期 14時', '窓を開けて南風 2 m/s・空調なし')]
pages = []
p = page(); d = ImageDraw.Draw(p)
y = text_block(d, M, M, '安曇野の家　体感温度のシミュレーション（CFD・v24）', 50, True)
y = text_block(d, M, y + 6, '2026-12-12　もみ殻断熱・暖炉まわりに版築 30cm の蓄熱壁・エアコン③（LDK）を足した形（v24）で、5 つの時刻・条件を計算', 26, color=SUB)
y = text_block(d, M, y + 40, 'このまとめの中身', 36, True)
for i, (n, h, t) in enumerate(COND):
    y = text_block(d, M + 20, y + 10, f'{h}（{i + 2} ページ）', 30, True)
    y = text_block(d, M + 60, y, t, 27, width=PW - 2 * M - 60)
y = text_block(d, M, y + 40, '見方', 36, True)
for t in ('体感温度＝空気の温度に、まわりの壁・床・窓・暖炉からの放射（ほてりや冷え）を合わせた、人が感じる温度（作用温度）',
          '色は体感温度（緑が快適 20〜27℃、青いほど寒い・赤いほど暑い）。矢印は風（灰色の細線・長いほど強い）',
          '各ページの上は平面（1 階の足元・1 階の床から 1.1m・2 階の床から 1.1m）、下は家を縦に切った断面',
          '仕様の比べ合わせ（相対比較）のための計算で、温度そのものを正確に当てるものではありません',
          'この計算は 12/12 の形（2 階が個室に分かれていた頃）。今の形で計算し直したら、このトピックに新しい版を足します'):
    y = text_block(d, M + 20, y + 8, '・' + t, 27, width=PW - 2 * M - 20)
pages.append(p)
for n, h, t in COND:
    p = page(); d = ImageDraw.Draw(p)
    y = text_block(d, M, M, h, 46, True)
    y = text_block(d, M, y + 2, t, 26, color=SUB)
    pl = fit(Image.open(os.path.join(ROOT, 'img', f'cfd_{n}_plan', '2026-12-12_v1.png')).convert('RGB'), PW - 2 * M, 800)
    p.paste(pl, (M, y + 20)); y += 20 + pl.height
    se = fit(Image.open(os.path.join(ROOT, 'img', f'cfd_{n}_sec', '2026-12-12_v1.png')).convert('RGB'), PW - 2 * M, PH - y - M - 20)
    p.paste(se, ((PW - se.width) // 2, y + 20))
    pages.append(p)
PDFC = os.path.join(TS, 'cfd_thermal_v24', 'figures', '体感温度CFD_v24_まとめ_縦.pdf')
pages[0].save(PDFC, save_all=True, append_images=pages[1:], resolution=200)
print('pdf', PDFC, len(pages))

# ---- 枠を作り直す
m = json.load(open(MAN, encoding='utf-8'))
keep = {s['id']: s for s in m['slots'] if s['id'] in ('cfd_cooling', 'cfd_comfort')}
m['slots'] = [s for s in m['slots'] if s['id'] not in keep]
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
env = dict(os.environ, PYTHONIOENCODING='utf-8')
ADD = ['uv', 'run', '--no-project', '--with', 'pillow', '--with', 'pymupdf', 'python', os.path.join(ROOT, 'tools', 'publish.py'), 'add']
REP = os.path.join(TS, 'cfd_thermal_v27', 'figures', '冷房CFDレポート_v27.pdf')
plan = [('cfd_cooling', PDF26, 0), ('cfd_cooling', REP, 1), ('cfd_comfort', PDFC, 0)]
for sid, f, i in plan:
    s = keep[sid]; v = s['versions'][i]
    a = ADD + [sid, f, '--note', v['note'], '--date', v['date'], '--design', v.get('design', 'auto')]
    if i == 0:
        a += ['--tab', s['tab'], '--group', s['group'], '--view', s['view'], '--order', str(s.get('order', 999))]
    r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', env=env)
    print(r.stdout.strip()[-120:], r.stderr.strip()[-200:] if r.returncode else '')

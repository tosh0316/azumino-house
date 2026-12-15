"""図面タブの並びを申請図の順にする（2026-12-15 本人指示）。
表紙・概要 → 各種計算・表 → 配置図 → 平面図 → 立面図 → 断面図 → 展開図 → 建具表 → 構造 → 設備（電気 → 空調・換気 → 給排水・ガス）。同じ図は 1 つの枠にまとめ、前のものは版の履歴（merge_drawings_261215.py）。
近い図は近くに（敷地は配置図の後、矩計は断面図の後、器具リストはその設備の後）。図面タブはファイルごとに全ページを下へ続けて見せる（app.js の docTabs）。
新しい図面の枠を足すときは、ここの PLACE に (まとまり, 並び, 見出し) を足して回す: uv run --no-project python tools/organize_drawings.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
GROUPS = ['表紙・概要', '各種計算・表', '配置図', '平面図', '立面図', '断面図', '展開図', '建具表', '構造', '電気設備', '空調・換気設備', '給排水・ガス設備']
PLACE = {  # slot: (まとまり, 並び, 見出し)
    'app_cover': ('表紙・概要', 1, '表紙・図面リスト'),
    'app_overview': ('表紙・概要', 2, '計画概要・案内図'),
    'app_area': ('各種計算・表', 1, '求積図'),
    'app_light': ('各種計算・表', 2, '採光・換気計算書'),
    'app_finish': ('各種計算・表', 3, '仕上表'),
    'app_site': ('配置図', 1, '配置図'),
    'site': ('配置図', 2, '敷地（北を上に）'),
    'app_plan': ('平面図', 1, '平面図'),
    'app_elev': ('立面図', 1, '立面図'),
    'app_section': ('断面図', 1, '断面図'),
    'kanabakari_wall': ('断面図', 2, '矩計 面構成（壁）'),
    'kanabakari_roof': ('断面図', 3, '矩計 面構成（屋根・床）'),
    'kobo_section': ('断面図', 4, '工房 短手断面スタディ'),
    'tenkai': ('展開図', 1, '展開図'),
    'app_fittings': ('建具表', 1, '建具表'),
    'struct_walls': ('構造', 1, '耐力壁配置図'),
    'struct_calc': ('構造', 2, '壁量計算表'),
    'elec_light': ('電気設備', 1, '照明器具配置図'),
    'elec_wiring': ('電気設備', 2, '照明・スイッチ・コンセント配線図'),
    'equip_1': ('電気設備', 3, '設備器具リスト 照明 1'),
    'equip_2': ('電気設備', 4, '設備器具リスト 照明 2'),
    'equip_3': ('電気設備', 5, '設備器具リスト スイッチ・コンセント 1'),
    'equip_4': ('電気設備', 6, '設備器具リスト スイッチ・コンセント 2'),
    'mech_hvac': ('空調・換気設備', 1, '空調・換気設備図'),
    'equip_5': ('空調・換気設備', 2, '設備器具リスト 換気・空調・その他'),
    'equip_6': ('空調・換気設備', 3, '設備器具リスト 換気・空調・その他 2'),
    'plumb_site': ('給排水・ガス設備', 1, '給排水・ガス 敷地全体図（P-00）'),
    'plumb': ('給排水・ガス設備', 2, '給排水衛生・ガス設備図（母屋 P-01）'),
}

m = json.load(open(MAN, encoding='utf-8'))
m['docTabs'] = ['図面']
left = []
for s in m['slots']:
    if s.get('tab') != '図面':
        continue
    if s['id'] in PLACE:
        g, o, v = PLACE[s['id']]
        s.update(group=g, order=o, view=v, title=v, variant='')
    else:
        left.append(s['id'])
# GROUPS にないまとまり（他の作業で足された枠）は消さずに最後へ残す
extra = []
for s in m['slots']:
    if s.get('tab') == '図面' and s.get('group') and s['group'] not in GROUPS and s['group'] not in extra:
        extra.append(s['group'])
m.setdefault('groups', {})['図面'] = GROUPS + extra
json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok', '置き場所の決まっていない枠:', left, '残したまとまり:', extra)

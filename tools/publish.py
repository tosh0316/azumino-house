"""安曇野の家 検討ボード（GitHub Pages）への公開とコメントの読み書き。
使い方（どのチャットからでも同じ）:
  uv run --no-project --with pillow --with pymupdf python publish.py add <slot> <file> [--tab パース|図面|解析|資料 --group 部屋など --view 画角 --variant 昼|夜|季節] [--title T] [--note N] [--date YYYY-MM-DD] [--when "10月15日 14:00"（昼のパースの季節・時刻）]
  uv run --no-project --with pillow --with pymupdf python publish.py push "<コミットメッセージ>"
  uv run --no-project python publish.py list                  # 枠（slot）と最新の版
  uv run --no-project python publish.py comments [--all]      # 奥さんのコメント（未対応のみ／全部）
  uv run --no-project python publish.py reply <comment_id> "<返信>"   # Claude からの返信（ページに出る）
  uv run --no-project python publish.py resolve <comment_id> [--status 変更済み|検討中|却下|未対応|非表示]   # 既定 変更済み
  uv run --no-project python publish.py mark <slot> <v> <commit>   # 版の印（設計データの台帳のコミット）を付け直す
版の印: add するとき、設計データの台帳（Documents\azumino-design、tools/design.py）のいまの版（本線 第 n 版／スタディの案）を自動で付ける（--design none で付けない、--design <commit> で指定）。
  正本に台帳にない変更があると、台帳が自動で版を足してから付ける。push のとき台帳の流れを design.json に書き出す。
slot は「同じ画角・同じ時間帯／季節・同じ図面」の枠。新しい版を add すると、その枠の最新になり、古い版は履歴に残る。
ページの並び: タブ（--tab）→ まとまり（--group: 外観・LDK・吹抜・小さがり…／平面図・照明・電気…）→ 画角（--view）→ 切り替え（--variant: 昼・夜・季節）。
同じ画角の昼と夜は view を同じにして variant を変える（別の slot）。既存の並びは tools/organize.py と manifest.json の groups を参照。
カテゴリ（--cat）: 外観 / 内観（昼） / 内観（夜） / 図面 / 照明・電気 / 申請 / 温熱 / 工房 / 動画 / その他
"""
import sys, os, json, shutil, datetime, argparse, subprocess, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
CFG = os.path.join(ROOT, 'config.js')
TOKEN_FILE = os.path.join(os.path.expanduser('~'), '.azumino_review_token')
CATS = ['外観', '内観（昼）', '内観（夜）', '図面', '照明・電気', '申請', '温熱', '工房', '動画', 'その他']
IMG = ('.png', '.jpg', '.jpeg', '.webp')
DESIGN = os.path.join(os.path.dirname(ROOT), 'azumino-design', 'tools', 'design.py')


def design(*args):
    """設計データの台帳（design.py）を呼ぶ。無ければ None"""
    if not os.path.exists(DESIGN):
        return None
    r = subprocess.run(['uv', 'run', '--no-project', 'python', DESIGN, *args], capture_output=True, text=True, encoding='utf-8',
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    if r.stderr.strip():
        print(r.stderr.strip()[-300:])
    return r.stdout.strip() if r.returncode == 0 else None


def load():
    if os.path.exists(MAN):
        return json.load(open(MAN, encoding='utf-8'))
    return dict(title='安曇野の家 検討ボード', updated='', cats=CATS, slots=[])


def save(m):
    m['updated'] = datetime.datetime.now().isoformat(timespec='minutes')
    json.dump(m, open(MAN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def endpoint():
    s = open(CFG, encoding='utf-8').read()
    import re
    u = re.search(r"ENDPOINT\s*=\s*'([^']*)'", s).group(1)
    if not u:
        sys.exit('コメント用の ENDPOINT が config.js に未設定（Apps Script の公開 URL を入れる）')
    return u


def thumb(src, dst, w=900):
    from PIL import Image
    im = Image.open(src); im = im.convert('RGB') if im.mode not in ('RGB', 'L') else im
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(dst, quality=85)


def big(src, dst, w=3600):
    """図面などの大きい PNG は 3600px に縮めて置く（文字は読める）。それ以下はそのまま"""
    from PIL import Image
    im = Image.open(src)
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        im.save(dst, optimize=True)
    else:
        shutil.copy2(src, dst)


def pdf_pages(pdf, d, base, slot, dpi=150):
    """PDF の全ページを画像に（図面タブはページを続けて見せる）。1 ページ目は _p.png、2 ページ目から _p2.png…"""
    import fitz
    doc = fitz.open(pdf); out = []
    for i, pg in enumerate(doc):
        name = f'{base}_p.png' if i == 0 else f'{base}_p{i + 1}.png'
        pg.get_pixmap(dpi=dpi).save(os.path.join(d, name))
        out.append(f'img/{slot}/{name}')
    doc.close()
    return out


def migrate_pages():
    """PDF のある最新の版に pages（全ページの画像）がなければ作る"""
    m = load(); n = 0
    for s in m['slots']:
        v = s['versions'][-1]
        if v.get('pdf') and not v.get('pages') and os.path.exists(os.path.join(ROOT, v['pdf'])):
            d = os.path.join(ROOT, 'img', s['id']); base = os.path.basename(v['pdf'])[:-4]
            v['pages'] = pdf_pages(os.path.join(ROOT, v['pdf']), d, base, s['id']); v['file'] = v['pages'][0]; n += 1
            print(s['id'], len(v['pages']), 'pages')
    save(m)
    print('migrated', n)


def add(a):
    m = load()
    s = next((x for x in m['slots'] if x['id'] == a.slot), None)
    if s is None:
        if not (a.tab and a.group and a.view):
            sys.exit(f'新しい枠 {a.slot}: --tab --group --view（と必要なら --variant）が要る')
        s = dict(id=a.slot, title=a.title or a.view, cat=a.cat or a.group, order=a.order if a.order is not None else 999, versions=[])
        m['slots'].append(s)
    else:
        if a.title: s['title'] = a.title
        if a.cat: s['cat'] = a.cat
    for k in ('tab', 'group', 'view', 'variant'):
        if getattr(a, k, None) is not None:
            s[k] = getattr(a, k)
    if s.get('tab') and s.get('group'):
        g = m.setdefault('groups', {}).setdefault(s['tab'], [])
        if s['group'] not in g:
            g.append(s['group'])
        if a.order is not None: s['order'] = a.order
    v = len(s['versions']) + 1
    date = a.date or datetime.date.today().isoformat()
    ext = os.path.splitext(a.file)[1].lower()
    d = os.path.join(ROOT, 'img', a.slot); os.makedirs(d, exist_ok=True)
    base = f'{date}_v{v}'
    ver = dict(v=v, date=date, note=a.note or '', source=a.source or '', orig=os.path.basename(a.file))
    if a.when:                                   # 昼のパースの季節・時刻（例: 10月15日 14:00）
        ver['when'] = a.when
    if ext in IMG:
        big(a.file, os.path.join(d, base + ext)); thumb(a.file, os.path.join(d, base + '_t.jpg'))
        ver.update(file=f'img/{a.slot}/{base}{ext}', thumb=f'img/{a.slot}/{base}_t.jpg', type='image')
    elif ext == '.pdf':
        shutil.copy2(a.file, os.path.join(d, base + '.pdf'))
        pages = pdf_pages(a.file, d, base, a.slot)
        thumb(os.path.join(ROOT, pages[0]), os.path.join(d, base + '_t.jpg'))
        ver.update(file=pages[0], pages=pages, pdf=f'img/{a.slot}/{base}.pdf', thumb=f'img/{a.slot}/{base}_t.jpg', type='image')
    elif ext in ('.mp4', '.webm'):
        shutil.copy2(a.file, os.path.join(d, base + ext))
        ver.update(file=f'img/{a.slot}/{base}{ext}', type='video')
        if a.poster:
            thumb(a.poster, os.path.join(d, base + '_t.jpg')); ver['thumb'] = f'img/{a.slot}/{base}_t.jpg'
    else:
        sys.exit('対応していない形式: ' + ext)
    if (a.design or 'auto') == 'auto':
        out = design('label', '--json')
        if out:
            j = json.loads(out.splitlines()[-1]); ver['design'] = j['commit']; print('版の印:', j['label'], j['commit'])
    elif a.design.startswith(('study/', 'main')):
        ver['design'] = design('rev', a.design); print('版の印:', a.design, ver['design'])
    elif a.design != 'none':
        ver['design'] = a.design[:8]
    s['versions'].append(ver)
    save(m)
    print(f'{a.slot} v{v} {date} ← {os.path.basename(a.file)}')


def push(msg):
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'make_share.py')], cwd=ROOT)   # 共有用ページも作り直す
    if design('export', os.path.join(ROOT, 'design.json')) is None and os.path.exists(DESIGN):
        print('design.json を書き出せなかった（台帳を確認）')
    for c in (['git', 'add', '-A'], ['git', 'commit', '-m', msg], ['git', 'push']):
        r = subprocess.run(c, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        print(' '.join(c[:2]), r.returncode, (r.stdout + r.stderr).strip()[-300:])


def comments(all_=False):
    with urllib.request.urlopen(endpoint() + '?t=' + str(datetime.datetime.now().timestamp())) as r:
        rows = json.loads(r.read().decode('utf-8'))
    m = load(); title = {s['id']: f"{s.get('group')} {s.get('view')} {s.get('variant') or ''}" for s in m['slots']}; title['general'] = '全体'
    replied = {r['reply_to'] for r in rows if r.get('kind') == 'reply'}
    for r in rows:
        if r.get('kind') != 'comment':
            continue
        st = '変更済み' if r.get('status') == '対応済' else (r.get('status') or '未対応')
        if st == '非表示' or (not all_ and st not in ('未対応', '検討中')):
            continue
        print(f"[{r['id']}] 【{st}】 {r['ts'][:16]} {r.get('name') or ''} → {title.get(r['slot'], r['slot'])}（{r['slot']} v{r.get('version', '')}）\n    {r['text']}")
        for x in rows:
            if x.get('kind') == 'reply' and x.get('reply_to') == r['id']:
                print(f"    ↳ {x.get('name')}: {x['text']}")


def post(payload):
    tok = open(TOKEN_FILE, encoding='utf-8').read().strip()
    data = json.dumps(dict(payload, token=tok)).encode('utf-8')
    req = urllib.request.Request(endpoint(), data=data, headers={'Content-Type': 'text/plain;charset=utf-8'}, method='POST')
    with urllib.request.urlopen(req) as r:
        print(r.read().decode('utf-8')[:300])


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    p = sp.add_parser('add'); p.add_argument('slot'); p.add_argument('file'); p.add_argument('--title'); p.add_argument('--cat'); p.add_argument('--note')
    p.add_argument('--date'); p.add_argument('--source'); p.add_argument('--order', type=int); p.add_argument('--poster')
    p.add_argument('--tab'); p.add_argument('--group'); p.add_argument('--view'); p.add_argument('--variant'); p.add_argument('--design', default='auto'); p.add_argument('--when')
    p = sp.add_parser('mark'); p.add_argument('slot'); p.add_argument('v', type=int); p.add_argument('commit')
    p = sp.add_parser('push'); p.add_argument('msg', nargs='?', default='検討ボードを更新')
    sp.add_parser('list')
    sp.add_parser('pages')
    p = sp.add_parser('comments'); p.add_argument('--all', action='store_true')
    p = sp.add_parser('reply'); p.add_argument('id'); p.add_argument('text'); p.add_argument('--name', default='Claude')
    p = sp.add_parser('resolve'); p.add_argument('id'); p.add_argument('--status', default='変更済み')
    a = ap.parse_args()
    if a.cmd == 'add':
        add(a)
    elif a.cmd == 'push':
        push(a.msg)
    elif a.cmd == 'list':
        for s in sorted(load()['slots'], key=lambda s: (s.get('tab', ''), s.get('group', ''), s.get('order', 999))):
            v = s['versions'][-1]; print(f"{s.get('tab')}/{s.get('group')}/{s.get('view')} [{s.get('variant') or '-'}]  {s['id']}  v{v['v']} {v['date']} {v.get('design', '')}")
    elif a.cmd == 'mark':
        m = load(); s = next(x for x in m['slots'] if x['id'] == a.slot); v = next(x for x in s['versions'] if x['v'] == a.v)
        v['design'] = a.commit[:8]; save(m); print(a.slot, 'v', a.v, '→', a.commit[:8])
    elif a.cmd == 'pages':
        migrate_pages()
    elif a.cmd == 'comments':
        comments(a.all)
    elif a.cmd == 'reply':
        post(dict(kind='reply', reply_to=a.id, name=a.name, text=a.text))
    elif a.cmd == 'resolve':
        post(dict(kind='status', id=a.id, status=a.status))
    else:
        ap.print_help()


if __name__ == '__main__':
    main()

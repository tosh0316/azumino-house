"""安曇野の家 検討ボード（GitHub Pages）への公開とコメントの読み書き。
使い方（どのチャットからでも同じ）:
  uv run --no-project --with pillow --with pymupdf python publish.py add <slot> <file> [--title T] [--cat C] [--note N] [--date YYYY-MM-DD] [--source S] [--order K]
  uv run --no-project --with pillow --with pymupdf python publish.py push "<コミットメッセージ>"
  uv run --no-project python publish.py list                  # 枠（slot）と最新の版
  uv run --no-project python publish.py comments [--all]      # 奥さんのコメント（未対応のみ／全部）
  uv run --no-project python publish.py reply <comment_id> "<返信>"   # Claude からの返信（ページに出る）
  uv run --no-project python publish.py resolve <comment_id> [--status 対応済]
slot は「同じ画角・同じ図面」の枠。新しい版を add すると、その枠の最新になり、古い版は履歴に残る。
カテゴリ（--cat）: 外観 / 内観（昼） / 内観（夜） / 図面 / 照明・電気 / 申請 / 温熱 / 工房 / 動画 / その他
"""
import sys, os, json, shutil, datetime, argparse, subprocess, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = os.path.join(ROOT, 'manifest.json')
CFG = os.path.join(ROOT, 'config.js')
TOKEN_FILE = os.path.join(os.path.expanduser('~'), '.azumino_review_token')
CATS = ['外観', '内観（昼）', '内観（夜）', '図面', '照明・電気', '申請', '温熱', '工房', '動画', 'その他']
IMG = ('.png', '.jpg', '.jpeg', '.webp')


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


def add(a):
    m = load()
    s = next((x for x in m['slots'] if x['id'] == a.slot), None)
    if s is None:
        if not a.title or not a.cat:
            sys.exit(f'新しい枠 {a.slot}: --title と --cat が要る')
        s = dict(id=a.slot, title=a.title, cat=a.cat, order=a.order if a.order is not None else 100, versions=[])
        m['slots'].append(s)
    else:
        if a.title: s['title'] = a.title
        if a.cat: s['cat'] = a.cat
        if a.order is not None: s['order'] = a.order
    if a.cat and a.cat not in m['cats']:
        m['cats'].append(a.cat)
    v = len(s['versions']) + 1
    date = a.date or datetime.date.today().isoformat()
    ext = os.path.splitext(a.file)[1].lower()
    d = os.path.join(ROOT, 'img', a.slot); os.makedirs(d, exist_ok=True)
    base = f'{date}_v{v}'
    ver = dict(v=v, date=date, note=a.note or '', source=a.source or '', orig=os.path.basename(a.file))
    if ext in IMG:
        big(a.file, os.path.join(d, base + ext)); thumb(a.file, os.path.join(d, base + '_t.jpg'))
        ver.update(file=f'img/{a.slot}/{base}{ext}', thumb=f'img/{a.slot}/{base}_t.jpg', type='image')
    elif ext == '.pdf':
        import fitz
        shutil.copy2(a.file, os.path.join(d, base + '.pdf'))
        doc = fitz.open(a.file); pv = os.path.join(d, base + '_p.png'); doc[0].get_pixmap(dpi=200).save(pv); doc.close()
        thumb(pv, os.path.join(d, base + '_t.jpg'))
        ver.update(file=f'img/{a.slot}/{base}_p.png', pdf=f'img/{a.slot}/{base}.pdf', thumb=f'img/{a.slot}/{base}_t.jpg', type='image')
    elif ext in ('.mp4', '.webm'):
        shutil.copy2(a.file, os.path.join(d, base + ext))
        ver.update(file=f'img/{a.slot}/{base}{ext}', type='video')
        if a.poster:
            thumb(a.poster, os.path.join(d, base + '_t.jpg')); ver['thumb'] = f'img/{a.slot}/{base}_t.jpg'
    else:
        sys.exit('対応していない形式: ' + ext)
    s['versions'].append(ver)
    save(m)
    print(f'{a.slot} v{v} {date} ← {os.path.basename(a.file)}')


def push(msg):
    for c in (['git', 'add', '-A'], ['git', 'commit', '-m', msg], ['git', 'push']):
        r = subprocess.run(c, cwd=ROOT, capture_output=True, text=True, encoding='utf-8')
        print(' '.join(c[:2]), r.returncode, (r.stdout + r.stderr).strip()[-300:])


def comments(all_=False):
    with urllib.request.urlopen(endpoint() + '?t=' + str(datetime.datetime.now().timestamp())) as r:
        rows = json.loads(r.read().decode('utf-8'))
    m = load(); title = {s['id']: s['title'] for s in m['slots']}; title['general'] = '全体'
    replied = {r['reply_to'] for r in rows if r.get('kind') == 'reply'}
    for r in rows:
        if r.get('kind') != 'comment':
            continue
        if not all_ and (r.get('status') or r['id'] in replied):
            continue
        print(f"[{r['id']}] {r['ts'][:16]} {r.get('name') or ''} → {title.get(r['slot'], r['slot'])}（{r['slot']} v{r.get('version', '')}）\n    {r['text']}")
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
    p = sp.add_parser('push'); p.add_argument('msg', nargs='?', default='検討ボードを更新')
    sp.add_parser('list')
    p = sp.add_parser('comments'); p.add_argument('--all', action='store_true')
    p = sp.add_parser('reply'); p.add_argument('id'); p.add_argument('text'); p.add_argument('--name', default='Claude')
    p = sp.add_parser('resolve'); p.add_argument('id'); p.add_argument('--status', default='対応済')
    a = ap.parse_args()
    if a.cmd == 'add':
        add(a)
    elif a.cmd == 'push':
        push(a.msg)
    elif a.cmd == 'list':
        for s in sorted(load()['slots'], key=lambda s: (s['cat'], s.get('order', 100))):
            v = s['versions'][-1]; print(f"{s['cat']:<8} {s['id']:<28} v{v['v']} {v['date']}  {s['title']}")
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

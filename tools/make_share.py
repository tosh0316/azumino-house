"""共有用ページ share.html を index.html から作る（2026-12-18 本人: 構造家など協力会社に見せる用。コメントなし）
コメント欄・最近のコメント・全体へのひとこと・呼びかけの一文を出さず、コメントも読み込まない（見せないだけ。アクセス制限ではない）。
publish.py push のたびに作り直す。
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
s = s.replace('<body>', '<body class="share">', 1)
s = s.replace('<script src="config.js"></script>', '<script>window.SHARE = true;</script>\n<script src="config.js"></script>', 1)
s = s.replace('href="viewer.html"', 'href="viewer.html?share=1"', 1)   # 3D から戻ると共有用へ
s = s.replace('<title>安曇野の家 — 検討ボード</title>', '<title>安曇野の家 — 図面・パース</title>', 1)
open(os.path.join(ROOT, 'share.html'), 'w', encoding='utf-8', newline='\n').write(s)
print('share.html')

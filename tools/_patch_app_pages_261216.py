"""図面以外のタブ（解析など）でも、PDF の版はカードの下に全ページの小さな見本を並べる（押すと拡大）。2026-12-16"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'app.js'); s = open(p, encoding='utf-8').read()
if "class=\"pgs\"" not in s:
    a = '    <div class="m"></div>\n    <div class="row1"><h3>${esc(V.view)}</h3>'
    assert s.count(a) == 1
    s = s.replace(a, '    <div class="m"></div><div class="pgs"></div>\n    <div class="row1"><h3>${esc(V.view)}</h3>')
    a = "    $('.links', el).innerHTML = v.pdf ? `<a class=\"mono\" href=\"${esc(v.pdf)}\" target=\"_blank\" rel=\"noopener\">PDF ↗</a>` : '';\n    $$('.hist figure', el).forEach(f => f.classList.toggle('on', +f.dataset.v === v.v));\n    const f = $('.cform', el); f.dataset.slot = s.id; f.dataset.v = v.v;\n    $('.thread', el).dataset.slot = s.id;\n    paintComments();\n  };\n  const pick"
    assert s.count(a) == 1, 'links'
    b = a.replace("    $$('.hist figure', el)", "    $('.pgs', el).innerHTML = (v.pages && v.pages.length > 1) ? v.pages.map((pp, i) => `<img class=\"pg pic\" loading=\"lazy\" src=\"${esc(pp)}\" data-full=\"${esc(pp)}\" alt=\"${i + 1} ページ\" title=\"${i + 1} ページ\">`).join('') : '';   // PDF は全ページの見本\n    $$('.hist figure', el)", 1)
    s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s)
p = os.path.join(ROOT, 'style.css'); s = open(p, encoding='utf-8').read()
if '.view .pgs' not in s:
    s += '.view .pgs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }\n.view .pgs img.pg { width: 92px; height: 65px; object-fit: cover; object-position: top; border: 1px solid #ddd; cursor: zoom-in; }\n'
    open(p, 'w', encoding='utf-8').write(s)
print('ok')

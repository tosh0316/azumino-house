"""検討ボードのパースタブを「定点＋版を選ぶ帯」に作り替える（2026-12-16、1 回だけ）
- 上に版を選ぶ帯（本線の版・スタディ）
- 定点（config/views.json → design.json の views）: 選んだ版で有効な 1 枚。その後の変更が写るときだけ「要更新」と理由
- スタディを選ぶと、そのスタディで描いた定点は差し替え（本線と比べる も）、下に「このスタディの検討画像」
- そのほかの画像は「すべての画像」にしまう（折りたたみ）。版の新旧での薄い表示はやめる（判定は定点だけ）
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'app.js'); s = open(p, encoding='utf-8').read()
if 'showPerse' in s:
    raise SystemExit('already')
R = []
# 版の新旧で薄くするのはやめる（ラベルだけ）
R.append(("""  return isStale(v) ? `<span class="dv old" title="いまは ${esc(DS.head.label)}">古い版 · ${esc(d.label)}</span>` : `<span class="dv ${d.study ? 'stu' : 'now'}">${esc(d.study ? shortLab(d.label) : d.label)}</span>`; };""",
          """  return `<span class="dv ${d.study ? 'stu' : (d.main === DS.head.index ? 'now' : 'old')}">${esc(d.study ? shortLab(d.label) : d.label)}</span>`; };
const KVSLOT = /^kv\\d\\d_(day|night)$/;
let SEL = null;                                   // パースタブで選んでいる版 { main: index } | { study: slug }"""))
R.append(("    el.classList.toggle('stale', isStale(v));\n", ""))
R.append(("""    const s = keepVers(s0, isMainVer); if (!s.versions.length) continue;   // スタディだけの枠は「スタディ」のページへ""",
          """    const s = keepVers(s0, isMainVer); if (!s.versions.length) continue;   // スタディだけの枠は「スタディ」のページへ
    if (KVSLOT.test(s.id)) { MAINS[s.id] = s; continue; }                 // 定点の枠は定点の欄だけに出す"""))
R.append(("""  if (tab === 'スタディ') return showStudies();""",
          """  if (tab === 'スタディ') return showStudies();
  if (tab === 'パース' && DS && DS.views) return showPerse(focusSlot);"""))
# 古い版の画角を隠す は無しに
R.append(("""    (DS && nst && !isDoc(tab) ? `<label class="hidest"><input type="checkbox" id="hidest"${localStorage.getItem('azumino_hidest') ? ' checked' : ''}> 古い版の画角を隠す <span class="mono">${nst}</span></label>` : '');""", "'';"))
R.append(("""      const vs = Object.values(VIEWS).filter(v => v.tab === tab && v.group === g).sort((a, b) => isDoc(tab) ? a.order - b.order : (viewStale(a) - viewStale(b)) || a.order - b.order);   // いまの版の画角を先に""",
          """      const vs = Object.values(VIEWS).filter(v => v.tab === tab && v.group === g).sort((a, b) => a.order - b.order);"""))
R.append(("""  document.body.classList.toggle('hide-stale', !!localStorage.getItem('azumino_hidest') && !SPECIAL.includes(tab));\n""", ""))
for a, b in R:
    assert s.count(a) == 1, a[:90]
    s = s.replace(a, b)

TAIL = r'''
// ================= パース: 定点（メイン画角）＋版を選ぶ帯 =================
const VAR = { day: '昼', night: '夜' };
const slotById = id => M.slots.find(x => x.id === id);
function studyOf(slug) { return DS.studies.find(x => x.slug === slug); }
function kvRender(kv, vk, sel) {
  // 選んだ版で見せる 1 枚と、その状態。本線: その版までに本線で描いた最新。スタディ: そのスタディで描いたものがあればそれ
  const sid = kv.slots[vk]; const s = sid && slotById(sid); if (!s) return { s: null };
  const K = sel.study ? studyOf(sel.study).base_index : sel.main;
  const mains = s.versions.filter(v => { const d = dinfo(v); return d && !d.study && d.main != null && d.main <= K; });
  const base = mains[mains.length - 1] || null;
  let why = [];
  if (base) {
    const R = dinfo(base).main;
    for (const im of DS.impacts || []) if (im.index > R && im.index <= K) { const w = im.views?.[kv.id]?.[vk]; if (w) why.push(`${DS.main[im.index].label}: ${w.join('・')}`); }
  }
  let stv = null;
  if (sel.study) { const cs = new Set(studyOf(sel.study).commits.map(c => c.commit)); const x = s.versions.filter(v => cs.has(v.design)); stv = x[x.length - 1] || null; }
  return { s, base, why, stv };
}
function kvStatus(r, sel) {
  if (!r.s || (!r.base && !r.stv)) return '<span class="ks none">まだ描いていません</span>';
  if (r.stv) return `<span class="ks stu">このスタディで描いた · ${esc(shortLab(dinfo(r.stv).label))}</span>`;
  const lab = dinfo(r.base)?.label || '';
  if (r.why.length) return `<span class="ks need">要更新</span> <span class="kw">${esc(lab)}で描画 → ${r.why.map(esc).join(' ／ ')}</span>`;
  const K = sel.study ? studyOf(sel.study).base_index : sel.main;
  const upto = DS.main[K]?.label || '';
  return `<span class="ks ok">有効</span> <span class="kw">${esc(lab)}で描画${lab !== upto ? ` · ${esc(upto)}まで写る変更なし` : ''}</span>`;
}

function showPerse(focusSlot) {
  SEL ||= { main: DS.head.index };
  const st = SEL.study ? studyOf(SEL.study) : null;
  $('#groups').innerHTML = '';
  const chips = DS.main.slice().reverse().map(m => `<button class="vc${!SEL.study && SEL.main === m.index ? ' on' : ''}${m.kind === 'legacy' ? ' leg' : ''}" data-main="${m.index}">${esc(m.label)}<span class="mono">${md(m.date)}</span>${m.index === DS.head.index ? '<i>いま</i>' : ''}</button>`).join('') +
    DS.studies.map(x => `<button class="vc stu${SEL.study === x.slug ? ' on' : ''}" data-study="${esc(x.slug)}">スタディ「${esc(x.title)}」<span class="mono">${esc(x.status)}</span></button>`).join('');
  const groups = [...new Set(DS.views.map(v => v.group))];
  const kvs = DS.views;
  const cmp = !!(st && localStorage.getItem('azumino_cmp'));
  const head = st
    ? `<div class="vnote">スタディ「${esc(st.title)}」（${esc(st.base_label)} から・${esc(st.status)}${st.merged_label ? ' → ' + esc(st.merged_label) : ''}）を見ています。このスタディで描いた定点は差し替え、それ以外は本線のままです。<label><input type="checkbox" id="cmpchk"${cmp ? ' checked' : ''}> 本線と比べる</label></div>`
    : `<div class="vnote">${esc(DS.main[SEL.main].label)}の定点です。描いたあとに写る変更がない画角は、前の版の画像のまま「有効」です。写る変更があったものだけ「要更新」になります。</div>`;
  $('#main').innerHTML = `<div class="vbar">${chips}</div>${head}` +
    groups.map(g => `<section class="grp kvg"><h2>${esc(g)}</h2><div class="kvgrid">${kvs.filter(v => v.group === g).map(v => kvHtml(v)).join('')}</div></section>`).join('') +
    (st ? studyExtraHtml(st) : '') +
    `<details class="allimgs" id="allimgs"><summary>すべての画像（定点のほかの画角・前の版）<span class="mono">${Object.values(VIEWS).filter(v => v.tab === 'パース' && !v.key.startsWith('study:')).length}</span></summary><div id="allbody"></div></details>`;
  $$('.vbar .vc').forEach(b => b.onclick = () => { SEL = b.dataset.study ? { study: b.dataset.study } : { main: +b.dataset.main }; showPerse(); });
  const cc = $('#cmpchk'); if (cc) cc.onchange = () => { cc.checked ? localStorage.setItem('azumino_cmp', '1') : localStorage.removeItem('azumino_cmp'); showPerse(); };
  $$('.kv').forEach(el => kvWire(el, cmp));
  if (st) $$('#stextra .view').forEach(el => wire(el));
  // すべての画像: 開いたときに今までの並び（まとまり → 画角）を作る
  const al = $('#allimgs');
  al.addEventListener('toggle', () => { if (al.open && !$('#allbody').innerHTML) { $('#allbody').innerHTML = allHtml(); $$('#allbody .view').forEach(el => wire(el)); paintComments(); } });
  if (focusSlot && !KVSLOT.test(focusSlot.id)) { al.open = true; setTimeout(() => focus(focusSlot.id), 80); }
  paintComments();
}

function kvHtml(v) {
  const n = String(DS.views.indexOf(v) + 1).padStart(2, '0');
  const vk = Object.keys(v.slots);
  return `<article class="kv" data-kv="${v.id}"><div class="m"></div>
    <div class="row1"><h3><span class="no mono">${n}</span>${esc(v.name)}</h3>${vk.length > 1 ? `<div class="vars">${vk.map(k => `<button data-var="${k}">${VAR[k]}</button>`).join('')}</div>` : ''}</div>
    <div class="kvst"></div><p class="note"></p>
    <details class="talk"><summary>ひとこと<span class="n"></span></summary><div class="thread"></div>
      <form class="cform"><input name="name" placeholder="名前" required><textarea name="text" rows="1" placeholder="この画角へのひとこと" required></textarea><input name="website" class="hp" tabindex="-1" autocomplete="off"><button>送る</button></form>
    </details></article>`;
}

function kvWire(el, cmp) {
  const v = DS.views.find(x => x.id === el.dataset.kv);
  let vk = localStorage.getItem('azumino_kvvar') === 'night' && v.slots.night ? 'night' : 'day';
  const img = (x, cap) => x ? `<figure class="kvimg"><img class="pic" loading="lazy" src="${esc(x.thumb || x.file)}" data-full="${esc(x.file)}" alt="${esc(v.name)}">${cap ? `<figcaption>${cap}</figcaption>` : ''}</figure>` : `<div class="kvnone">${cap ? cap + '：' : ''}まだ描いていません</div>`;
  const paint = () => {
    const r = kvRender(v, vk, SEL);
    $$('.vars button', el).forEach(b => b.classList.toggle('on', b.dataset.var === vk));
    const show_ = r.stv || r.base;
    $('.m', el).innerHTML = cmp && r.stv ? `<div class="cmp">${img(r.base, '本線')}${img(r.stv, 'スタディ')}</div>` : img(show_);
    $('.kvst', el).innerHTML = kvStatus(r, SEL);
    $('.note', el).textContent = show_?.note || '';
    el.classList.toggle('need', !r.stv && r.why?.length > 0);
    el.classList.toggle('isstu', !!r.stv);
    el.classList.toggle('dim', !!SEL.study && !r.stv);
    const f = $('.cform', el); f.dataset.slot = r.s?.id || ''; f.dataset.v = show_?.v || '';
    $('.thread', el).dataset.slot = r.s?.id || '';
    paintComments();
  };
  $$('.vars button', el).forEach(b => b.onclick = () => { vk = b.dataset.var; localStorage.setItem('azumino_kvvar', vk); $$('.kv').forEach(e => e._paint && e._var !== vk && (e._setVar(vk))); paint(); });
  el._setVar = k => { if (v.slots[k]) { vk = k; paint(); } };
  el._paint = paint;
  el.addEventListener('click', e => {
    const im = e.target.closest('img.pic'); if (!im) return;
    $('#lbimg').src = im.dataset.full; $('#lbopen').href = im.dataset.full; $('#lbcap').textContent = `${v.name}（${VAR[vk]}）`; $('#lb').hidden = false;
  });
  $('.cform', el).addEventListener('submit', send);
  paint();
}

function studyExtraHtml(st) {
  const cs = new Set(st.commits.map(c => c.commit));
  const vs = {};
  for (const s0 of M.slots) {
    if (KVSLOT.test(s0.id)) continue;
    const s = keepVers(s0, v => cs.has(v.design)); if (!s.versions.length) continue;
    const k = `study:${st.slug}|${s.tab}|${s.group}|${s.view}`;
    (vs[k] ||= { key: k, tab: s.tab, group: s.group, view: s.view, order: s.order ?? 999, slots: [] }).slots.push(s);
  }
  Object.assign(VIEWS, vs);
  return `<section class="grp" id="stextra"><h2>このスタディの検討画像<span class="n">${Object.keys(vs).length}</span></h2>
    <ol class="scommits">${st.commits.slice().reverse().map(c => `<li><span class="dv stu">${esc(shortLab(c.label))}</span> <span class="mono">${mdt(c.date)}</span> ${esc(c.subject)}</li>`).join('')}</ol>
    <div class="views">${Object.values(vs).sort((a, b) => a.order - b.order).map(viewHtml).join('') || '<p class="empty">定点のほかに描いた画像はありません</p>'}</div></section>`;
}

function allHtml() {
  const groups = (M.groups?.['パース'] || []).filter(g => Object.values(VIEWS).some(v => v.tab === 'パース' && v.group === g && !v.key.startsWith('study:')));
  return groups.map(g => {
    const vs = Object.values(VIEWS).filter(v => v.tab === 'パース' && v.group === g && !v.key.startsWith('study:')).sort((a, b) => a.order - b.order);
    return `<section class="grp"><h2>${esc(g)}<span class="n">${vs.length}</span></h2><div class="views">${vs.map(viewHtml).join('')}</div></section>`;
  }).join('');
}
main();
'''
assert s.rstrip().endswith('main();')
s = s.rstrip()[:-len('main();')] + TAIL.lstrip('\n')
open(p, 'w', encoding='utf-8').write(s)
print('app.js ok')

p = os.path.join(ROOT, 'style.css'); s = open(p, encoding='utf-8').read()
if '.kvgrid' not in s:
    s += r'''
/* ---- パース: 定点＋版を選ぶ帯（2026-12-16） ---- */
.vbar { display: flex; flex-wrap: wrap; gap: 6px; margin: 6px 0 10px; }
.vbar .vc { font: inherit; font-size: 12px; background: #fff; border: 1px solid #cfd3da; border-radius: 2px; padding: 4px 10px; cursor: pointer; color: #333; display: inline-flex; gap: 6px; align-items: baseline; }
.vbar .vc .mono { font-size: 10.5px; color: #888; }
.vbar .vc i { font-style: normal; font-size: 10px; color: #fff; background: #2f4a6b; padding: 0 4px; border-radius: 2px; }
.vbar .vc.leg { color: #888; }
.vbar .vc.stu { border-color: #c9a97a; color: #7a5a2f; }
.vbar .vc.on { background: #2f4a6b; border-color: #2f4a6b; color: #fff; }
.vbar .vc.on .mono { color: #d6dde8; }
.vbar .vc.stu.on { background: #7a5a2f; border-color: #7a5a2f; }
.vnote { font-size: 12.5px; color: #555; margin: 0 0 14px; max-width: 60em; }
.vnote label { margin-left: 10px; color: #7a5a2f; cursor: pointer; white-space: nowrap; }
.kvg h2 { font-size: 14px; }
.kvgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(330px, 1fr)); gap: 22px 20px; }
.kv .m img.pic, .kv .kvimg img { width: 100%; aspect-ratio: 3 / 2; object-fit: cover; display: block; background: #eee; cursor: zoom-in; }
.kv .kvimg { margin: 0; }
.kv .kvimg figcaption { font-size: 11px; color: #777; margin-top: 2px; }
.kv .cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 4px; }
.kv .kvnone { aspect-ratio: 3 / 2; background: #f0efec; color: #999; font-size: 12px; display: flex; align-items: center; justify-content: center; }
.kv .row1 { display: flex; justify-content: space-between; align-items: baseline; margin-top: 6px; }
.kv h3 { font-size: 14px; font-weight: 500; margin: 0; }
.kv h3 .no { font-size: 11px; color: #999; margin-right: 6px; }
.kv .kvst { font-size: 11.5px; color: #666; margin-top: 3px; line-height: 1.5; }
.kv .ks { display: inline-block; font-size: 11px; padding: 0 6px; border-radius: 2px; margin-right: 4px; }
.kv .ks.ok { background: #e7efe6; color: #3d6b3a; }
.kv .ks.need { background: #f6e3d6; color: #9a4a17; }
.kv .ks.stu { background: #f7f1e8; color: #7a5a2f; border: 1px solid #c9a97a; }
.kv .ks.none { background: #eee; color: #888; }
.kv .kw { color: #777; }
.kv.need .m { outline: 2px solid #e8b48f; outline-offset: -2px; }
.kv.isstu .m { outline: 2px solid #c9a97a; outline-offset: -2px; }
.kv.dim .m { opacity: .55; }
.kv .note { font-size: 12px; color: #666; margin: 2px 0 0; }
.allimgs { margin: 34px 0 10px; border-top: 1px solid #ddd; padding-top: 10px; }
.allimgs > summary { cursor: pointer; font-size: 14px; color: #444; }
.allimgs > summary .mono { font-size: 11px; color: #999; margin-left: 6px; }
'''
    open(p, 'w', encoding='utf-8').write(s)
print('css ok')

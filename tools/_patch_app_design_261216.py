"""検討ボードの画面に、設計データの台帳の版（本線・スタディ・履歴）を足す（2026-12-16、1 回だけ）"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, 'app.js'); s = open(p, encoding='utf-8').read()
if 'showHistory' in s:
    raise SystemExit('already')
R = []
R.append(("let M, VIEWS = {}, COMMENTS = [], TAB;\n",
"""let M, VIEWS = {}, COMMENTS = [], TAB, DS = null, MAINS = {};
// ---- 設計データの台帳（design.json）: 本線（採用した設計の流れ）とスタディ（試し）。画像の版 v.design はそのコミット
const SPECIAL = ['スタディ', '履歴'];
const dinfo = v => (DS && v && v.design && DS.commits[v.design]) ? { h: v.design, ...DS.commits[v.design] } : null;
const isMainVer = v => { const d = dinfo(v); return !d || !d.study; };             // 本線（前史を含む）で描いた版
const isStale = v => { const d = dinfo(v); return !!(DS && d && d.main != null && d.main < DS.head.index); };
const shortLab = l => String(l || '').replace(/^スタディ「[^」]*」/, '');
const dvHtml = v => { const d = dinfo(v); if (!d) return '';
  return isStale(v) ? `<span class="dv old" title="いまは ${esc(DS.head.label)}">古い版 · ${esc(d.label)}</span>` : `<span class="dv ${d.study ? 'stu' : 'now'}">${esc(d.study ? shortLab(d.label) : d.label)}</span>`; };
const keepVers = (s, f) => ({ ...s, versions: s.versions.filter(f) });
"""))
R.append(("  M = await (await fetch('manifest.json?' + Date.now())).json();\n",
"""  M = await (await fetch('manifest.json?' + Date.now())).json();
  try { DS = await (await fetch('design.json?' + Date.now())).json(); } catch (e) { DS = null; }
  if (DS) $('#dhead').innerHTML = `いまの設計 <b>${esc(DS.head.label)}</b> <span class="mono">${md(DS.main[DS.main.length - 1].date)}</span>`;
"""))
R.append(("  for (const s of M.slots) {\n    const k = `${s.tab}|${s.group}|${s.view}`;",
"""  for (const s0 of M.slots) {
    const s = keepVers(s0, isMainVer); if (!s.versions.length) continue;   // スタディだけの枠は「スタディ」のページへ
    MAINS[s.id] = s;
    const k = `${s.tab}|${s.group}|${s.view}`;"""))
R.append(("""  const tabs = M.tabs.filter(t => M.slots.some(s => s.tab === t));
  $('#tabs').innerHTML = tabs.map(t => `<button data-tab="${esc(t)}">${esc(t)}<span class="n">${Object.values(VIEWS).filter(v => v.tab === t).length}</span></button>`).join('');""",
"""  const tabs = M.tabs.filter(t => Object.values(MAINS).some(s => s.tab === t));
  if (DS) tabs.push(...SPECIAL);
  $('#tabs').innerHTML = tabs.map(t => `<button data-tab="${esc(t)}" class="${SPECIAL.includes(t) ? 'sp' : ''}">${esc(t)}<span class="n">${t === 'スタディ' ? DS.studies.length : t === '履歴' ? DS.main.length : Object.values(VIEWS).filter(v => v.tab === t).length}</span></button>`).join('');"""))
R.append(("  const slot = M.slots.find(s => s.id === h);\n  show(slot ? slot.tab : (tabs.includes(h) ? h : tabs[0]), slot);",
"""  const slot = MAINS[h];
  show(slot ? slot.tab : (tabs.includes(h) ? h : tabs[0]), slot);"""))
R.append(("function show(tab, focusSlot) {\n  TAB = tab;\n  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));\n",
"""function show(tab, focusSlot) {
  TAB = tab;
  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  document.body.classList.toggle('hide-stale', !!localStorage.getItem('azumino_hidest') && !SPECIAL.includes(tab));
  if (tab === 'スタディ') return showStudies();
  if (tab === '履歴') return showHistory();
"""))
R.append(("""  $('#groups').innerHTML = groups.map((g, i) => `<a href="#g${i}" data-g="${i}">${esc(g)}</a>`).join('');""",
"""  const nst = Object.values(VIEWS).filter(v => v.tab === tab && viewStale(v)).length;
  $('#groups').innerHTML = groups.map((g, i) => `<a href="#g${i}" data-g="${i}">${esc(g)}</a>`).join('') +
    (DS && nst && !isDoc(tab) ? `<label class="hidest"><input type="checkbox" id="hidest"${localStorage.getItem('azumino_hidest') ? ' checked' : ''}> 古い版の画角を隠す <span class="mono">${nst}</span></label>` : '');
  const hs = $('#hidest'); if (hs) hs.onchange = () => { hs.checked ? localStorage.setItem('azumino_hidest', '1') : localStorage.removeItem('azumino_hidest'); document.body.classList.toggle('hide-stale', hs.checked); };"""))
R.append(("  const vers = M.slots.filter(s => s.tab === tab).flatMap(s => s.versions.map(v => ({ s, v })));",
          "  const vers = Object.values(MAINS).filter(s => s.tab === tab).flatMap(s => s.versions.map(v => ({ s, v })));"))
R.append(("""${x.v.v > 1 ? '<span class="mono">v' + x.v.v + '</span>' : '新規'} ${esc(x.v.note)}</li>`""",
          """${x.v.v > 1 ? '<span class="mono">v' + x.v.v + '</span>' : '新規'} ${dvHtml(x.v)} ${esc(x.v.note)}</li>`"""))
R.append(("      const vs = Object.values(VIEWS).filter(v => v.tab === tab && v.group === g).sort((a, b) => a.order - b.order);",
          "      const vs = Object.values(VIEWS).filter(v => v.tab === tab && v.group === g).sort((a, b) => isDoc(tab) ? a.order - b.order : (viewStale(a) - viewStale(b)) || a.order - b.order);   // いまの版の画角を先に"))
R.append(("function focus(slotId) {\n  const s = M.slots.find(x => x.id === slotId); if (!s) return;",
          "function focus(slotId) {\n  const s = MAINS[slotId]; if (!s) return;"))
R.append(("function wireDoc(el) {\n  const s = M.slots.find(x => x.id === el.dataset.slot);",
          "function wireDoc(el) {\n  const s = MAINS[el.dataset.slot];"))
R.append(("    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${ps.length > 1 ? ' · ' + ps.length + 'ページ' : ''}${v === latest ? '' : ' · 以前の版'}`;",
          "    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${ps.length > 1 ? ' · ' + ps.length + 'ページ' : ''}${v === latest ? '' : ' · 以前の版'} ${dvHtml(v)}`;"))
R.append(("""    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${v === latest ? (s.versions.length > 1 ? ' · <span class="latest">最新</span>' : '') : ' · 以前の版'}`;""",
          """    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${v === latest ? (s.versions.length > 1 ? ' · <span class="latest">最新</span>' : '') : ' · 以前の版'} ${dvHtml(v)}`;
    el.classList.toggle('stale', isStale(v));"""))
R.append(("""    $('.hist', el).innerHTML = cur.versions.length > 1 ? cur.versions.slice().reverse().map(x => `<figure data-v="${x.v}"><img src="${esc(x.thumb || x.file)}" alt=""><figcaption>v${x.v} ${md(x.date)}</figcaption></figure>`).join('') : '';""",
          """    $('.hist', el).innerHTML = cur.versions.length > 1 ? cur.versions.slice().reverse().map(x => `<figure data-v="${x.v}" class="${isStale(x) ? 'old' : ''}"><img src="${esc(x.thumb || x.file)}" alt=""><figcaption>v${x.v} ${md(x.date)}${dinfo(x) ? '<br>' + esc(shortLab(dinfo(x).label)) : ''}</figcaption></figure>`).join('') : '';"""))
R.append(("  const s = M.slots.find(x => x.id === slotId);\n  if (s) history.replaceState(null, '', '#' + encodeURIComponent(s.id));",
"""  const s = MAINS[slotId];
  if (!s && M.slots.some(x => x.id === slotId)) {           // スタディだけの枠 → スタディのページ
    $('#inbox').hidden = true; show('スタディ');
    setTimeout(() => {
      const el = $$('.view').find(e => (VIEWS[e.dataset.key]?.slots || []).some(x => x.id === slotId)); if (!el) return;
      el._pick(slotId); const t = $('.talk', el); if (t) t.open = true;
      const c = document.getElementById('c-' + cid); (c || el).scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 350);
    return;
  }
  if (s) history.replaceState(null, '', '#' + encodeURIComponent(s.id));"""))
R.append(("function slotLabel(sid) {\n  if (sid === 'general') return '全体';\n  const s = M.slots.find(x => x.id === sid); if (!s) return sid;",
          "function slotLabel(sid) {\n  if (sid === 'general') return '全体';\n  const s = M.slots.find(x => x.id === sid); if (!s) return sid;\n  if (!MAINS[sid]) return `スタディ › ${s.view}`;"))
for a, b in R:
    assert s.count(a) == 1, a[:90]
    s = s.replace(a, b)

TAIL = r'''
function viewStale(V) {                     // どの切り替えも最新の版が古い → 古い版の画角
  return DS ? V.slots.every(s => isStale(s.versions[s.versions.length - 1])) : false;
}

// ---- スタディ（試し）のページ: スタディごとに、分けた元・案の流れ・その案で描いた図とパース
function showStudies() {
  const st = DS.studies;
  $('#groups').innerHTML = st.map((x, i) => `<a href="#g${i}" data-g="${i}">${esc(x.title)}</a>`).join('');
  $$('#groups a').forEach(a => a.onclick = e => { e.preventDefault(); document.getElementById('g' + a.dataset.g).scrollIntoView({ behavior: 'smooth' }); });
  $('#main').innerHTML = `<p class="lead">スタディは、本線（採用した設計）のある版から分けた試しです。OK になったら本線に採用して新しい版になります。見送りも消さずに残します。</p>` +
    st.map((x, i) => {
      const cs = new Set(x.commits.map(c => c.commit));
      const vs = {};
      for (const s0 of M.slots) {
        const s = keepVers(s0, v => cs.has(v.design)); if (!s.versions.length) continue;
        const k = `study:${x.slug}|${s.tab}|${s.group}|${s.view}`;
        (vs[k] ||= { key: k, tab: s.tab, group: s.group, view: s.view, order: s.order ?? 999, slots: [] }).slots.push(s);
      }
      Object.assign(VIEWS, vs);
      const stc = { '採用': 'adopt', '見送り': 'drop', '検討中': 'wip' }[x.status] || 'wip';
      return `<section class="grp study" id="g${i}"><h2>${esc(x.title)} <span class="sst sst-${stc}">${esc(x.status)}${x.merged_label ? ' → ' + esc(x.merged_label) : ''}</span></h2>
        <p class="sbase mono">${esc(x.base_label || '')} から · ${md(x.date0)}〜${md(x.date1)} · 案 ${x.commits.filter(c => !/の始まり$/.test(c.label)).length}</p>
        <ol class="scommits">${x.commits.slice().reverse().map(c => `<li><span class="dv stu">${esc(shortLab(c.label))}</span> <span class="mono">${mdt(c.date)}</span> ${esc(c.subject)}</li>`).join('')}</ol>
        <div class="views">${Object.values(vs).sort((a, b) => a.order - b.order).map(viewHtml).join('') || '<p class="empty">このスタディで描いた図・パースはまだありません</p>'}</div></section>`;
    }).join('');
  $$('.view').forEach(el => wire(el));
  paintComments();
}

// ---- 履歴: 本線の版（新しい順）と、スタディが分かれて採用・見送りになった流れ。行ごとにその版で描いた図・パース
function showHistory() {
  $('#groups').innerHTML = '';
  const rows = [];
  for (const m of DS.main) rows.push({ ...m, lane: 0, kind: m.kind === 'legacy' ? 'legacy' : 'main' });
  DS.studies.forEach((x, i) => x.commits.forEach(c => rows.push({ ...c, lane: i + 1, kind: 'study' })));
  rows.sort((a, b) => String(b.date).localeCompare(String(a.date)));
  const NL = DS.studies.length + 1, W = 18, X = l => 9 + l * W;
  const idx = h => rows.findIndex(r => r.commit === h);
  const span = DS.studies.map((x, i) => {
    const ids = x.commits.map(c => idx(c.commit));
    return { lane: i + 1, top: x.merged ? idx(x.merged) : Math.min(...ids), bot: x.base ? idx(x.base) : Math.max(...ids), merged: !!x.merged };
  });
  const imgs = h => M.slots.flatMap(s => s.versions.filter(v => v.design === h).map(v => ({ s, v })));
  $('#main').innerHTML = `<p class="lead">上ほど新しい版です。いちばん左の線が本線（採用した設計）、右に分かれた線がスタディ（試し）。各行に、その版で描いた図・パースを並べます。</p><ol class="hist-graph">` +
    rows.map((r, ri) => {
      let bars = '', svg = '';
      for (const L of [{ lane: 0, top: 0, bot: rows.length - 1 }, ...span]) {
        if (ri < L.top || ri > L.bot) continue;
        const x = X(L.lane), c = `l${L.lane % 4}`;
        if (L.lane && ri === L.top && L.merged) {       // 採用: スタディの線が下から本線の点へ合流
          bars += `<i class="bar ${c}" style="left:${x - 1}px;top:28px"></i>`;
          svg += `<path d="M${x} 28 C ${x} 18, ${X(0)} 20, ${X(0)} 14" class="${c}"/>`; continue;
        }
        if (L.lane && ri === L.bot) {                    // 分岐: 本線の点から上のスタディの線へ
          svg += `<path d="M${x} 0 C ${x} 10, ${X(0)} 8, ${X(0)} 14" class="${c}"/>`; continue;
        }
        const top = ri === L.top ? 14 : 0;
        bars += ri === L.bot ? `<i class="bar ${c}" style="left:${x - 1}px;top:0;height:14px;bottom:auto"></i>` : `<i class="bar ${c}" style="left:${x - 1}px;top:${top}px"></i>`;
      }
      svg += `<circle cx="${X(r.lane)}" cy="14" r="${r.kind === 'main' ? 6 : 4.5}" class="n-${r.kind} l${r.lane % 4}"/>`;
      const im = imgs(r.commit);
      const lab = r.kind === 'study' ? r.label : r.label;
      return `<li class="hrow k-${r.kind}"><div class="lanes" style="width:${NL * W + 6}px">${bars}<svg width="${NL * W + 6}" height="28">${svg}</svg></div>
        <div class="hb"><div class="ht"><span class="dv ${r.kind === 'study' ? 'stu' : r.kind === 'legacy' ? 'old' : 'now'}">${esc(lab)}</span> <span class="mono">${mdt(r.date)}</span>${r.commit === DS.head.commit ? ' <span class="dv cur">いまの設計</span>' : ''}</div>
        <div class="hs">${esc(r.subject)}</div>${r.body ? `<div class="hbody">${esc(r.body)}</div>` : ''}
        ${im.length ? `<div class="himgs">${im.slice(0, 12).map(x => `<figure data-full="${esc(x.v.file)}" data-cap="${esc(x.s.view)}"><img loading="lazy" src="${esc(x.v.thumb || x.v.file)}" alt=""><figcaption>${esc(x.s.view)}${x.s.variant ? '（' + esc(x.s.variant) + '）' : ''}</figcaption></figure>`).join('')}${im.length > 12 ? `<span class="more mono">ほか ${im.length - 12}</span>` : ''}</div>` : ''}</div></li>`;
    }).join('') + '</ol>';
  $$('.himgs figure').forEach(f => f.onclick = () => { $('#lbimg').src = f.dataset.full; $('#lbopen').href = f.dataset.full; $('#lbcap').textContent = f.dataset.cap; $('#lb').hidden = false; });
}
main();
'''
assert s.rstrip().endswith('main();')
s = s.rstrip()[:-len('main();')] + TAIL.lstrip('\n')
open(p, 'w', encoding='utf-8').write(s)
print('app.js ok')

p = os.path.join(ROOT, 'index.html'); s = open(p, encoding='utf-8').read()
a = '<p class="upd mono" id="upd"></p>'
if 'id="dhead"' not in s:
    assert s.count(a) == 1
    s = s.replace(a, '<p class="dhead" id="dhead"></p>' + a)
    open(p, 'w', encoding='utf-8').write(s)
print('index ok')

p = os.path.join(ROOT, 'style.css'); s = open(p, encoding='utf-8').read()
if '.dv{' not in s and '.dv {' not in s:
    s += r'''
/* ---- 設計データの台帳の版（2026-12-16）: 本線・スタディ・古い版、スタディと履歴のページ ---- */
.dhead { margin: 0 0 4px; font-size: 12px; color: var(--ink2, #4a5060); }
.dhead b { font-weight: 500; }
.dv { display: inline-block; font-size: 11px; line-height: 1.5; padding: 0 6px; border-radius: 2px; border: 1px solid currentColor; white-space: nowrap; vertical-align: 1px; }
.dv.now { color: #2f4a6b; background: #eef2f7; }
.dv.cur { color: #fff; background: #2f4a6b; border-color: #2f4a6b; }
.dv.stu { color: #7a5a2f; background: #f7f1e8; }
.dv.old { color: #8a8a8a; background: #f3f2ef; }
.view.stale .m { opacity: .5; filter: grayscale(.5); transition: opacity .2s; }
.view.stale:hover .m { opacity: .85; filter: none; }
body.hide-stale .view.stale { display: none; }
.hist figure.old img { opacity: .55; }
.hist figcaption { line-height: 1.3; }
.groups .hidest { margin-left: auto; font-size: 12px; color: #666; display: inline-flex; align-items: center; gap: 4px; cursor: pointer; white-space: nowrap; }
.tabs button.sp { color: #7a5a2f; }
.lead { font-size: 13px; color: #555; margin: 8px 0 18px; max-width: 46em; }
.study h2 .sst { font-size: 12px; font-weight: 400; margin-left: 8px; padding: 1px 8px; border-radius: 2px; vertical-align: 2px; }
.sst-adopt { background: #2f4a6b; color: #fff; }
.sst-wip { background: #f7f1e8; color: #7a5a2f; border: 1px solid #c9a97a; }
.sst-drop { background: #eee; color: #888; }
.sbase { font-size: 12px; color: #777; margin: 2px 0 6px; }
.scommits { list-style: none; padding: 0; margin: 0 0 14px; font-size: 13px; }
.scommits li { padding: 3px 0; border-bottom: 1px dotted #ddd; }
.scommits .mono { color: #888; font-size: 11px; margin: 0 6px; }
.hist-graph { list-style: none; padding: 0; margin: 0; }
.hrow { display: flex; gap: 10px; position: relative; }
.hrow .lanes { position: relative; flex: none; min-height: 44px; }
.hrow .lanes svg { position: absolute; top: 0; left: 0; overflow: visible; }
.hrow .bar { position: absolute; bottom: 0; width: 2px; background: #2f4a6b; }
.hrow .bar.l1, .hrow path.l1 { background: #b07a3a; stroke: #b07a3a; }
.hrow .bar.l2, .hrow path.l2 { background: #6b8f5a; stroke: #6b8f5a; }
.hrow .bar.l3, .hrow path.l3 { background: #8a5a8f; stroke: #8a5a8f; }
.hrow path { fill: none; stroke-width: 2; stroke: #2f4a6b; }
.hrow circle { stroke-width: 2; }
.hrow circle.n-main { fill: #2f4a6b; stroke: #2f4a6b; }
.hrow circle.n-legacy { fill: #fff; stroke: #9aa3ad; }
.hrow circle.n-study { fill: #fff; stroke: #b07a3a; }
.hrow .hb { flex: 1; padding: 4px 0 16px; min-width: 0; }
.hrow .ht { font-size: 12px; color: #777; }
.hrow .ht .mono { margin-left: 6px; }
.hrow .hs { font-size: 14px; margin-top: 3px; }
.hrow .hbody { font-size: 12px; color: #666; margin-top: 2px; white-space: pre-wrap; }
.hrow.k-study .hs { font-size: 13px; color: #5a4a3a; }
.himgs { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 8px; }
.himgs figure { margin: 0; width: 132px; cursor: zoom-in; }
.himgs img { width: 132px; height: 88px; object-fit: cover; display: block; border: 1px solid #e3e1dc; }
.himgs figcaption { font-size: 10.5px; color: #777; line-height: 1.3; margin-top: 2px; }
.himgs .more { align-self: center; font-size: 11px; color: #888; }
'''
    open(p, 'w', encoding='utf-8').write(s)
print('css ok')

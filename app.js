// 安曇野の家 検討ボード（cotomos VI）: タブ → まとまり（部屋など）→ 画角 → 切り替え（昼・夜・季節）→ 版の履歴。
// コメントは選んでいる切り替え（slot）と版に付く。保存先は Apps Script（Google スプレッドシート）
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const md = s => { const d = new Date(s); return isNaN(d) ? s : `${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`; };
const mdt = s => { const d = new Date(s); return isNaN(d) ? s : `${md(s)} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
let M, VIEWS = {}, COMMENTS = [], TAB, DS = null, MAINS = {};
// ---- 設計データの台帳（design.json）: 本線（採用した設計の流れ）とスタディ（試し）。画像の版 v.design はそのコミット
const SPECIAL = ['スタディ', '履歴'];
const dinfo = v => (DS && v && v.design && DS.commits[v.design]) ? { h: v.design, ...DS.commits[v.design] } : null;
const isMainVer = v => { const d = dinfo(v); return !d || !d.study; };             // 本線（前史を含む）で描いた版
const isStale = v => { const d = dinfo(v); return !!(DS && d && d.main != null && d.main < DS.head.index); };
const shortLab = l => String(l || '').replace(/^スタディ「[^」]*」/, '');
const dvHtml = v => { const d = dinfo(v); if (!d) return '';
  return `<span class="dv ${d.study ? 'stu' : (d.main === DS.head.index ? 'now' : 'old')}">${esc(d.study ? shortLab(d.label) : d.label)}</span>`; };
const KVSLOT = /^kv\d\d_(day|night)$/;
let SEL = null;                                   // パースタブで選んでいる版 { main: index } | { study: slug }
const keepVers = (s, f) => ({ ...s, versions: s.versions.filter(f) });

async function main() {
  M = await (await fetch('manifest.json?' + Date.now())).json();
  try { DS = await (await fetch('design.json?' + Date.now())).json(); } catch (e) { DS = null; }
  if (DS) $('#dhead').innerHTML = `いまの設計 <b>${esc(DS.head.label)}</b> <span class="mono">${md(DS.main[DS.main.length - 1].date)}</span>`;
  $('#upd').textContent = 'updated ' + mdt(M.updated);
  const vorder = M.variants || [];
  // 画角ごとにまとめる（同じ tab/group/view の slot が切り替え）
  for (const s0 of M.slots) {
    const s = keepVers(s0, isMainVer); if (!s.versions.length) continue;   // スタディだけの枠は「スタディ」のページへ
    if (KVSLOT.test(s.id)) { MAINS[s.id] = s; continue; }                 // 定点の枠は定点の欄だけに出す
    MAINS[s.id] = s;
    const k = `${s.tab}|${s.group}|${s.view}`;
    (VIEWS[k] ||= { key: k, tab: s.tab, group: s.group, view: s.view, order: s.order ?? 999, slots: [] }).slots.push(s);
    VIEWS[k].order = Math.min(VIEWS[k].order, s.order ?? 999);
  }
  for (const v of Object.values(VIEWS)) v.slots.sort((a, b) => vi(a) - vi(b));
  function vi(s) { const i = vorder.indexOf(s.variant); return i < 0 ? 50 : i; }
  const tabs = M.tabs.filter(t => Object.values(MAINS).some(s => s.tab === t));
  if (DS) tabs.push(...SPECIAL);
  $('#tabs').innerHTML = tabs.map(t => `<button data-tab="${esc(t)}" class="${SPECIAL.includes(t) ? 'sp' : ''}">${esc(t)}<span class="n">${t === 'スタディ' ? DS.studies.length : t === '履歴' ? DS.main.length : t === 'パース' && DS.views ? DS.views.length : Object.values(VIEWS).filter(v => v.tab === t).length}</span></button>`).join('');
  $$('#tabs button').forEach(b => b.onclick = () => { show(b.dataset.tab); history.replaceState(null, '', '#' + encodeURIComponent(b.dataset.tab)); window.scrollTo({ top: 0 }); });
  $$('.general .cform').forEach(f => f.addEventListener('submit', send));   // 全体へのひとこと（各図の欄は wire / wireDoc で付ける）
  const h = decodeURIComponent(location.hash.slice(1));
  const slot = MAINS[h];
  show(slot ? slot.tab : (tabs.includes(h) ? h : tabs[0]), slot);
  loadComments();
}

function show(tab, focusSlot) {
  TAB = tab;
  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  if (tab === 'スタディ') return showStudies();
  if (tab === 'パース' && DS && DS.views) return showPerse(focusSlot);
  if (tab === '履歴') return showHistory();
  const groups = (M.groups?.[tab] || []).filter(g => Object.values(VIEWS).some(v => v.tab === tab && v.group === g));
  const nst = Object.values(VIEWS).filter(v => v.tab === tab && viewStale(v)).length;
  $('#groups').innerHTML = groups.map((g, i) => `<a href="#g${i}" data-g="${i}">${esc(g)}</a>`).join('') +
'';
  const hs = $('#hidest'); if (hs) hs.onchange = () => { hs.checked ? localStorage.setItem('azumino_hidest', '1') : localStorage.removeItem('azumino_hidest'); document.body.classList.toggle('hide-stale', hs.checked); };
  $$('#groups a').forEach(a => a.onclick = e => { e.preventDefault(); document.getElementById('g' + a.dataset.g).scrollIntoView({ behavior: 'smooth' }); });
  // 最近の更新（このタブ・直近 3 日）
  const vers = Object.values(MAINS).filter(s => s.tab === tab).flatMap(s => s.versions.map(v => ({ s, v })));
  const last = vers.map(x => x.v.date).sort().pop() || '';
  const since = last ? new Date(new Date(last) - 2 * 864e5).toISOString().slice(0, 10) : '';
  const news = vers.filter(x => x.v.date >= since).sort((a, b) => (b.v.date + String(b.v.v).padStart(3, '0')).localeCompare(a.v.date + String(a.v.v).padStart(3, '0'))).slice(0, 14);
  $('#main').innerHTML = (news.length ? `<details class="recent"><summary>最近の更新 <span class="mono">${news.length}</span></summary><ul>` +
      news.map(x => `<li><span class="d mono">${md(x.v.date)}</span><a href="#${esc(x.s.id)}" data-slot="${esc(x.s.id)}">${esc(x.s.view)}${x.s.variant ? '（' + esc(x.s.variant) + '）' : ''}</a> ${x.v.v > 1 ? '<span class="mono">v' + x.v.v + '</span>' : '新規'} ${dvHtml(x.v)} ${esc(x.v.note)}</li>`).join('') + '</ul></details>' : '') +
    groups.map((g, i) => {
      const vs = Object.values(VIEWS).filter(v => v.tab === tab && v.group === g).sort((a, b) => a.order - b.order);
      if (isDoc(tab))   // 図面: 1 冊の PDF のように、ファイルごとの全ページを下へ続けて並べる
        return `<section class="grp doc" id="g${i}"><h2>${esc(g)}<span class="n">${vs.length}</span></h2>${vs.flatMap(v => v.slots).map(docHtml).join('')}</section>`;
      return `<section class="grp" id="g${i}"><h2>${esc(g)}<span class="n">${vs.length}</span></h2><div class="views">${vs.map(viewHtml).join('')}</div></section>`;
    }).join('');
  $$('.view').forEach(el => wire(el));
  $$('.file').forEach(el => wireDoc(el));
  $$('.recent a').forEach(a => a.onclick = e => { e.preventDefault(); focus(a.dataset.slot); });
  if (focusSlot) setTimeout(() => focus(focusSlot.id), 50);
  paintComments();
}

function focus(slotId) {
  const s = MAINS[slotId]; if (!s) return;
  const fe = $(`.file[data-slot="${CSS.escape(s.id)}"]`);
  if (fe) { fe.scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
  const el = $(`.view[data-key="${CSS.escape(`${s.tab}|${s.group}|${s.view}`)}"]`); if (!el) return;
  el._pick(s.id); el.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ---- 図面タブ: ファイル（slot）ごとに、見出し 1 行＋全ページの画像を下へ続ける ----
const isDoc = tab => (M.docTabs || ['図面']).includes(tab);
const pagesOf = v => v.pages || [v.file];

function docHtml(s) {
  return `<article class="file" data-slot="${esc(s.id)}">
    <div class="fhead"><h3>${esc(s.view)}${s.variant ? '（' + esc(s.variant) + '）' : ''}</h3><span class="meta mono"></span><span class="links"></span>
      <details class="talk"><summary>ひとこと<span class="n"></span></summary><div class="thread"></div>
        <form class="cform"><input name="name" placeholder="名前" required><textarea name="text" rows="1" placeholder="この図へのひとこと" required></textarea><input name="website" class="hp" tabindex="-1" autocomplete="off"><button>送る</button></form>
      </details></div>
    <p class="note"></p><div class="hist"></div><div class="pages"></div></article>`;
}

function wireDoc(el) {
  const s = MAINS[el.dataset.slot];
  const latest = s.versions[s.versions.length - 1];
  const setVer = v => {
    const ps = pagesOf(v);
    $('.pages', el).innerHTML = ps.map((p, i) => `<img class="page" loading="lazy" src="${esc(p)}" data-full="${esc(p)}" alt="${esc(s.view)} ${i + 1}">`).join('');
    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${ps.length > 1 ? ' · ' + ps.length + 'ページ' : ''}${v === latest ? '' : ' · 以前の版'} ${dvHtml(v)}`;
    $('.note', el).textContent = v.note || '';
    $('.links', el).innerHTML = v.pdf ? `<a class="mono" href="${esc(v.pdf)}" target="_blank" rel="noopener">PDF ↗</a>` : '';
    $$('.hist figure', el).forEach(f => f.classList.toggle('on', +f.dataset.v === v.v));
    const f = $('.cform', el); f.dataset.slot = s.id; f.dataset.v = v.v;
    $('.thread', el).dataset.slot = s.id;
    paintComments();
  };
  $('.hist', el).innerHTML = s.versions.length > 1 ? s.versions.slice().reverse().map(x => `<figure data-v="${x.v}"><img src="${esc(x.thumb || x.file)}" alt=""><figcaption>v${x.v} ${md(x.date)}</figcaption></figure>`).join('') : '';
  $$('.hist figure', el).forEach(f => f.onclick = () => setVer(s.versions.find(x => x.v === +f.dataset.v)));
  el.addEventListener('click', e => {
    const im = e.target.closest('img.page'); if (!im) return;
    $('#lbimg').src = im.dataset.full; $('#lbopen').href = im.dataset.full;
    $('#lbcap').textContent = s.view; $('#lb').hidden = false;
  });
  $('.cform', el).addEventListener('submit', send);
  setVer(latest);
}

function media(s, v) {
  return v.type === 'video'
    ? `<video class="pic" src="${esc(v.file)}" controls playsinline preload="metadata" ${v.thumb ? `poster="${esc(v.thumb)}"` : ''}></video>`
    : `<img class="pic" loading="lazy" src="${esc(v.thumb || v.file)}" data-full="${esc(v.file)}" alt="${esc(s.view)}">`;
}

function viewHtml(V) {
  const s = V.slots[V.slots.length > 1 && V.slots.some(x => x.variant === '夜') && TAB === 'パース' ? 0 : 0];
  return `<article class="view" data-key="${esc(V.key)}">
    <div class="m"></div><div class="pgs"></div>
    <div class="row1"><h3>${esc(V.view)}</h3>${V.slots.length > 1 ? `<div class="vars">${V.slots.map(x => `<button data-slot="${esc(x.id)}">${esc(x.variant || x.title)}</button>`).join('')}</div>` : ''}</div>
    <div class="meta mono"></div><p class="note"></p><div class="links"></div><div class="hist"></div>
    <details class="talk"><summary>ひとこと<span class="n"></span></summary><div class="thread"></div>
      <form class="cform"><input name="name" placeholder="名前" required><textarea name="text" rows="1" placeholder="この${TAB === 'パース' ? '画角' : TAB === '解析' ? '結果' : '図'}へのひとこと" required></textarea><input name="website" class="hp" tabindex="-1" autocomplete="off"><button>送る</button></form>
    </details></article>`;
}

function wire(el) {
  const V = VIEWS[el.dataset.key];
  let cur = V.slots[0];
  const setVer = (s, v) => {
    const latest = s.versions[s.versions.length - 1];
    $('.m', el).innerHTML = media(s, v);
    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${v === latest ? (s.versions.length > 1 ? ' · <span class="latest">最新</span>' : '') : ' · 以前の版'} ${dvHtml(v)}${v.when ? ' · ' + esc(v.when) : ''}`;
    $('.note', el).textContent = v.note || '';
    $('.links', el).innerHTML = v.pdf ? `<a class="mono" href="${esc(v.pdf)}" target="_blank" rel="noopener">PDF ↗</a>` : '';
    $('.pgs', el).innerHTML = (v.pages && v.pages.length > 1) ? v.pages.map((pp, i) => `<img class="pg pic" loading="lazy" src="${esc(pp)}" data-full="${esc(pp)}" alt="${i + 1} ページ" title="${i + 1} ページ">`).join('') : '';   // PDF は全ページの見本
    $$('.hist figure', el).forEach(f => f.classList.toggle('on', +f.dataset.v === v.v));
    const f = $('.cform', el); f.dataset.slot = s.id; f.dataset.v = v.v;
    $('.thread', el).dataset.slot = s.id;
    paintComments();
  };
  const pick = id => {
    cur = V.slots.find(x => x.id === id) || V.slots[0];
    $$('.vars button', el).forEach(b => b.classList.toggle('on', b.dataset.slot === cur.id));
    $('.hist', el).innerHTML = cur.versions.length > 1 ? cur.versions.slice().reverse().map(x => `<figure data-v="${x.v}" class=""><img src="${esc(x.thumb || x.file)}" alt=""><figcaption>v${x.v} ${md(x.date)}${dinfo(x) ? '<br>' + esc(shortLab(dinfo(x).label)) : ''}</figcaption></figure>`).join('') : '';
    $$('.hist figure', el).forEach(f => f.onclick = () => setVer(cur, cur.versions.find(x => x.v === +f.dataset.v)));
    setVer(cur, cur.versions[cur.versions.length - 1]);
  };
  el._pick = pick;
  $$('.vars button', el).forEach(b => b.onclick = () => pick(b.dataset.slot));
  el.addEventListener('click', e => {
    const im = e.target.closest('img.pic'); if (!im) return;
    $('#lbimg').src = im.dataset.full; $('#lbopen').href = im.dataset.full;
    $('#lbcap').textContent = `${V.view}${cur.variant ? '（' + cur.variant + '）' : ''}`; $('#lb').hidden = false;
  });
  $('.cform', el).addEventListener('submit', send);
  pick(cur.id);
}
$('#lbclose').onclick = () => ($('#lb').hidden = true);
$('#lb').addEventListener('click', e => { if (e.target.id === 'lb') $('#lb').hidden = true; });
document.addEventListener('keydown', e => { if (e.key === 'Escape') $('#lb').hidden = true; });

async function loadComments() {
  if (window.SHARE) return;                         // 共有用（share.html）はコメントを読まない
  if (!ENDPOINT) {
    $$('.cform').forEach(f => { f.classList.add('off'); const t = $('textarea', f); if (t) t.placeholder = 'ひとこと欄は準備中です'; });
    return;
  }
  try { COMMENTS = await (await fetch(ENDPOINT + '?t=' + Date.now())).json(); } catch (e) { COMMENTS = []; }
  const hidden = new Set(COMMENTS.filter(c => c.status === '非表示').map(c => c.id));   // テストなどは「非表示」にすると出ない
  COMMENTS = COMMENTS.filter(c => !hidden.has(c.id) && !hidden.has(c.reply_to));
  paintComments();
}

// ---- コメントのステータス（未対応・検討中・変更済み・却下）。「対応済」（前の印）は変更済みとして扱う
const ST = ['未対応', '検討中', '変更済み', '却下'];
const stOf = c => (c.status === '対応済' ? '変更済み' : (c.status || '未対応'));
const stCls = s => ({ '未対応': 'open', '検討中': 'wip', '変更済み': 'done', '却下': 'no' }[s] || 'open');
const stHtml = c => `<span class="st st-${stCls(stOf(c))}">${esc(stOf(c))}</span>`;

function paintComments() {
  const saved = localStorage.getItem('azumino_name');
  $$('.thread').forEach(t => {
    const sid = t.dataset.slot; if (!sid) return;
    const cs = COMMENTS.filter(c => c.slot === sid && c.kind === 'comment');
    t.innerHTML = cs.map(c => `<div class="c" id="c-${esc(c.id)}"><span class="who">${esc(c.name)}</span><span class="when mono">${mdt(c.ts)}${c.version ? ' · v' + esc(c.version) : ''}</span>${stHtml(c)}` +
      (ENDPOINT ? `<select class="stsel" data-id="${esc(c.id)}" aria-label="ステータス">${ST.map(s => `<option${s === stOf(c) ? ' selected' : ''}>${s}</option>`).join('')}</select>` : '') +
      `<div>${esc(c.text)}</div></div>` +
      COMMENTS.filter(r => r.kind === 'reply' && r.reply_to === c.id).map(r => `<div class="c reply"><span class="who">${esc(r.name)}</span><span class="when mono">${mdt(r.ts)}</span><div>${esc(r.text)}</div></div>`).join('')).join('');
    const n = t.closest('.talk')?.querySelector('summary .n'); if (n) n.textContent = cs.length ? ' ' + cs.length : '';
  });
  $$('.stsel').forEach(s => s.onchange = () => setStatus(s.dataset.id, s.value));
  if (saved) $$('.cform input[name=name]').forEach(i => { if (!i.value) i.value = saved; });
  if (!ENDPOINT) $$('.cform').forEach(f => f.classList.add('off'));
  paintInbox();
}

async function setStatus(id, status) {
  const name = localStorage.getItem('azumino_name') || '';
  try {
    const r = await fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify({ kind: 'status', id, status, name }) });
    const j = await r.json().catch(() => ({}));
    if (!j.ok) throw new Error(j.error || 'ng');
  } catch (err) { alert('ステータスを変えられませんでした（保存先の更新が済んでいないかもしれません）'); }
  loadComments();
}

// ---- 最近のコメント（右から出る一覧）。押すとその図・パースへ移ってコメント欄を開く
let IBF = '未対応';
function slotLabel(sid) {
  if (sid === 'general') return '全体';
  const s = M.slots.find(x => x.id === sid); if (!s) return sid;
  if (!MAINS[sid]) return `スタディ › ${s.view}`;
  return `${s.tab} › ${s.view}${s.variant ? '（' + s.variant + '）' : ''}`;
}
function paintInbox() {
  const cs = COMMENTS.filter(c => c.kind === 'comment').sort((a, b) => String(b.ts).localeCompare(String(a.ts)));
  const open = cs.filter(c => ['未対応', '検討中'].includes(stOf(c))).length;
  $('#inboxn').textContent = open ? ' ' + open : '';
  const cnt = s => cs.filter(c => s === 'すべて' || stOf(c) === s).length;
  $('#ibf').innerHTML = ['未対応', '検討中', '変更済み', '却下', 'すべて'].map(s => `<button data-f="${s}" class="${s === IBF ? 'on' : ''}">${s}<span class="mono"> ${cnt(s)}</span></button>`).join('');
  $$('#ibf button').forEach(b => b.onclick = () => { IBF = b.dataset.f; paintInbox(); });
  const list = cs.filter(c => IBF === 'すべて' || stOf(c) === IBF);
  $('#iblist').innerHTML = list.length ? list.map(c => {
    const rs = COMMENTS.filter(r => r.kind === 'reply' && r.reply_to === c.id);
    return `<li data-slot="${esc(c.slot)}" data-id="${esc(c.id)}">${stHtml(c)}<span class="when mono">${mdt(c.ts)}</span><span class="who">${esc(c.name)}</span>
      <div class="tgt">${esc(slotLabel(c.slot))}${c.version ? ' <span class="mono">v' + esc(c.version) + '</span>' : ''}</div><div class="tx">${esc(c.text)}</div>
      ${rs.map(r => `<div class="rp">↳ ${esc(r.name)}: ${esc(r.text)}</div>`).join('')}</li>`;
  }).join('') : '<li class="empty">ありません</li>';
  $$('#iblist li[data-slot]').forEach(li => li.onclick = () => goTo(li.dataset.slot, li.dataset.id));
}
function goTo(slotId, cid) {
  $('#inbox').hidden = true;                       // 一覧は閉じる（右の列が隠れないように）。もう一度ボタンで開ける
  const s = MAINS[slotId];
  if (!s && M.slots.some(x => x.id === slotId)) {           // スタディだけの枠 → スタディのページ
    $('#inbox').hidden = true; show('スタディ');
    setTimeout(() => {
      const el = $$('.view').find(e => (VIEWS[e.dataset.key]?.slots || []).some(x => x.id === slotId)); if (!el) return;
      el._pick(slotId); const t = $('.talk', el); if (t) t.open = true;
      const c = document.getElementById('c-' + cid); (c || el).scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 350);
    return;
  }
  if (s) history.replaceState(null, '', '#' + encodeURIComponent(s.id));
  const after = () => {
    let el = null;
    if (!s) el = $('#general');
    else el = isDoc(s.tab) ? $(`.file[data-slot="${CSS.escape(s.id)}"]`) : $(`.view[data-key="${CSS.escape(`${s.tab}|${s.group}|${s.view}`)}"]`);
    if (s && el && !isDoc(s.tab) && el._pick) el._pick(s.id);
    const t = el && $('.talk', el); if (t) t.open = true;
    const c = document.getElementById('c-' + cid);
    $$('.c.hl').forEach(x => x.classList.remove('hl'));
    if (c) { c.classList.add('hl'); c.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    else if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };
  if (s && TAB !== s.tab) { show(s.tab); setTimeout(after, 350); }
  else after();
}
$('#inboxbtn').onclick = () => { $('#inbox').hidden = !$('#inbox').hidden; paintInbox(); };
$('#ibclose').onclick = () => ($('#inbox').hidden = true);

async function send(e) {
  e.preventDefault();
  const f = e.target; if (!ENDPOINT || f.website.value) return;
  const body = { kind: 'comment', slot: f.dataset.slot, version: f.dataset.v, name: f.name.value.trim(), text: f.text.value.trim() };
  if (!body.text) return;
  localStorage.setItem('azumino_name', body.name);
  f.classList.add('off');
  try {
    await fetch(ENDPOINT, { method: 'POST', headers: { 'Content-Type': 'text/plain;charset=utf-8' }, body: JSON.stringify(body) });
    f.text.value = '';
  } catch (err) { alert('送れませんでした。時間をおいてもう一度お願いします'); }
  f.classList.remove('off');
  loadComments();
}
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
  const imgs = h => M.slots.flatMap(s => { const vs = s.versions.filter(v => v.design === h); return vs.length ? [{ s, v: vs[vs.length - 1] }] : []; });   // 枠ごとにその版のいちばん新しい 1 枚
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
  if (r.why.length) {
    const items = r.why.flatMap(w => w.split(': ')[1].split('・').map(x => x.replace(/（[A-Za-z]+）$/, '')));
    const uniq = [...new Set(items)];
    return `<span class="ks need">要更新</span> <span class="kw" title="${esc(r.why.join(' ／ '))}">${esc(lab)}で描画 → 写る変更: ${esc(uniq.slice(0, 2).join('・'))}${uniq.length > 2 ? ` ほか ${uniq.length - 2} 件` : ''}</span>`;
  }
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
    $('.kvst', el).innerHTML = kvStatus(r, SEL) + (show_?.when ? `<br><span class="kwhen">${esc(show_.when)}</span>` : '');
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

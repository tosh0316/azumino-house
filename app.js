// 安曇野の家 検討ボード（cotomos VI）: タブ → まとまり（部屋など）→ 画角 → 切り替え（昼・夜・季節）→ 版の履歴。
// コメントは選んでいる切り替え（slot）と版に付く。保存先は Apps Script（Google スプレッドシート）
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const md = s => { const d = new Date(s); return isNaN(d) ? s : `${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')}`; };
const mdt = s => { const d = new Date(s); return isNaN(d) ? s : `${md(s)} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
let M, VIEWS = {}, COMMENTS = [], TAB;

async function main() {
  M = await (await fetch('manifest.json?' + Date.now())).json();
  $('#upd').textContent = 'updated ' + mdt(M.updated);
  const vorder = M.variants || [];
  // 画角ごとにまとめる（同じ tab/group/view の slot が切り替え）
  for (const s of M.slots) {
    const k = `${s.tab}|${s.group}|${s.view}`;
    (VIEWS[k] ||= { key: k, tab: s.tab, group: s.group, view: s.view, order: s.order ?? 999, slots: [] }).slots.push(s);
    VIEWS[k].order = Math.min(VIEWS[k].order, s.order ?? 999);
  }
  for (const v of Object.values(VIEWS)) v.slots.sort((a, b) => vi(a) - vi(b));
  function vi(s) { const i = vorder.indexOf(s.variant); return i < 0 ? 50 : i; }
  const tabs = M.tabs.filter(t => M.slots.some(s => s.tab === t));
  $('#tabs').innerHTML = tabs.map(t => `<button data-tab="${esc(t)}">${esc(t)}<span class="n">${Object.values(VIEWS).filter(v => v.tab === t).length}</span></button>`).join('');
  $$('#tabs button').forEach(b => b.onclick = () => { show(b.dataset.tab); history.replaceState(null, '', '#' + encodeURIComponent(b.dataset.tab)); window.scrollTo({ top: 0 }); });
  $$('.general .cform').forEach(f => f.addEventListener('submit', send));   // 全体へのひとこと（各図の欄は wire / wireDoc で付ける）
  const h = decodeURIComponent(location.hash.slice(1));
  const slot = M.slots.find(s => s.id === h);
  show(slot ? slot.tab : (tabs.includes(h) ? h : tabs[0]), slot);
  loadComments();
}

function show(tab, focusSlot) {
  TAB = tab;
  $$('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.tab === tab));
  const groups = (M.groups?.[tab] || []).filter(g => Object.values(VIEWS).some(v => v.tab === tab && v.group === g));
  $('#groups').innerHTML = groups.map((g, i) => `<a href="#g${i}" data-g="${i}">${esc(g)}</a>`).join('');
  $$('#groups a').forEach(a => a.onclick = e => { e.preventDefault(); document.getElementById('g' + a.dataset.g).scrollIntoView({ behavior: 'smooth' }); });
  // 最近の更新（このタブ・直近 3 日）
  const vers = M.slots.filter(s => s.tab === tab).flatMap(s => s.versions.map(v => ({ s, v })));
  const last = vers.map(x => x.v.date).sort().pop() || '';
  const since = last ? new Date(new Date(last) - 2 * 864e5).toISOString().slice(0, 10) : '';
  const news = vers.filter(x => x.v.date >= since).sort((a, b) => (b.v.date + String(b.v.v).padStart(3, '0')).localeCompare(a.v.date + String(a.v.v).padStart(3, '0'))).slice(0, 14);
  $('#main').innerHTML = (news.length ? `<details class="recent"><summary>最近の更新 <span class="mono">${news.length}</span></summary><ul>` +
      news.map(x => `<li><span class="d mono">${md(x.v.date)}</span><a href="#${esc(x.s.id)}" data-slot="${esc(x.s.id)}">${esc(x.s.view)}${x.s.variant ? '（' + esc(x.s.variant) + '）' : ''}</a> ${x.v.v > 1 ? '<span class="mono">v' + x.v.v + '</span>' : '新規'} ${esc(x.v.note)}</li>`).join('') + '</ul></details>' : '') +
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
  const s = M.slots.find(x => x.id === slotId); if (!s) return;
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
  const s = M.slots.find(x => x.id === el.dataset.slot);
  const latest = s.versions[s.versions.length - 1];
  const setVer = v => {
    const ps = pagesOf(v);
    $('.pages', el).innerHTML = ps.map((p, i) => `<img class="page" loading="lazy" src="${esc(p)}" data-full="${esc(p)}" alt="${esc(s.view)} ${i + 1}">`).join('');
    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${ps.length > 1 ? ' · ' + ps.length + 'ページ' : ''}${v === latest ? '' : ' · 以前の版'}`;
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
    <div class="m"></div>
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
    $('.meta', el).innerHTML = `v${v.v} · ${v.date}${v === latest ? (s.versions.length > 1 ? ' · <span class="latest">最新</span>' : '') : ' · 以前の版'}`;
    $('.note', el).textContent = v.note || '';
    $('.links', el).innerHTML = v.pdf ? `<a class="mono" href="${esc(v.pdf)}" target="_blank" rel="noopener">PDF ↗</a>` : '';
    $$('.hist figure', el).forEach(f => f.classList.toggle('on', +f.dataset.v === v.v));
    const f = $('.cform', el); f.dataset.slot = s.id; f.dataset.v = v.v;
    $('.thread', el).dataset.slot = s.id;
    paintComments();
  };
  const pick = id => {
    cur = V.slots.find(x => x.id === id) || V.slots[0];
    $$('.vars button', el).forEach(b => b.classList.toggle('on', b.dataset.slot === cur.id));
    $('.hist', el).innerHTML = cur.versions.length > 1 ? cur.versions.slice().reverse().map(x => `<figure data-v="${x.v}"><img src="${esc(x.thumb || x.file)}" alt=""><figcaption>v${x.v} ${md(x.date)}</figcaption></figure>`).join('') : '';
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
  if (!ENDPOINT) {
    $$('.cform').forEach(f => { f.classList.add('off'); const t = $('textarea', f); if (t) t.placeholder = 'ひとこと欄は準備中です'; });
    return;
  }
  try { COMMENTS = await (await fetch(ENDPOINT + '?t=' + Date.now())).json(); } catch (e) { COMMENTS = []; }
  const hidden = new Set(COMMENTS.filter(c => c.status === '非表示').map(c => c.id));   // テストなどは「非表示」にすると出ない
  COMMENTS = COMMENTS.filter(c => !hidden.has(c.id) && !hidden.has(c.reply_to));
  paintComments();
}

function paintComments() {
  const saved = localStorage.getItem('azumino_name');
  $$('.thread').forEach(t => {
    const sid = t.dataset.slot; if (!sid) return;
    const cs = COMMENTS.filter(c => c.slot === sid && c.kind === 'comment');
    t.innerHTML = cs.map(c => `<div class="c"><span class="who">${esc(c.name)}</span><span class="when mono">${mdt(c.ts)}${c.version ? ' · v' + esc(c.version) : ''}</span>${c.status ? `<span class="st">${esc(c.status)}</span>` : ''}<div>${esc(c.text)}</div></div>` +
      COMMENTS.filter(r => r.kind === 'reply' && r.reply_to === c.id).map(r => `<div class="c reply"><span class="who">${esc(r.name)}</span><span class="when mono">${mdt(r.ts)}</span><div>${esc(r.text)}</div></div>`).join('')).join('');
    const n = t.closest('.talk')?.querySelector('summary .n'); if (n) n.textContent = cs.length ? ' ' + cs.length : '';
  });
  if (saved) $$('.cform input[name=name]').forEach(i => { if (!i.value) i.value = saved; });
  if (!ENDPOINT) $$('.cform').forEach(f => f.classList.add('off'));
}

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
main();

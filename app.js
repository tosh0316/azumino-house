// 安曇野の家 検討ボード: manifest.json（枠と版）を並べ、コメントは Apps Script（Google スプレッドシート）に保存・表示
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const fmt = s => { const d = new Date(s); return isNaN(d) ? s : `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
let COMMENTS = [];

async function main() {
  const m = await (await fetch('manifest.json?' + Date.now())).json();
  $('#upd').textContent = '最終更新 ' + fmt(m.updated);
  const cats = m.cats.filter(c => m.slots.some(s => s.cat === c));
  $('#nav').innerHTML = cats.map(c => `<a href="#cat-${esc(c)}">${esc(c)}</a>`).join('') + '<a href="#slot-general">全体へのコメント</a>';
  // 新着（直近 3 日の版）
  const all = m.slots.flatMap(s => s.versions.map(v => ({ s, v })));
  const last = all.map(x => x.v.date).sort().pop();
  const since = new Date(new Date(last) - 2 * 864e5).toISOString().slice(0, 10);
  const news = all.filter(x => x.v.date >= since).sort((a, b) => (b.v.date + b.v.v).localeCompare(a.v.date + a.v.v)).slice(0, 12);
  $('#news').innerHTML = '<h2>最近の更新</h2><ul>' + news.map(x => `<li><span class="d">${x.v.date.slice(5)}</span><a href="#slot-${esc(x.s.id)}">${esc(x.s.title)}</a>${x.v.v > 1 ? `（第${x.v.v}版）` : '（新規）'} ${esc(x.v.note)}</li>`).join('') + '</ul>';
  $('#board').innerHTML = cats.map(c => `<section class="cat" id="cat-${esc(c)}"><h2>${esc(c)}</h2><div class="grid">` +
    m.slots.filter(s => s.cat === c).sort((a, b) => (a.order ?? 100) - (b.order ?? 100)).map(card).join('') + '</div></section>').join('');
  document.querySelectorAll('.slot[data-id]').forEach(el => wire(el, m.slots.find(s => s.id === el.dataset.id)));
  document.querySelectorAll('.cform').forEach(f => f.addEventListener('submit', send));
  if (location.hash) setTimeout(() => document.getElementById(location.hash.slice(1))?.scrollIntoView(), 300);
  loadComments();
}

function media(v) {
  return v.type === 'video'
    ? `<video class="main" src="${esc(v.file)}" controls playsinline preload="metadata" ${v.thumb ? `poster="${esc(v.thumb)}"` : ''}></video>`
    : `<img class="main" loading="lazy" src="${esc(v.thumb || v.file)}" data-full="${esc(v.file)}" alt="">`;
}

function card(s) {
  const v = s.versions[s.versions.length - 1];
  return `<article class="slot" id="slot-${esc(s.id)}" data-id="${esc(s.id)}">
    <div class="m">${media(v)}</div>
    <div class="body">
      <h3>${esc(s.title)}</h3>
      <div class="meta"><span class="badge">最新</span><span class="vinfo">第${v.v}版 ${esc(v.date)}</span></div>
      <p class="note">${esc(v.note)}</p>
      <div class="links">${v.pdf ? `<a href="${esc(v.pdf)}" target="_blank">PDF</a>` : ''}</div>
      ${s.versions.length > 1 ? `<div class="hist">${s.versions.slice().reverse().map(x => `<img src="${esc(x.thumb || x.file)}" data-v="${x.v}" title="第${x.v}版 ${esc(x.date)}" class="${x === v ? 'on' : ''}">`).join('')}</div>` : ''}
      <div class="thread" data-slot="${esc(s.id)}"></div>
      <form class="cform" data-slot="${esc(s.id)}" data-v="${v.v}">
        <input name="name" placeholder="名前" required>
        <textarea name="text" placeholder="この${s.cat === '図面' || s.cat === '照明・電気' || s.cat === '申請' ? '図面' : '画像'}へのコメント" required></textarea>
        <input name="website" class="hp" tabindex="-1" autocomplete="off">
        <button>送る</button>
      </form>
    </div></article>`;
}

function wire(el, s) {
  const show = x => {
    $('.m', el).innerHTML = media(x);
    $('.vinfo', el).textContent = `第${x.v}版 ${x.date}`;
    $('.badge', el).style.display = x === s.versions[s.versions.length - 1] ? '' : 'none';
    $('.note', el).textContent = x.note || '';
    $('.links', el).innerHTML = x.pdf ? `<a href="${x.pdf}" target="_blank">PDF</a>` : '';
    $('.cform', el).dataset.v = x.v;
    el.querySelectorAll('.hist img').forEach(i => i.classList.toggle('on', +i.dataset.v === x.v));
  };
  el.querySelectorAll('.hist img').forEach(i => i.addEventListener('click', () => show(s.versions.find(x => x.v === +i.dataset.v))));
  el.addEventListener('click', e => {
    const im = e.target.closest('img.main'); if (!im) return;
    $('#lbimg').src = im.dataset.full; $('#lbopen').href = im.dataset.full; $('#lb').hidden = false;
  });
}
$('#lbclose').onclick = () => ($('#lb').hidden = true);
$('#lb').addEventListener('click', e => { if (e.target.id === 'lb') $('#lb').hidden = true; });

async function loadComments() {
  if (!ENDPOINT) {
    document.querySelectorAll('.cform').forEach(f => { f.classList.add('off'); f.querySelector('textarea').placeholder = 'コメント欄は準備中です'; });
    return;
  }
  try { COMMENTS = await (await fetch(ENDPOINT + '?t=' + Date.now())).json(); } catch (e) { return; }
  document.querySelectorAll('.thread').forEach(t => {
    const sid = t.dataset.slot;
    const cs = COMMENTS.filter(c => c.slot === sid && c.kind === 'comment');
    t.innerHTML = cs.map(c => `<div class="c"><span class="who">${esc(c.name)}</span><span class="when">${fmt(c.ts)}${c.version ? ' ・第' + esc(c.version) + '版へ' : ''}</span>${c.status ? `<span class="st">✓ ${esc(c.status)}</span>` : ''}<div>${esc(c.text)}</div></div>` +
      COMMENTS.filter(r => r.kind === 'reply' && r.reply_to === c.id).map(r => `<div class="c reply"><span class="who">↳ ${esc(r.name)}</span><span class="when">${fmt(r.ts)}</span><div>${esc(r.text)}</div></div>`).join('')).join('');
  });
  const saved = localStorage.getItem('azumino_name');
  if (saved) document.querySelectorAll('.cform input[name=name]').forEach(i => (i.value = saved));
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

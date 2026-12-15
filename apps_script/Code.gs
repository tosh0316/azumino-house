// 安曇野の家 検討ボードのコメント置き場（Google スプレッドシートに付ける Apps Script）。
// ・doGet: コメント一覧を JSON で返す（ページが表示に使う）
// ・doPost: ページからのコメントを 1 行足す。返信と「非表示」は TOKEN を知っている Claude（publish.py）だけ
// ・ステータス（未対応・検討中・変更済み・却下）はページからも変えられる（誰がいつ変えたかを残す）。2026-12-15
// ・コメントが来たらオーナーにメールで知らせる
// TOKEN はリポジトリには載せない（貼り付け用の手元のファイルだけに入っている）
const TOKEN = '__TOKEN__';
const SHEET = 'comments';
const HEAD = ['id', 'ts', 'slot', 'version', 'name', 'text', 'kind', 'reply_to', 'status', 'status_by', 'status_ts'];
const PAGE_ST = ['未対応', '検討中', '変更済み', '却下'];   // ページから選べるステータス（それ以外は TOKEN が要る）

function sheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let s = ss.getSheetByName(SHEET);
  if (!s) { s = ss.insertSheet(SHEET); s.appendRow(HEAD); s.setFrozenRows(1); }
  if (s.getLastColumn() < HEAD.length) s.getRange(1, 1, 1, HEAD.length).setValues([HEAD]);   // 見出しの列を足す
  return s;
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const v = sheet_().getDataRange().getValues(); const h = v.shift();
  return json_(v.filter(r => r[0]).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] instanceof Date ? r[i].toISOString() : r[i]]))));
}

function doPost(e) {
  const d = JSON.parse(e.postData.contents || '{}');
  const s = sheet_();
  const lock = LockService.getScriptLock(); lock.waitLock(10000);
  try {
    if (d.kind === 'status') {
      const st = String(d.status || '変更済み');
      if (PAGE_ST.indexOf(st) < 0 && d.token !== TOKEN) return json_({ ok: false, error: 'token' });
      const ids = s.getRange(2, 1, Math.max(s.getLastRow() - 1, 1), 1).getValues().map(r => String(r[0]));
      const i = ids.indexOf(String(d.id)); if (i < 0) return json_({ ok: false, error: 'id' });
      s.getRange(i + 2, 9, 1, 3).setValues([[st, String(d.name || (d.token === TOKEN ? 'Claude' : '')).slice(0, 40), new Date()]]);
      return json_({ ok: true });
    }
    if (d.kind === 'reply' && d.token !== TOKEN) return json_({ ok: false, error: 'token' });
    const text = String(d.text || '').slice(0, 4000); if (!text) return json_({ ok: false, error: 'empty' });
    const id = Utilities.formatDate(new Date(), 'Asia/Tokyo', 'MMdd-HHmmss') + '-' + Math.floor(Math.random() * 90 + 10);
    s.appendRow([id, new Date(), String(d.slot || 'general'), String(d.version || ''), String(d.name || '').slice(0, 40), text,
                 d.kind === 'reply' ? 'reply' : 'comment', String(d.reply_to || ''), '', '', '']);
    if (d.kind !== 'reply') {
      try { MailApp.sendEmail(Session.getEffectiveUser().getEmail(), '【安曇野の家 検討ボード】コメント: ' + (d.name || ''), (d.slot || '') + '\n\n' + text); } catch (err) {}
    }
    return json_({ ok: true, id: id });
  } finally { lock.releaseLock(); }
}

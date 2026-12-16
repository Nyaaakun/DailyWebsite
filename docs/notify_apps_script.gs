function doPost(e) {
  try {
    const req = JSON.parse(e.postData.contents);
    const props = PropertiesService.getScriptProperties();
    const secret = props.getProperty('NOTIFY_SECRET');
    if (!secret || req.secret !== secret) return reply({ ok: false, error: 'unauthorized' });

    let myEmail = null;
    const me = function () { return myEmail || (myEmail = Gmail.Users.getProfile('me').emailAddress); };
    const senderName = props.getProperty('SENDER_NAME');
    const from = senderName ? encodeWord(senderName) + ' <' + me() + '>' : null;

    const results = (req.messages || []).map(function (m) {
      try {
        if (!m.subject) throw new Error('missing subject');
        // No "to" = alert for the site owner: ALERT_TO property, or this Gmail account itself.
        createDraft(m.to || props.getProperty('ALERT_TO') || me(), m.subject, m.text || '', from, m.html);
        return { ok: true };
      } catch (err) {
        return { ok: false, error: String(err) };
      }
    });
    return reply({ ok: true, results: results });
  } catch (err) {
    return reply({ ok: false, error: String(err) });
  }
}

function createDraft(to, subject, text, from, html) {
  const headers = [];
  if (from) headers.push('From: ' + from);
  headers.push('To: ' + to, 'Subject: ' + encodeWord(subject), 'MIME-Version: 1.0');
  let mime;
  if (html) {
    const boundary = 'daily-' + Utilities.getUuid();
    headers.push('Content-Type: multipart/alternative; boundary="' + boundary + '"');
    mime = headers.join('\r\n') + '\r\n\r\n' +
      '--' + boundary + '\r\n' + part('text/plain', text) + '\r\n' +
      '--' + boundary + '\r\n' + part('text/html', html) + '\r\n' +
      '--' + boundary + '--';
  } else {
    mime = headers.join('\r\n') + '\r\n' + part('text/plain', text);
  }
  return Gmail.Users.Drafts.create({ message: { raw: Utilities.base64EncodeWebSafe(mime) } }, 'me');
}

function part(type, content) {
  const body = Utilities.base64Encode(content, Utilities.Charset.UTF_8).replace(/.{76}/g, '$&\r\n');
  return 'Content-Type: ' + type + '; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n' + body;
}

function encodeWord(s) {
  const chars = Array.from(s);
  const parts = [];
  for (let i = 0; i < chars.length; i += 12) {
    const chunk = chars.slice(i, i + 12).join('');
    parts.push('=?UTF-8?B?' + Utilities.base64Encode(chunk, Utilities.Charset.UTF_8) + '?=');
  }
  return parts.join('\r\n ');
}

function reply(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function testCreateDraft() {
  const me = Gmail.Users.getProfile('me').emailAddress;
  const draft = createDraft(me, '[Daily] 測試草稿', '這是 Apps Script 建立的測試草稿。\n中文和換行都應該正常顯示。', null,
    '<p>這是 Apps Script 建立的<b>測試草稿</b>。</p><p>看得到粗體代表 HTML 格式正常。</p>');
  Logger.log('建立成功：' + draft.id);
}

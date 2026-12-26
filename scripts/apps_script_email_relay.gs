// Google Apps Script Web App relay for AAU Campus Q&A OTP emails.
// Deploy: Deploy -> New deployment -> Web app -> Execute as: Me -> Who has access: Anyone.
// Keep this script private; replace PASTE_YOUR_SECRET_HERE with your EMAIL_RELAY_SECRET value.

const RELAY_SECRET = "PASTE_YOUR_SECRET_HERE";

function jsonOut(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function doGet() {
  return jsonOut({ ok: true, service: "aau-campus-qa-email-relay" });
}

function doPost(e) {
  try {
    const data = JSON.parse((e && e.postData && e.postData.contents) || "{}");
    if (!RELAY_SECRET || RELAY_SECRET === "PASTE_YOUR_SECRET_HERE" || data.secret !== RELAY_SECRET) {
      return jsonOut({ ok: false, error: "unauthorized" });
    }
    const recipients = Array.isArray(data.to) ? data.to : [data.to];
    const to = recipients.filter(Boolean).join(",");
    if (!to || !data.subject || typeof data.body !== "string") {
      return jsonOut({ ok: false, error: "invalid payload" });
    }
    const opts = {
      to: to,
      subject: String(data.subject),
      body: data.body,
      name: data.name ? String(data.name) : "AAU Campus Q&A",
    };
    if (data.htmlBody) opts.htmlBody = String(data.htmlBody);
    if (data.replyTo) opts.replyTo = String(data.replyTo);
    MailApp.sendEmail(opts);
    return jsonOut({ ok: true });
  } catch (err) {
    return jsonOut({ ok: false, error: String(err) });
  }
}

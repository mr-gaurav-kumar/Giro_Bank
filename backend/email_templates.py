"""
GIRO Bank branded emails (OTP + general notifications).

Builds bank-style HTML emails with the GIRO Bank logo on top and, for OTPs,
the code in a large highlighted box in the middle. Every email also carries a
plain-text version for clients that do not show HTML.

Note: email apps (Gmail, Outlook) block scripts, so a real "copy" button is not
possible. Instead the OTP is shown as plain, selectable text in a big box, and
the subject starts with the code ("123456 is your GIRO Bank OTP"), which lets
Gmail on phones show its own "Copy code" button.
"""
import json
import os
import re
import smtplib
import urllib.request
from datetime import datetime
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from html import escape

BANK_NAME = "GIRO Bank"
SUPPORT_EMAIL = "gauravkr.pro@gmail.com"
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "email", "logo.png")
LOGO_CID = "girobank-logo"


def _smtp_settings():
    return (
        os.getenv("SMTP_SERVER"),
        587,
        os.getenv("EMAIL_USER"),
        os.getenv("EMAIL_PASS"),
    )


def _layout(title, body_html, preheader=""):
    """Wrap content in the common GIRO Bank email frame (table based for email clients)."""
    logo = (
        f'<img src="cid:{LOGO_CID}" alt="{BANK_NAME}" width="180" '
        f'style="display:block;border:0;outline:none;height:auto;width:180px;">'
        if os.path.exists(LOGO_PATH)
        else f'<span style="font-size:24px;font-weight:800;color:#ffffff;">GIRO <span style="color:#1ea7ff;">Bank</span></span>'
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
</head>
<body style="margin:0;padding:0;background:#eef2f9;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#0f172a;">
  <div style="display:none;max-height:0;overflow:hidden;opacity:0;">{escape(preheader)}</div>
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef2f9;padding:28px 12px;">
    <tr><td align="center">
      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;background:#ffffff;border-radius:18px;overflow:hidden;box-shadow:0 10px 30px rgba(11,31,58,0.08);">
        <tr>
          <td style="background:#050b18;background-image:linear-gradient(135deg,#050b18 0%,#0b1f3a 60%,#0a2d5c 100%);padding:26px 32px;border-bottom:3px solid #1ea7ff;">
            {logo}
          </td>
        </tr>
        <tr><td style="padding:32px 32px 8px 32px;">{body_html}</td></tr>
        <tr>
          <td style="padding:8px 32px 28px 32px;">
            <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#fff7ed;border:1px solid #fed7aa;border-radius:12px;">
              <tr><td style="padding:12px 16px;font-size:12.5px;line-height:1.6;color:#9a3412;">
                <strong>Stay safe:</strong> {BANK_NAME} will never call, SMS or email you asking for your OTP, password or PIN. Do not share this code with anyone, not even bank staff.
              </td></tr>
            </table>
          </td>
        </tr>
        <tr>
          <td style="background:#f6f8fc;padding:18px 32px;border-top:1px solid #e6eaf2;font-size:12px;line-height:1.6;color:#64748b;">
            Need help? Write to us at <a href="mailto:{SUPPORT_EMAIL}" style="color:#0a84ff;text-decoration:none;">{SUPPORT_EMAIL}</a><br>
            This is an automated message from {BANK_NAME}. Please do not reply to this email.<br>
            &copy; 2025 {BANK_NAME}. All rights reserved.
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def _otp_body(otp, name, purpose, valid_minutes, details):
    greeting = f"Dear {escape(name)}," if name else "Dear Customer,"
    details_html = ""
    if details:
        rows = "".join(
            f'<tr><td style="padding:6px 0;color:#64748b;font-size:13px;">{escape(k)}</td>'
            f'<td style="padding:6px 0;color:#0f172a;font-size:13px;font-weight:600;text-align:right;">{escape(str(v))}</td></tr>'
            for k, v in details.items()
        )
        details_html = (
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            'style="margin:0 0 20px 0;border-top:1px solid #eef0f5;border-bottom:1px solid #eef0f5;">'
            f"{rows}</table>"
        )
    now = datetime.now().strftime("%d %b %Y, %I:%M %p")
    return f"""
      <p style="margin:0 0 6px 0;font-size:12px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:#0a84ff;">One-Time Password</p>
      <h1 style="margin:0 0 18px 0;font-size:22px;line-height:1.3;color:#0b1f3a;">Your verification code</h1>
      <p style="margin:0 0 10px 0;font-size:15px;line-height:1.7;color:#334155;">{greeting}</p>
      <p style="margin:0 0 22px 0;font-size:15px;line-height:1.7;color:#334155;">
        Use the One-Time Password (OTP) below to <strong>{escape(purpose)}</strong>.
      </p>

      <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:0 0 10px 0;">
        <tr><td align="center" style="background:#f0f7ff;border:2px dashed #1ea7ff;border-radius:16px;padding:22px 10px;">
          <div style="font-size:12px;letter-spacing:2px;text-transform:uppercase;color:#64748b;margin-bottom:8px;">Your OTP</div>
          <div style="font-family:'Courier New',Consolas,monospace;font-size:38px;font-weight:700;letter-spacing:10px;color:#0a2d5c;-webkit-user-select:all;user-select:all;">{escape(str(otp))}</div>
        </td></tr>
      </table>
      <p style="margin:0 0 22px 0;text-align:center;font-size:12.5px;color:#64748b;">
        Tap and hold (or double-click) the code to copy it &middot; Valid for <strong>{valid_minutes} minutes</strong>
      </p>

      {details_html}

      <p style="margin:0 0 6px 0;font-size:13px;line-height:1.7;color:#64748b;">
        Requested on {now}. If you did not request this code, please ignore this email and contact us immediately.
      </p>
      <p style="margin:18px 0 0 0;font-size:15px;line-height:1.7;color:#334155;">Regards,<br><strong>Team {BANK_NAME}</strong></p>
    """


def _message_body(title, message, name):
    greeting = f"Dear {escape(name)}," if name else "Dear Customer,"
    paragraphs = "".join(
        f'<p style="margin:0 0 14px 0;font-size:15px;line-height:1.7;color:#334155;">{escape(p).replace(chr(10), "<br>")}</p>'
        for p in str(message).split("\n\n") if p.strip()
    )
    return f"""
      <p style="margin:0 0 6px 0;font-size:12px;font-weight:700;letter-spacing:2px;text-transform:uppercase;color:#0a84ff;">Account update</p>
      <h1 style="margin:0 0 18px 0;font-size:22px;line-height:1.3;color:#0b1f3a;">{escape(title)}</h1>
      <p style="margin:0 0 14px 0;font-size:15px;line-height:1.7;color:#334155;">{greeting}</p>
      {paragraphs}
      <p style="margin:18px 0 0 0;font-size:15px;line-height:1.7;color:#334155;">Regards,<br><strong>Team {BANK_NAME}</strong></p>
    """


def _send_brevo(api_key, to_email, subject, plain, html):
    """Send through Brevo's HTTPS email API. Used when deployed (e.g. Render's free plan blocks SMTP ports)."""
    sender = os.getenv("EMAIL_FROM") or os.getenv("EMAIL_USER")
    # The logo is loaded from the live website (Render sets RENDER_EXTERNAL_URL automatically)
    site = (os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
    html = html.replace(f"cid:{LOGO_CID}", f"{site}/static/email/logo.png" if site else "")
    payload = {
        "sender": {"name": BANK_NAME, "email": sender},
        "to": [{"email": to_email}],
        "subject": subject,
        "textContent": plain,
        "htmlContent": html,
    }
    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email", data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"api-key": api_key, "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        r.read()


def _send(to_email, subject, plain, html):
    brevo_key = os.getenv("BREVO_API_KEY")
    if brevo_key:
        return _send_brevo(brevo_key, to_email, subject, plain, html)
    server, port, user, password = _smtp_settings()
    if not (server and user and password):
        # Demo mode: no email account in .env, so show the email (and any OTP) in the backend terminal
        print("\n" + "=" * 64 + f"\n[DEMO EMAIL] To: {to_email}\nSubject: {subject}\n{'-' * 64}\n{plain.strip()}\n" + "=" * 64 + "\n", flush=True)
        return
    root = MIMEMultipart("related")
    root["Subject"] = subject
    root["From"] = formataddr((BANK_NAME, user or ""))
    root["To"] = to_email

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(plain, "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))
    root.attach(alt)

    if os.path.exists(LOGO_PATH):
        with open(LOGO_PATH, "rb") as f:
            img = MIMEImage(f.read(), _subtype="png")
        img.add_header("Content-ID", f"<{LOGO_CID}>")
        img.add_header("Content-Disposition", "inline", filename="girobank-logo.png")
        root.attach(img)

    with smtplib.SMTP(server, port, timeout=20) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.sendmail(user, [to_email], root.as_string())


def send_otp_email(to_email, otp, purpose, name=None, valid_minutes=5, details=None):
    """Send a bank-style OTP email. Returns True if sent, False otherwise (never raises)."""
    subject = f"{otp} is your {BANK_NAME} OTP"
    plain = (
        f"{'Dear ' + name if name else 'Dear Customer'},\n\n"
        f"Your {BANK_NAME} One-Time Password (OTP) to {purpose} is: {otp}\n"
        f"It is valid for {valid_minutes} minutes.\n\n"
        f"Never share your OTP with anyone. {BANK_NAME} will never ask for it.\n\n"
        f"Regards,\nTeam {BANK_NAME}"
    )
    html = _layout(subject, _otp_body(otp, name, purpose, valid_minutes, details),
                   preheader=f"Your OTP is {otp}. Valid for {valid_minutes} minutes. Do not share it.")
    try:
        _send(to_email, subject, plain, html)
        print(f"OTP email sent to {to_email}")
        return True
    except Exception as e:
        print("OTP email sending failed:", e)
        return False


def send_branded_email(to_email, title, message, name=None):
    """Send a GIRO Bank branded email for normal notifications. If the text contains a
    6-digit OTP, the OTP template is used instead."""
    otp_match = re.search(r"\b(\d{6})\b", str(message))
    if "otp" in str(title).lower() and otp_match:
        purpose_match = re.search(r"OTP for (.+?) is", str(message), re.IGNORECASE)
        purpose = purpose_match.group(1) if purpose_match else "complete your request"
        if purpose.lower().startswith("confirming "):
            purpose = "confirm " + purpose[len("confirming "):]
        return send_otp_email(to_email, otp_match.group(1), purpose, name=name)

    subject = f"{BANK_NAME}: {title}"
    plain = f"{'Dear ' + name if name else 'Dear Customer'},\n\n{message}\n\nRegards,\nTeam {BANK_NAME}"
    html = _layout(subject, _message_body(title, message, name), preheader=str(message)[:90])
    try:
        _send(to_email, subject, plain, html)
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print("Email sending failed:", e)
        return False

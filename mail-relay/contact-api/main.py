"""
CS Executive Services — Contact Form API
POST /api/contact → email notification → JSON response.
Runs on port 8002; nginx proxy_pass from /api/contact.
"""
import os, smtplib, logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("contact-api")

app = FastAPI(title="csexec-contact", docs_url=None, redoc_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://www.csexecutiveservices.com",
        "https://csexecutiveservices.com",
    ],
    allow_methods=["POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

SMTP_HOST   = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT   = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER   = os.getenv("SMTP_USER", "")
SMTP_PASS   = os.getenv("SMTP_PASS", "")
NOTIFY_TO   = os.getenv("NOTIFY_TO", "reservations@csexecutiveservices.com")
NOTIFY_FROM = os.getenv("NOTIFY_FROM", SMTP_USER)


class ContactRequest(BaseModel):
    name:      str
    email:     str
    phone:     str = ""
    service:   str = ""
    message:   str
    preferred: str = ""


@app.get("/healthz")
def healthz():
    return {"status": "ok", "service": "csexec-contact"}


@app.post("/api/contact")
async def contact(req: ContactRequest):
    log.info("Contact form submission — name=%s email=%s service=%s",
             req.name, req.email, req.service)

    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    subject = f"[CS Executive Services] New enquiry from {req.name}"
    body = (
        f"New contact form submission — {ts}\n\n"
        f"Name:      {req.name}\n"
        f"Email:     {req.email}\n"
        f"Phone:     {req.phone or '(not provided)'}\n"
        f"Service:   {req.service or '(not specified)'}\n"
        f"Reply via: {req.preferred or '(not specified)'}\n\n"
        f"Message:\n{req.message}\n"
        f"---\nSubmitted via csexecutiveservices.com"
    )

    if SMTP_USER and SMTP_PASS:
        try:
            msg = MIMEMultipart()
            msg["From"]     = NOTIFY_FROM
            msg["To"]       = NOTIFY_TO
            msg["Subject"]  = subject
            msg["Reply-To"] = req.email
            msg.attach(MIMEText(body, "plain"))
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as srv:
                srv.ehlo()
                srv.starttls()
                srv.login(SMTP_USER, SMTP_PASS)
                srv.sendmail(NOTIFY_FROM, [NOTIFY_TO], msg.as_string())
            log.info("Notification sent to %s", NOTIFY_TO)
        except Exception as e:
            log.error("SMTP error (submission still logged): %s", e)
    else:
        log.warning("SMTP not configured — submission logged only")

    return {
        "status": "received",
        "message": (
            "Your enquiry has been received and will be attended to in confidence. "
            "A member of the firm will be in contact by your preferred means "
            "at the earliest suitable moment."
        ),
    }

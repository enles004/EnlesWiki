import logging
import os
import smtplib
import uuid
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import jinja2
import requests

from libs.datetime import get_now

logger = logging.getLogger(__name__)
# Setup Jinja2 environment for email templates
template_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "workers", "templates"
)
template_env = jinja2.Environment(loader=jinja2.FileSystemLoader(template_dir))
template_env.globals["now"] = get_now

# Whitelisted notification email templates selectable from the admin panel.
# Key is the public template id, value is the Jinja template file (without .html).
NOTIFICATION_EMAIL_TEMPLATES = {
    "classic": "notification_email",
    "minimal": "notification_email_minimal",
    "announcement": "notification_email_announcement",
    "alert": "notification_email_alert",
}


class SMTPMail:
    def __init__(
        self,
        smtp_server: str,
        smtp_port: int,
        smtp_username: str,
        smtp_password: str,
        from_email: str,
        use_tls: bool = True,
        reset_password_base_url: str = "http://localhost:3000",
        domain: str = "example.com",
    ):
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.smtp_username = smtp_username
        self.smtp_password = smtp_password
        self.use_tls = use_tls
        self.reset_password_base_url = reset_password_base_url
        self.from_email = from_email
        self.domain = domain

    async def _send(
        self,
        email: str,
        subject: str,
        template_name: str,
        context: dict,
    ):
        try:
            template = template_env.get_template(f"{template_name}.html")
            email_content = template.render(**context)

            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.from_email
            msg["To"] = email

            # Message ID
            unique_id = str(uuid.uuid4())
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            msg["Message-ID"] = f"<{timestamp}.{unique_id}@{self.domain}>"

            # Headers
            msg["X-Application"] = "EnlesWiki"
            msg["X-Timestamp"] = datetime.now().isoformat()

            part = MIMEText(email_content, "html")
            msg.attach(part)

            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.ehlo()
            if self.use_tls:
                server.starttls()
            server.login(self.smtp_username, self.smtp_password)
            server.sendmail(msg["From"], msg["To"], msg.as_string())
            server.close()

            logger.info(f"Email '{subject}' sent to {email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send email to {email}: {e}")
            raise


class SMTPMailService(SMTPMail):
    async def send_otp_email(self, email: str, name: str, otp: str):
        await self._send(
            email=email,
            subject="EnlesWiki - Password Reset OTP",
            template_name="otp_email",
            context={"email": email, "name": name, "otp": otp},
        )

    async def send_index_notification(
        self,
        email: str,
        repo_name: str,
        status: str,
        details: str,
    ):
        subject = (
            f"EnlesWiki - Index Complete: {repo_name}"
            if status == "success"
            else f"EnlesWiki - Index Failed: {repo_name}"
        )
        await self._send(
            email=email,
            subject=subject,
            template_name="index_notification",
            context={
                "repo_name": repo_name,
                "status": status,
                "details": details,
            },
        )

    async def send_notification_email(
        self,
        email: str,
        username: str,
        title: str,
        body: str,
        notification_type: str = "system",
        template: str = "classic",
    ) -> None:
        """
        Send an admin/system notification email using a whitelisted template.

        Args:
            email: Recipient email address
            username: Recipient display name used in the greeting
            title: Notification title (also used in the subject)
            body: Notification body text
            notification_type: Notification type badge (system | admin)
            template: Template id from NOTIFICATION_EMAIL_TEMPLATES; falls back to classic
        """
        template_name = NOTIFICATION_EMAIL_TEMPLATES.get(
            template, NOTIFICATION_EMAIL_TEMPLATES["classic"]
        )
        await self._send(
            email=email,
            subject=f"[EnlesWiki] {title}",
            template_name=template_name,
            context={
                "title": title,
                "body": body,
                "type": notification_type,
                "username": username,
            },
        )

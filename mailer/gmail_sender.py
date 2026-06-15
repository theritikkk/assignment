"""
Gmail Sender Module
===================
Gmail SMTP-based email sender with attachment support and rate limiting.

DISCLAIMER: This module is for EDUCATIONAL/DEMO purposes only.
Do NOT use this for mass emailing, spam, or any unsolicited outreach.
Always comply with applicable email regulations (CAN-SPAM, GDPR, etc.).
"""

import os
import smtplib
import logging
import time
import random
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime

logger = logging.getLogger(__name__)


class GmailSender:
    """
    Sends professionally-formatted outreach emails through Gmail's SMTP
    server, optionally attaching a resume.

    Includes built-in rate limiting (``max_emails_per_session``) and
    random inter-email delays to avoid triggering spam filters.

    Usage
    -----
    >>> sender = GmailSender("you@gmail.com", "xxxx xxxx xxxx xxxx")
    >>> tmpl = sender.generate_email_template("Jane Doe", "Backend Engineer")
    >>> sender.send_email(
    ...     to_email="jane@example.com",
    ...     subject=tmpl["subject"],
    ...     body_html=tmpl["body_html"],
    ...     body_text=tmpl["body_text"],
    ...     resume_path="./resume.pdf",
    ... )
    """

    def __init__(self, gmail_email: str, app_password: str) -> None:
        """
        Initialise the sender with Gmail credentials.

        Parameters
        ----------
        gmail_email : str
            The sender's Gmail address.
        app_password : str
            A Gmail *App Password* (16-char token generated in Google
            Account security settings).  Do NOT use your primary password.
        """
        self.gmail_email = gmail_email
        self.app_password = app_password
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.max_emails_per_session = 5
        self.emails_sent_count = 0

        logger.info(
            "GmailSender initialised (sender=%s, limit=%d emails/session).",
            self.gmail_email,
            self.max_emails_per_session,
        )

    # ------------------------------------------------------------------ #
    #  Template generation
    # ------------------------------------------------------------------ #

    def generate_email_template(
        self,
        recruiter_name: str,
        role_name: str,
        sender_name: str = "Ritik Raj",
    ) -> dict:
        """
        Build a professional outreach email (subject, plain text, HTML).

        Parameters
        ----------
        recruiter_name : str
            Name of the recipient / recruiter.
        role_name : str
            The job role being applied for.
        sender_name : str
            The sender's display name (default ``'Ritik Raj'``).

        Returns
        -------
        dict
            Keys: ``subject``, ``body_text``, ``body_html``.
        """
        subject = f"Application for {role_name} — {sender_name}"

        body_text = (
            f"Dear {recruiter_name},\n\n"
            f"I hope this message finds you well.\n\n"
            f"I came across your recent posting regarding the {role_name} "
            f"position, and I am very interested in exploring this "
            f"opportunity.\n\n"
            f"With my background in software development and passion for "
            f"building impactful solutions, I believe I could be a strong "
            f"fit for this role.\n\n"
            f"Please find my resume attached for your review. I would "
            f"welcome the opportunity to discuss how my skills and "
            f"experience align with your team's needs.\n\n"
            f"Thank you for your time and consideration. I look forward "
            f"to hearing from you.\n\n"
            f"Warm regards,\n"
            f"{sender_name}"
        )

        body_html = f"""\
<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"></head>
<body style="margin:0; padding:0; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; color:#333;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0"
         style="max-width:600px; margin:30px auto; border:1px solid #e0e0e0;
                border-radius:8px; overflow:hidden;">
    <!-- Header -->
    <tr>
      <td style="background:#0a66c2; padding:20px 30px;">
        <h2 style="margin:0; color:#fff; font-size:20px;">
          Application for {role_name}
        </h2>
      </td>
    </tr>
    <!-- Body -->
    <tr>
      <td style="padding:30px;">
        <p style="margin:0 0 16px; line-height:1.6;">
          Dear <strong>{recruiter_name}</strong>,
        </p>
        <p style="margin:0 0 16px; line-height:1.6;">
          I hope this message finds you well.
        </p>
        <p style="margin:0 0 16px; line-height:1.6;">
          I came across your recent posting regarding the
          <strong>{role_name}</strong> position, and I am very interested
          in exploring this opportunity.
        </p>
        <p style="margin:0 0 16px; line-height:1.6;">
          With my background in software development and passion for
          building impactful solutions, I believe I could be a strong fit
          for this role.
        </p>
        <p style="margin:0 0 16px; line-height:1.6;">
          Please find my resume attached for your review. I would welcome
          the opportunity to discuss how my skills and experience align
          with your team&rsquo;s needs.
        </p>
        <p style="margin:0 0 16px; line-height:1.6;">
          Thank you for your time and consideration. I look forward to
          hearing from you.
        </p>
        <p style="margin:0; line-height:1.6;">
          Warm regards,<br/>
          <strong>{sender_name}</strong>
        </p>
      </td>
    </tr>
    <!-- Footer -->
    <tr>
      <td style="background:#f5f5f5; padding:15px 30px; font-size:12px;
                  color:#888; text-align:center;">
        This email was sent for a specific job application and is not
        unsolicited bulk mail.
      </td>
    </tr>
  </table>
</body>
</html>"""

        logger.debug(
            "Email template generated — subject='%s', recruiter='%s'.",
            subject,
            recruiter_name,
        )

        return {
            "subject": subject,
            "body_text": body_text,
            "body_html": body_html,
        }

    # ------------------------------------------------------------------ #
    #  Single email dispatch
    # ------------------------------------------------------------------ #

    def send_email(
        self,
        to_email: str,
        subject: str,
        body_html: str,
        body_text: str | None = None,
        resume_path: str | None = None,
    ) -> bool:
        """
        Send a single email via Gmail SMTP.

        Parameters
        ----------
        to_email : str
            Recipient email address.
        subject : str
            Email subject line.
        body_html : str
            HTML body of the email.
        body_text : str, optional
            Plain-text fallback body.  Falls back to a simple message
            if not provided.
        resume_path : str, optional
            Absolute or relative path to a resume file to attach.

        Returns
        -------
        bool
            ``True`` if the email was sent successfully, ``False`` otherwise.

        Raises
        ------
        RuntimeError
            If the per-session send limit has been exceeded.
        """
        # --- Rate-limit guard ------------------------------------------
        if self.emails_sent_count >= self.max_emails_per_session:
            msg = (
                f"Session email limit reached "
                f"({self.max_emails_per_session}). "
                f"Create a new GmailSender instance to continue."
            )
            logger.error(msg)
            raise RuntimeError(msg)

        try:
            # --- Build the MIME message --------------------------------
            message = MIMEMultipart("alternative")
            message["From"] = self.gmail_email
            message["To"] = to_email
            message["Subject"] = subject

            # Plain-text part (always first — email clients prefer the
            # *last* alternative, which will be HTML)
            if body_text is None:
                body_text = (
                    "Please view this email in an HTML-capable client."
                )
            message.attach(MIMEText(body_text, "plain"))

            # HTML part
            message.attach(MIMEText(body_html, "html"))

            # --- Optional resume attachment ----------------------------
            if resume_path and os.path.isfile(resume_path):
                self._attach_file(message, resume_path)
            elif resume_path:
                logger.warning(
                    "Resume file not found at '%s'; sending without "
                    "attachment.",
                    resume_path,
                )

            # --- SMTP transmission -------------------------------------
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.gmail_email, self.app_password)
                server.sendmail(
                    self.gmail_email, to_email, message.as_string()
                )

            self.emails_sent_count += 1
            logger.info(
                "Email sent successfully to %s (%d/%d in session).",
                to_email,
                self.emails_sent_count,
                self.max_emails_per_session,
            )
            return True

        except smtplib.SMTPAuthenticationError as exc:
            logger.error(
                "SMTP authentication failed — check your Gmail App "
                "Password: %s",
                exc,
            )
            return False

        except smtplib.SMTPRecipientsRefused as exc:
            logger.error("Recipient refused (%s): %s", to_email, exc)
            return False

        except smtplib.SMTPException as exc:
            logger.error("SMTP error sending to %s: %s", to_email, exc)
            return False

        except Exception as exc:  # noqa: BLE001
            logger.error(
                "Unexpected error sending email to %s: %s",
                to_email,
                exc,
                exc_info=True,
            )
            return False

    # ------------------------------------------------------------------ #
    #  Bulk send
    # ------------------------------------------------------------------ #

    def send_bulk(
        self,
        recipients: list[dict],
        template_data: dict | None = None,
        resume_path: str | None = None,
    ) -> list[dict]:
        """
        Send templated outreach emails to a list of recipients.

        Parameters
        ----------
        recipients : list[dict]
            Each dict must contain ``email``, ``recruiter_name``, and
            ``role_name``.
        template_data : dict, optional
            Extra keyword arguments forwarded to
            ``generate_email_template`` (e.g. ``sender_name``).
        resume_path : str, optional
            Path to the resume file to attach.

        Returns
        -------
        list[dict]
            One entry per recipient with keys: ``email``, ``status``
            (``'sent'`` | ``'failed'`` | ``'skipped'``), ``sent_at``.
        """
        if template_data is None:
            template_data = {}

        send_report: list[dict] = []

        for idx, recipient in enumerate(recipients):
            # Respect session limit
            if self.emails_sent_count >= self.max_emails_per_session:
                logger.warning(
                    "Session limit reached — skipping remaining recipients."
                )
                for remaining in recipients[idx:]:
                    send_report.append(
                        {
                            "email": remaining.get("email", ""),
                            "status": "skipped",
                            "sent_at": None,
                        }
                    )
                break

            email = recipient.get("email", "")
            recruiter_name = recipient.get("recruiter_name", "Hiring Manager")
            role_name = recipient.get("role_name", "Open Position")

            if not email:
                logger.warning(
                    "Recipient %d has no email — skipping.", idx + 1
                )
                send_report.append(
                    {"email": "", "status": "skipped", "sent_at": None}
                )
                continue

            logger.info(
                "Sending email %d/%d to %s …",
                idx + 1,
                len(recipients),
                email,
            )

            # Generate a personalised template
            template = self.generate_email_template(
                recruiter_name=recruiter_name,
                role_name=role_name,
                **template_data,
            )

            success = self.send_email(
                to_email=email,
                subject=template["subject"],
                body_html=template["body_html"],
                body_text=template["body_text"],
                resume_path=resume_path,
            )

            send_report.append(
                {
                    "email": email,
                    "status": "sent" if success else "failed",
                    "sent_at": datetime.now().isoformat() if success else None,
                }
            )

            # Random delay between emails to avoid spam-filter triggers
            if idx < len(recipients) - 1:
                delay = random.uniform(5, 10)
                logger.debug(
                    "Inter-email cooldown: %.1f s before next send.", delay
                )
                time.sleep(delay)

        # Summary log
        sent = sum(1 for r in send_report if r["status"] == "sent")
        failed = sum(1 for r in send_report if r["status"] == "failed")
        skipped = sum(1 for r in send_report if r["status"] == "skipped")
        logger.info(
            "Bulk send complete — %d sent, %d failed, %d skipped.",
            sent,
            failed,
            skipped,
        )

        return send_report

    # ------------------------------------------------------------------ #
    #  Private helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _attach_file(message: MIMEMultipart, filepath: str) -> None:
        """
        Read a file from disk and attach it to *message* as a binary
        MIME part.
        """
        filename = os.path.basename(filepath)

        with open(filepath, "rb") as fh:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(fh.read())

        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f'attachment; filename="{filename}"',
        )
        message.attach(part)
        logger.debug("Attached file: %s", filename)

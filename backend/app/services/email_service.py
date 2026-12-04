"""
ThemeMath Backend - Email Service
Handles sending emails for OTP verification and notifications.
"""
import logging
import ssl
from typing import Optional, List
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import aiosmtplib
from jinja2 import DictLoader
from jinja2.sandbox import SandboxedEnvironment

from app.core.config import get_settings
from app.core.security import mask_email

logger = logging.getLogger(__name__)
settings = get_settings()


# Email templates
EMAIL_TEMPLATES = {
    "otp": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>ThemeMath - Email Verification</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">ThemeMath</h1>
        <p style="color: #e0e7ff; margin: 10px 0 0;">Mathematics Puzzle Platform</p>
    </div>

    <div style="background: #f8fafc; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e2e8f0;">
        <h2 style="color: #1e3a8a; margin-top: 0;">Email Verification</h2>

        <p>Hello,</p>

        <p>You have requested to participate in a ThemeMath mathematics competition. Please use the following One-Time Password (OTP) to verify your email address:</p>

        <div style="background: #1e3a8a; color: white; font-size: 32px; font-weight: bold; letter-spacing: 8px; padding: 20px; text-align: center; border-radius: 8px; margin: 20px 0; font-family: 'Courier New', monospace;">
            {{ otp }}
        </div>

        <p><strong>This OTP will expire in {{ expiry_minutes }} minutes.</strong></p>

        <p>If you did not request this verification, please ignore this email.</p>

        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">

        <p style="color: #64748b; font-size: 14px;">
            This email was sent by ThemeMath on behalf of {{ institution_name }}.<br>
            If you have questions, contact us at {{ contact_email }}.
        </p>
    </div>
</body>
</html>
""",
    "submission_confirmation": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>ThemeMath - Submission Confirmation</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">ThemeMath</h1>
        <p style="color: #e0e7ff; margin: 10px 0 0;">Submission Confirmed</p>
    </div>

    <div style="background: #f8fafc; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e2e8f0;">
        <h2 style="color: #1e3a8a; margin-top: 0;">Submission Received</h2>

        <p>Hello {{ student_name }},</p>

        <p>Your submission for <strong>{{ campaign_title }}</strong> has been received successfully.</p>

        <div style="background: white; padding: 20px; border-radius: 8px; border: 1px solid #e2e8f0; margin: 20px 0;">
            <p><strong>Campaign:</strong> {{ campaign_title }}</p>
            <p><strong>Submission Time:</strong> {{ submission_time }}</p>
            <p><strong>Status:</strong> <span style="color: #3b82f6;">Submitted</span></p>
        </div>

        <p>Your answers are now being evaluated. You will receive your results once the evaluation is complete.</p>

        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">

        <p style="color: #64748b; font-size: 14px;">
            This email was sent by ThemeMath on behalf of {{ institution_name }}.<br>
            If you have questions, contact us at {{ contact_email }}.
        </p>
    </div>
</body>
</html>
""",
    "results_notification": """
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>ThemeMath - Results Available</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 600px; margin: 0 auto; padding: 20px;">
    <div style="background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0; font-size: 28px;">ThemeMath</h1>
        <p style="color: #e0e7ff; margin: 10px 0 0;">Results Available</p>
    </div>

    <div style="background: #f8fafc; padding: 30px; border-radius: 0 0 10px 10px; border: 1px solid #e2e8f0;">
        <h2 style="color: #1e3a8a; margin-top: 0;">Your Results Are Ready</h2>

        <p>Hello {{ student_name }},</p>

        <p>The results for <strong>{{ campaign_title }}</strong> are now available.</p>

        <div style="background: white; padding: 20px; border-radius: 8px; border: 1px solid #e2e8f0; margin: 20px 0; text-align: center;">
            <p style="font-size: 24px; font-weight: bold; color: #1e3a8a; margin: 0;">
                Score: {{ score }} / {{ max_score }} ({{ percentage }}%)
            </p>
        </div>

        <p>Log in to the ThemeMath portal to view your detailed results and see how you performed on each question.</p>

        <hr style="border: none; border-top: 1px solid #e2e8f0; margin: 20px 0;">

        <p style="color: #64748b; font-size: 14px;">
            This email was sent by ThemeMath on behalf of {{ institution_name }}.<br>
            If you have questions, contact us at {{ contact_email }}.
        </p>
    </div>
</body>
</html>
""",
}


class EmailService:
    """Handles sending emails via SMTP."""

    def __init__(self):
        self.smtp_host = settings.SMTP_HOST
        self.smtp_port = settings.SMTP_PORT
        self.smtp_username = settings.SMTP_USERNAME
        self.smtp_password = settings.SMTP_PASSWORD
        self.smtp_use_tls = settings.SMTP_USE_TLS
        self.smtp_use_ssl = settings.SMTP_USE_SSL
        self.from_email = settings.EMAIL_FROM
        self.from_name = settings.EMAIL_FROM_NAME

        # Setup sandboxed Jinja2 environment with HTML autoescaping
        self.template_env = SandboxedEnvironment(
            loader=DictLoader(EMAIL_TEMPLATES),
            autoescape=True,
        )

    async def send_email(
        self,
        to_email: str,
        subject: str,
        template_name: str,
        template_data: dict,
    ) -> bool:
        """Send an email using a template."""
        if not self.smtp_host or not self.smtp_username:
            logger.warning("SMTP not configured, skipping email")
            return False

        try:
            # Render template
            template = self.template_env.get_template(template_name)
            html_content = template.render(
                **template_data,
                institution_name=settings.INSTITUTION_NAME,
                contact_email=settings.INSTITUTION_CONTACT_EMAIL,
            )

            # Sanitize headers against CRLF injection
            clean_to = to_email.replace("\r", "").replace("\n", "").strip()
            clean_subject = subject.replace("\r", "").replace("\n", " ").strip()

            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = clean_subject
            message["From"] = f"{self.from_name} <{self.from_email}>"
            message["To"] = clean_to

            # Add HTML part
            html_part = MIMEText(html_content, "html", "utf-8")
            message.attach(html_part)

            # Send email
            if self.smtp_use_ssl:
                await aiosmtplib.send(
                    message,
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                    use_tls=True,
                )
            elif self.smtp_use_tls:
                await aiosmtplib.send(
                    message,
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                    start_tls=True,
                )
            else:
                await aiosmtplib.send(
                    message,
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                )

            logger.info(f"Email sent successfully to {mask_email(to_email)}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email to {mask_email(to_email)}: {e}")
            return False

    async def send_otp_email(
        self,
        to_email: str,
        otp: str,
        expiry_minutes: int = 10,
    ) -> bool:
        """Send OTP verification email."""
        return await self.send_email(
            to_email=to_email,
            subject=f"ThemeMath - Your Verification Code: {otp}",
            template_name="otp",
            template_data={
                "otp": otp,
                "expiry_minutes": expiry_minutes,
            },
        )

    async def send_submission_confirmation(
        self,
        to_email: str,
        student_name: str,
        campaign_title: str,
        submission_time: str,
    ) -> bool:
        """Send submission confirmation email."""
        return await self.send_email(
            to_email=to_email,
            subject=f"ThemeMath - Submission Confirmed: {campaign_title}",
            template_name="submission_confirmation",
            template_data={
                "student_name": student_name,
                "campaign_title": campaign_title,
                "submission_time": submission_time,
            },
        )

    async def send_results_notification(
        self,
        to_email: str,
        student_name: str,
        campaign_title: str,
        score: int,
        max_score: int,
        percentage: float,
    ) -> bool:
        """Send results notification email."""
        return await self.send_email(
            to_email=to_email,
            subject=f"ThemeMath - Results Available: {campaign_title}",
            template_name="results_notification",
            template_data={
                "student_name": student_name,
                "campaign_title": campaign_title,
                "score": score,
                "max_score": max_score,
                "percentage": round(percentage, 1),
            },
        )

    async def test_connection(self) -> bool:
        """Test SMTP connection."""
        if not self.smtp_host:
            return False

        try:
            if self.smtp_use_ssl:
                await aiosmtplib.connect(
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                    use_tls=True,
                )
            elif self.smtp_use_tls:
                await aiosmtplib.connect(
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                    start_tls=True,
                )
            else:
                await aiosmtplib.connect(
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    username=self.smtp_username,
                    password=self.smtp_password,
                )
            return True
        except Exception as e:
            logger.error(f"SMTP connection test failed: {e}")
            return False


# Singleton instance
email_service = EmailService()


async def send_otp_email(email: str, otp: str, expiry_minutes: int = 10) -> bool:
    """Convenience function to send OTP email."""
    return await email_service.send_otp_email(email, otp, expiry_minutes)